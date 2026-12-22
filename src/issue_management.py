"""Issue lifecycle and SLA calculations for the local governance workflow."""
from datetime import datetime, timedelta, timezone
from .catalog import DOMAIN, OWNERS, STEWARDS, SCHEMAS
from .data_quality import RULES

NOW = datetime(2026,12,1,9,0,tzinfo=timezone.utc)
RULE_MAP = {r.id:r for r in RULES}

def stamp(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")

def due_date(start, severity):
    if severity in ("Critical","High"):
        return start + timedelta(hours=4 if severity=="Critical" else 24)
    remaining = 3 if severity=="Medium" else 5
    result = start
    while remaining:
        result += timedelta(days=1)
        if result.weekday()<5:
            remaining -= 1
    return result

def event(conn, issue_id, sequence, when, action, detail):
    conn.execute("INSERT INTO issue_events VALUES (?,?,?,?,?)",
                 (f"{issue_id}-{sequence}",issue_id,stamp(when),action,detail))

def create_issues(conn, failures, now=NOW):
    for rule,table,row,severity in failures:
        issue_id = f"DQ-{rule}-{row:06d}"
        existing = conn.execute("SELECT status FROM issues WHERE issue_id=?",(issue_id,)).fetchone()
        if existing:
            if existing[0]=="Closed" and now!=NOW:
                seq=conn.execute("SELECT COUNT(*) FROM issue_events WHERE issue_id=?",(issue_id,)).fetchone()[0]
                conn.execute("UPDATE issues SET status='Open',created_at=?,due_at=?,resolved_at=NULL,simulated=0 WHERE issue_id=?",
                             (stamp(now),stamp(due_date(now,severity)),issue_id))
                event(conn,issue_id,seq,now,"Reopened","Rule failed again on refresh")
            continue
        domain = DOMAIN[table]
        start = now - timedelta(days=6 if now==NOW and row%10==0 else 0, minutes=30 if now==NOW else 0)
        conn.execute("INSERT INTO issues VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
          (issue_id,rule,table,row,severity,OWNERS[domain],STEWARDS[domain],"Open",
           stamp(start),stamp(due_date(start,severity)),None,None,0))
        event(conn,issue_id,0,start,"Created","Automated rule violation")

def simulate_resolutions(conn, ledger, limit=600):
    """Repair known injected stale dates and replay explicitly simulated timestamps."""
    candidates = [x for x in ledger if x[2]=="outdated"]
    count = 0
    for table,row,category,rule,field,original in candidates[:limit]:
        issue_id = f"DQ-{rule}-{row:06d}"
        found = conn.execute("SELECT severity FROM issues WHERE issue_id=?",(issue_id,)).fetchone()
        if not found or original is None:
            continue
        severity = found[0]
        conn.execute(f"UPDATE {table} SET {field}=? WHERE row_id=?",(original,row))
        predicate = RULE_MAP[rule].predicate
        still_fails = conn.execute(f"SELECT 1 FROM {table} x WHERE x.row_id=? AND ({predicate})",(row,)).fetchone()
        if still_fails:
            raise RuntimeError(f"Revalidation failed for {issue_id}")
        start = NOW - timedelta(days=12)
        due = due_date(start,severity)
        resolved = due + timedelta(hours=1) if count%25==0 else start + (due-start)/2
        conn.execute("UPDATE issues SET status='Closed', created_at=?, due_at=?, resolved_at=?, root_cause=?, simulated=1 WHERE issue_id=?",
                     (stamp(start),stamp(due),stamp(resolved),"Simulated stale source update",issue_id))
        conn.execute("DELETE FROM issue_events WHERE issue_id=?",(issue_id,))
        for n,(action,detail) in enumerate([
            ("Created","Simulated historical creation"),
            ("Investigating","Source update investigated"),
            ("Corrected","Restored original synthetic source date"),
            ("Revalidated","Rule passed on corrected row"),
            ("Closed","Simulated steward approval")]):
            event(conn,issue_id,n,start+(resolved-start)*n/4,action,detail)
        count += 1
    return count

def transition(conn, issue_id, action, note):
    row = conn.execute("SELECT rule_id,dataset,row_id,status FROM issues WHERE issue_id=?",(issue_id,)).fetchone()
    if not row:
        raise ValueError("Unknown issue")
    rule,table,row_id,status = row
    allowed = {"Open":{"Investigating"},"Investigating":{"Corrected"},"Corrected":{"Revalidated","Investigating"},
               "Revalidated":{"Closed","Investigating"},"Closed":set()}
    if action not in allowed[status] or not note.strip():
        raise ValueError("Invalid transition or empty explanation")
    if action in ("Revalidated","Closed"):
        rule_obj = RULE_MAP[rule]
        if conn.execute(f"SELECT 1 FROM {table} x WHERE x.row_id=? AND ({rule_obj.predicate})",(row_id,)).fetchone():
            raise ValueError("The row still fails its rule")
    now = datetime.now(timezone.utc)
    seq = conn.execute("SELECT COUNT(*) FROM issue_events WHERE issue_id=?",(issue_id,)).fetchone()[0]
    conn.execute("UPDATE issues SET status=?, root_cause=COALESCE(root_cause,?), resolved_at=? WHERE issue_id=?",
                 (action,note,stamp(now) if action=="Closed" else None,issue_id))
    event(conn,issue_id,seq,now,action,note)

def correct_value(conn, issue_id, field, value):
    row = conn.execute("SELECT dataset,row_id,status FROM issues WHERE issue_id=?",(issue_id,)).fetchone()
    if not row or row[2]!="Investigating" or field not in SCHEMAS[row[0]] or field=="row_id":
        raise ValueError("Correction requires an investigating issue and a valid field")
    conn.execute(f"UPDATE {row[0]} SET {field}=? WHERE row_id=?",(value,row[1]))
    transition(conn,issue_id,"Corrected",f"Updated {field}")

def escalate_overdue(conn, now=None):
    """Record one escalation per open SLA cycle."""
    now = now or datetime.now(timezone.utc)
    rows = conn.execute("""
      SELECT i.issue_id,i.created_at,i.owner FROM issues i
      WHERE i.status<>'Closed' AND i.due_at<?
      AND NOT EXISTS (
        SELECT 1 FROM issue_events e WHERE e.issue_id=i.issue_id
        AND e.action='Escalated' AND e.event_at>=i.created_at
      )
    """,(stamp(now),)).fetchall()
    for issue_id,created,owner in rows:
        seq=conn.execute("SELECT COUNT(*) FROM issue_events WHERE issue_id=?",(issue_id,)).fetchone()[0]
        event(conn,issue_id,seq,now,"Escalated",f"SLA exceeded. Notify {owner}.")
    return len(rows)
