"""Populate governance registers from the database schema and business policy."""
from .catalog import *

ACTIVITIES = [
 "Define business terminology","Approve glossary changes","Assess criticality",
 "Approve critical data elements","Assign data ownership","Maintain inventory",
 "Document lineage","Approve quality thresholds","Implement quality rules",
 "Run quality checks","Investigate quality issues","Correct technical defects",
 "Correct business data","Revalidate corrections","Approve issue closure",
 "Escalate overdue issues","Review governance performance","Review access to registers",
]

def transformation(field):
    typ = FIELDS[field][0]
    if typ == "REAL":
        return f"ROUND(CAST({field} AS NUMERIC), 2)", "Round to two decimal places"
    if typ == "INTEGER":
        return f"CAST({field} AS INTEGER)", "Cast to integer"
    if field in {"client_id","account_id","transaction_id","settlement_id","isin","currency",
                 "base_currency","country","residency","opening_currency","venue","market"}:
        return f"UPPER(TRIM({field}))", "Trim and uppercase code"
    return f"TRIM({field})", "Trim surrounding whitespace"

def populate(conn):
    for table, fields in SCHEMAS.items():
        actual = [r[1] for r in conn.execute(f"PRAGMA table_info({table})")]
        if actual != fields:
            raise ValueError(f"Schema mismatch for {table}: {actual}")
        expressions = []
        for field in fields:
            typ, definition = FIELDS[field]
            conn.execute("INSERT INTO inventory VALUES (?,?,?,?,?,?,?)",
                         (table,field,typ,int(mandatory(field)),definition,SYSTEMS[table],DOMAIN[table]))
            domain = "Compliance" if field=="kyc_status" else "Risk Management" if field in {"country","risk_band"} else DOMAIN[table]
            term = field.replace("_"," ").title()
            conn.execute("INSERT OR IGNORE INTO glossary VALUES (?,?,?)", (term,definition,domain))
            *scores, score, level = assessment(table,field)
            if level=="Critical":
                conn.execute("INSERT INTO cde_register VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (table,field,*scores,score,level,OWNERS[domain],STEWARDS[domain],100.0 if field in {"isin","client_id","settlement_amount"} else 99.9))
            expr, label = transformation(field)
            expressions.append(f"{expr} AS {field}")
            conn.execute("INSERT INTO lineage VALUES (?,?,?,?,?,?)",
                         (table,field,SYSTEMS[table],label,f"canonical_{table}.{field}","Governance inventory / financial overview"))
        conn.execute(f"CREATE VIEW canonical_{table} AS SELECT {', '.join(expressions)} FROM {table}")
    for i, activity in enumerate(ACTIVITIES):
        roles = ("A","R","C","C") if i not in {8,9,11,13,16,17} else ("I","C","R","A") if i in {8,9,11,13} else ("C","R","I","A")
        conn.execute("INSERT INTO raci VALUES (?,?,?,?,?)",(activity,*roles))
