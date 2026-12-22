"""Publish the built SQLite demo to a new PostgreSQL schema."""
import argparse
import os
from .pipeline import connect, DB

def publish(dsn, schema="finbridge"):
    import psycopg
    from psycopg import sql
    if not schema.isidentifier() or not schema.isascii():
        raise ValueError("Use an ASCII identifier for the schema")
    if not DB.exists():
        raise FileNotFoundError("Build the local database first")
    with connect() as src, psycopg.connect(dsn) as dst:
        # CREATE fails if the schema exists. Existing data is never overwritten.
        dst.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
        dst.execute(sql.SQL("SET LOCAL search_path TO {}").format(sql.Identifier(schema)))
        objects = src.execute("SELECT type,name,sql FROM sqlite_master WHERE sql IS NOT NULL AND name NOT LIKE 'sqlite_%' ORDER BY CASE type WHEN 'table' THEN 0 WHEN 'index' THEN 1 ELSE 2 END,name").fetchall()
        for kind,name,ddl in objects:
            if kind=="table":
                dst.execute(ddl)
                columns = [r[1] for r in src.execute(f"PRAGMA table_info({name})")]
                with dst.cursor().copy(sql.SQL("COPY {} ({}) FROM STDIN").format(
                    sql.Identifier(name),sql.SQL(",").join(map(sql.Identifier,columns)))) as copy:
                    for row in src.execute(f"SELECT * FROM {name}"):
                        copy.write_row(row)
            elif kind in ("index","view"):
                dst.execute(ddl.replace("CREATE VIEW IF NOT EXISTS","CREATE VIEW"))
        dst.commit()

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dsn",default=os.environ.get("FINBRIDGE_DSN"))
    p.add_argument("--schema",default="finbridge")
    args=p.parse_args()
    if not args.dsn:
        p.error("Set FINBRIDGE_DSN or pass --dsn")
    publish(args.dsn,args.schema)
    print(f"Published schema {args.schema}")
