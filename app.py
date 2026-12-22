"""Local governance dashboard. Run after building the database."""
import pandas as pd
import streamlit as st
from src.pipeline import connect, DB, refresh
from src.issue_management import transition, correct_value, escalate_overdue
from src.catalog import SCHEMAS

st.set_page_config(page_title="FinBridge Governance", layout="wide")
st.title("FinBridge | Data governance")
st.caption("Synthetic financial data · snapshot 1 December 2026")
if not DB.exists():
    st.error("Build the database with python -m src.pipeline build first.")
    st.stop()
if st.button("Refresh quality checks"):
    with st.spinner("Running 45 controls"):
        with connect() as conn:
            refresh(conn)
    st.success("Quality snapshot updated.")

def query(sql, params=()):
    with connect() as conn:
        return pd.read_sql_query(sql,conn,params=params)

overview, quality, issues, coverage = st.tabs(["Executive overview","Quality analysis","Remediation","Governance coverage"])
with overview:
    counts = query("SELECT SUM(total) total,SUM(passed) passed FROM quality_results WHERE run_id='current'").iloc[0]
    cdes = query("SELECT COUNT(*) n,COUNT(owner) owned FROM cde_register").iloc[0]
    sla = query("SELECT COUNT(*) n,SUM(CASE WHEN resolved_at<=due_at THEN 1 ELSE 0 END) ok FROM issues WHERE status='Closed'").iloc[0]
    a,b,c,d=st.columns(4)
    a.metric("Records monitored",f"{sum(query(f'SELECT COUNT(*) n FROM {t}').iloc[0,0] for t in SCHEMAS):,}")
    b.metric("Check pass rate",f"{100*counts.passed/counts.total:.2f}%")
    c.metric("CDE ownership",f"{100*cdes.owned/cdes.n:.0f}%")
    d.metric("Closed within SLA",f"{100*sla.ok/sla.n:.1f}%" if sla.n else "No closures")
    st.caption("Quality is weighted by applicable row checks. A row can fail multiple rules. SLA includes simulated historical closures.")
    st.bar_chart(query("SELECT domain,100.0*SUM(passed)/SUM(total) AS quality_pct FROM quality_results WHERE run_id='current' GROUP BY domain").set_index("domain"))
with quality:
    run=st.selectbox("Snapshot",["current","baseline"])
    data=query("SELECT * FROM quality_results WHERE run_id=?", (run,))
    dims=data.groupby("dimension")[["passed","total"]].sum()
    st.bar_chart((100*dims.passed/dims.total).rename("Pass rate (%)"))
    st.dataframe(data.sort_values("failed",ascending=False),use_container_width=True)
with issues:
    if st.button("Record overdue escalations"):
        with connect() as conn:
            count=escalate_overdue(conn)
        st.success(f"Recorded {count} escalations.")
    status=st.selectbox("Status",["Open","Investigating","Corrected","Revalidated","Closed"])
    df=query("SELECT * FROM issues WHERE status=? ORDER BY due_at LIMIT 500",(status,))
    st.caption("First 500 matching tickets, ordered by deadline.")
    st.dataframe(df)
    if not df.empty:
        issue=st.selectbox("Issue",df.issue_id.tolist())
        record=df[df.issue_id==issue].iloc[0]
        st.dataframe(query("SELECT * FROM issue_events WHERE issue_id=? ORDER BY event_at,event_id",(issue,)))
        if status=="Investigating":
            field=st.selectbox("Field to correct",[f for f in SCHEMAS[record.dataset] if f!="row_id"])
            value=st.text_input("Corrected value")
            if st.button("Save correction"):
                try:
                    with connect() as conn:
                        correct_value(conn,issue,field,value)
                    st.rerun()
                except ValueError as e:
                    st.error(str(e))
        else:
            action={"Open":"Investigating","Corrected":"Revalidated","Revalidated":"Closed"}.get(status)
            if action:
                note=st.text_input("Decision or evidence")
                if st.button(action):
                    try:
                        with connect() as conn:
                            transition(conn,issue,action,note)
                        st.rerun()
                    except ValueError as e:
                        st.error(str(e))
            if status in ("Corrected","Revalidated"):
                reason=st.text_input("Reason for further investigation")
                if st.button("Return to investigation"):
                    try:
                        with connect() as conn:
                            transition(conn,issue,"Investigating",reason)
                        st.rerun()
                    except ValueError as e:
                        st.error(str(e))
with coverage:
    st.dataframe(query("SELECT * FROM governance_coverage"))
    st.subheader("Critical data elements")
    st.dataframe(query("SELECT * FROM cde_register ORDER BY score DESC,dataset,field"))
    st.subheader("Business glossary")
    st.dataframe(query("SELECT * FROM glossary ORDER BY term"))
