"""Compare published PostgreSQL controls and reporting counts with SQLite."""
import os
import psycopg
from .pipeline import connect
from .data_quality import evaluate

def verify(dsn):
    with psycopg.connect(dsn,options="-c search_path=finbridge") as pg, connect() as local:
        actual,_ = evaluate(pg)
        expected = local.execute("""
          SELECT rule_id,dataset,domain,dimension,description,total,passed,failed
          FROM quality_results WHERE run_id='current'
        """).fetchall()
        if sorted(actual)!=sorted(expected):
            raise AssertionError("PostgreSQL and local rule outcomes differ")
        for view in ("financial_overview","governance_quality","governance_issues","governance_coverage","governance_sla"):
            pg_count=pg.execute(f"SELECT COUNT(*) FROM {view}").fetchone()[0]
            local_count=local.execute(f"SELECT COUNT(*) FROM {view}").fetchone()[0]
            if pg_count!=local_count:
                raise AssertionError(f"View count mismatch: {view}")
        return len(actual)

if __name__=="__main__":
    print(f"Verified {verify(os.environ['FINBRIDGE_DSN'])} PostgreSQL rules and five reporting views")
