"""Export register inputs for the spreadsheet and PDF builders."""
import json
from .pipeline import connect, ROOT

def export():
    names = ["inventory","glossary","cde_register","raci","lineage","run_metrics"]
    result = {}
    with connect() as conn:
        for name in names:
            cur = conn.execute(f"SELECT * FROM {name} ORDER BY 1,2")
            result[name] = {"headers":[c[0] for c in cur.description],"rows":cur.fetchall()}
        cur = conn.execute("SELECT dataset,field,owner,steward,threshold FROM cde_register ORDER BY dataset,field")
        result["data_ownership"] = {"headers":[c[0] for c in cur.description],"rows":cur.fetchall()}
        result["summary"] = {
          "records":sum(conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in ["clients","securities","trades","settlements","accounts"]),
          "quality":conn.execute("SELECT 1.0*SUM(passed)/SUM(total) FROM quality_results WHERE run_id='current'").fetchone()[0],
          "issues":conn.execute("SELECT COUNT(*) FROM issues").fetchone()[0],
          "closed":conn.execute("SELECT COUNT(*) FROM issues WHERE status='Closed'").fetchone()[0],
          "sla":conn.execute("SELECT 1.0*SUM(CASE WHEN resolved_at<=due_at THEN 1 ELSE 0 END)/COUNT(*) FROM issues WHERE status='Closed'").fetchone()[0],
          "attributes":len(result["inventory"]["rows"]),
          "cdes":len(result["cde_register"]["rows"]),
          "terms":len(result["glossary"]["rows"])
        }
        elapsed = conn.execute("SELECT elapsed_seconds FROM run_metrics WHERE run_id='build'").fetchone()[0]
        result["performance_benchmark"] = {
          "headers":["Measure","Value","Basis"],
          "rows":[["Full pipeline build seconds",round(elapsed,3),"Measured on build host"],
                  ["Manual analyst hours per day",4,"Scenario assumption"],
                  ["Automated analyst hours per day",0.25,"Scenario assumption"],
                  ["Working days per year",250,"Scenario assumption"],
                  ["Analyst hourly cost EUR",35,"Scenario assumption"],
                  ["Annual hours released",None,"Scenario estimate"],
                  ["Annual productivity value EUR",None,"Scenario estimate, not realised savings"]]}
    dest=ROOT/"artifacts"
    dest.mkdir(exist_ok=True)
    (dest/"register_data.json").write_text(json.dumps(result,indent=2),encoding="utf-8")

if __name__=="__main__":
    export()
