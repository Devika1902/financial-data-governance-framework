"""Build and query the FinBridge demonstration database."""
import argparse
import csv
import json
import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path
from .catalog import SCHEMAS, FIELDS
from .generate_data import generate
from .inject_defects import inject
from .data_quality import evaluate, validate_with_great_expectations, RULES
from .governance import populate
from .issue_management import create_issues, simulate_resolutions, transition, correct_value, escalate_overdue

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "finbridge.sqlite"

def source_schema():
    return "\n".join(
        f"CREATE TABLE {t} (" + ", ".join(
            f"{f} {'DOUBLE PRECISION' if FIELDS[f][0]=='REAL' else FIELDS[f][0]}" +
            (" PRIMARY KEY" if f=="row_id" else "") for f in fields) + ");"
        for t,fields in SCHEMAS.items())

def indexes():
    cols = {"clients":["client_id"],"securities":["isin"],"accounts":["account_id","client_id"],
            "trades":["transaction_id","isin","account_id","client_id"],
            "settlements":["transaction_id","settlement_id"],
            "issues":["status","dataset"],"issue_events":["issue_id"]}
    return "\n".join(f"CREATE INDEX idx_{t}_{c} ON {t}({c});" for t,cs in cols.items() for c in cs)

def connect(path=DB):
    return sqlite3.connect(path)

def emit_sql():
    (ROOT/"sql/database_schema.sql").write_text(source_schema()+"\n",encoding="utf-8")
    (ROOT/"sql/quality_rules.sql").write_text(
        "-- Each query returns failing ingestion rows. Run independently.\n" +
        "\n\n".join(f"-- {r.id} | {r.dimension} | {r.description}\nSELECT '{r.id}' AS rule_id, x.row_id FROM {r.table} x WHERE {r.predicate};" for r in RULES)+"\n",
        encoding="utf-8")

def build(path=DB, replace=False, gx=False, export=True):
    path = Path(path)
    if path.exists() and not replace:
        raise FileExistsError(f"{path} exists. Use --replace to rebuild the demo database.")
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():
        path.unlink()
    start = time.perf_counter()
    conn = connect(path)
    try:
        conn.executescript(source_schema())
        conn.executescript((ROOT/"sql/governance_tables.sql").read_text(encoding="utf-8"))
        conn.executescript(indexes())
        tables = generate()
        ledger = inject(tables)
        if export:
            out = ROOT/"data/generated"
            for sub in ("raw","reference","defect_ground_truth","processed"):
                (out/sub).mkdir(parents=True,exist_ok=True)
            for t,rows in tables.items():
                with (out/"raw"/f"{t}.csv").open("w",newline="",encoding="utf-8") as f:
                    w=csv.DictWriter(f,fieldnames=SCHEMAS[t]); w.writeheader(); w.writerows(rows)
            (out/"reference"/"codes.json").write_text(json.dumps({"currency":["EUR","USD","GBP","CHF"],"country":["DE","LU","FR","GB","CH","NL"]},indent=2),encoding="utf-8")
            with (out/"defect_ground_truth"/"ledger.csv").open("w",newline="",encoding="utf-8") as f:
                w=csv.writer(f); w.writerow(["dataset","row_id","category","rule_id","field","original_value"]); w.writerows(ledger)
        for t,rows in tables.items():
            fields = SCHEMAS[t]
            conn.executemany(f"INSERT INTO {t} VALUES ({','.join('?' for _ in fields)})",
                             (tuple(row[f] for f in fields) for row in rows))
        del tables
        conn.executemany("INSERT INTO defect_truth VALUES (?,?,?,?,?,?)",ledger)
        populate(conn)
        initial, failures = evaluate(conn)
        conn.executemany("INSERT INTO quality_results VALUES (?,?,?,?,?,?,?,?,?)",(("baseline",*r) for r in initial))
        found = {(t,i,r) for r,t,i,_ in failures}
        detected = sum((t,i,r) in found for t,i,cat,r,field,old in ledger)
        gx_result = validate_with_great_expectations(initial) if gx else None
        gx_ok = 1 if gx_result is not None else None
        if gx_result is not None:
            (ROOT/"reports").mkdir(exist_ok=True)
            (ROOT/"reports/gx_validation.json").write_text(json.dumps(gx_result,indent=2),encoding="utf-8")
        create_issues(conn,failures)
        closed = simulate_resolutions(conn,ledger)
        current, _ = evaluate(conn)
        conn.executemany("INSERT INTO quality_results VALUES (?,?,?,?,?,?,?,?,?)",(("current",*r) for r in current))
        conn.execute("INSERT INTO run_metrics VALUES (?,?,?,?,?,?)",
                     ("build",time.perf_counter()-start,len(ledger),detected,detected/len(ledger),gx_ok))
        conn.executescript((ROOT/"sql/reporting_views.sql").read_text(encoding="utf-8"))
        conn.commit()
        if export:
            out = ROOT/"data/generated/processed"
            with (out/"quality_current.csv").open("w",newline="",encoding="utf-8") as f:
                w=csv.writer(f); w.writerow(["rule_id","dataset","domain","dimension","description","total","passed","failed"]); w.writerows(current)
        return {"records":sum(conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in SCHEMAS),"injected":len(ledger),"detected":detected,
                "detection_pct":round(100*detected/len(ledger),2),"issues":len(failures),"simulated_closed":closed,
                "attributes":conn.execute("SELECT COUNT(*) FROM inventory").fetchone()[0],
                "cdes":conn.execute("SELECT COUNT(*) FROM cde_register").fetchone()[0],
                "elapsed_seconds":round(time.perf_counter()-start,2)}
    finally:
        conn.close()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="command",required=True)
    p=sub.add_parser("build"); p.add_argument("--replace",action="store_true"); p.add_argument("--gx",action="store_true")
    sub.add_parser("emit-sql")
    sub.add_parser("summary")
    sub.add_parser("refresh")
    sub.add_parser("escalate")
    p=sub.add_parser("list-issues"); p.add_argument("--status",default="Open"); p.add_argument("--limit",type=int,default=10)
    p=sub.add_parser("transition"); p.add_argument("issue"); p.add_argument("action"); p.add_argument("note")
    p=sub.add_parser("correct"); p.add_argument("issue"); p.add_argument("field"); p.add_argument("value")
    args=parser.parse_args()
    if args.command=="emit-sql":
        emit_sql(); return
    if args.command=="build":
        print(json.dumps(build(replace=args.replace,gx=args.gx),indent=2)); return
    if not DB.exists():
        parser.error("Build the database first")
    with connect() as conn:
        if args.command=="summary":
            print(json.dumps({"quality_pct":conn.execute("SELECT ROUND(100.0*SUM(passed)/SUM(total),3) FROM quality_results WHERE run_id='current'").fetchone()[0],
              "issues":conn.execute("SELECT status,COUNT(*) FROM issues GROUP BY status").fetchall(),
              "metrics":conn.execute("SELECT * FROM run_metrics").fetchall(),
              "sla":conn.execute("SELECT * FROM governance_sla").fetchall()},indent=2))
        elif args.command=="refresh":
            refresh(conn)
            print("Current quality snapshot refreshed.")
        elif args.command=="escalate":
            print(f"Recorded {escalate_overdue(conn)} overdue escalations.")
        elif args.command=="list-issues":
            rows=conn.execute("""
              SELECT i.issue_id,i.rule_id,i.dataset,i.row_id,i.severity,i.status,i.due_at,r.description
              FROM issues i JOIN quality_results r ON r.rule_id=i.rule_id AND r.run_id='current'
              WHERE i.status=? ORDER BY i.due_at,i.issue_id LIMIT ?
            """,(args.status,max(1,min(args.limit,1000)))).fetchall()
            print(json.dumps(rows,indent=2))
        elif args.command=="transition":
            transition(conn,args.issue,args.action,args.note)
        elif args.command=="correct":
            correct_value(conn,args.issue,args.field,args.value)

def refresh(conn):
    results, failures = evaluate(conn)
    conn.execute("DELETE FROM quality_results WHERE run_id='current'")
    conn.executemany("INSERT INTO quality_results VALUES (?,?,?,?,?,?,?,?,?)",(("current",*r) for r in results))
    create_issues(conn,failures,datetime.now(timezone.utc))
    escalate_overdue(conn)

if __name__=="__main__":
    main()
