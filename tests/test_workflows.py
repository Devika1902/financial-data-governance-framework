import sqlite3
from datetime import datetime, timezone
import pytest
from src.pipeline import ROOT, source_schema
from src.issue_management import create_issues, transition, correct_value, due_date, escalate_overdue, NOW

@pytest.fixture
def conn():
    c=sqlite3.connect(":memory:")
    c.executescript(source_schema())
    c.executescript((ROOT/"sql/governance_tables.sql").read_text())
    c.execute("INSERT INTO clients(row_id,client_id) VALUES (1,NULL)")
    create_issues(c,[("CLI-01","clients",1,"Critical")])
    yield c
    c.close()

def test_lifecycle_requires_revalidation(conn):
    issue="DQ-CLI-01-000001"
    with pytest.raises(ValueError):
        transition(conn,issue,"Closed","skip")
    transition(conn,issue,"Investigating","Missing client reference")
    correct_value(conn,issue,"client_id","CL000001")
    transition(conn,issue,"Revalidated","Rule passed")
    transition(conn,issue,"Closed","Steward approved")
    assert conn.execute("SELECT status FROM issues").fetchone()[0]=="Closed"
    assert conn.execute("SELECT COUNT(*) FROM issue_events").fetchone()[0]==5

def test_failed_revalidation_and_reopen(conn):
    issue="DQ-CLI-01-000001"
    transition(conn,issue,"Investigating","Review")
    correct_value(conn,issue,"client_id",None)
    with pytest.raises(ValueError,match="still fails"):
        transition(conn,issue,"Revalidated","Check")
    transition(conn,issue,"Investigating","Retry")
    assert conn.execute("SELECT status FROM issues").fetchone()[0]=="Investigating"

def test_weekday_sla():
    friday=datetime(2026,11,20,9,tzinfo=timezone.utc)
    assert due_date(friday,"Medium").day==25
    assert due_date(friday,"Critical").hour==13

def test_escalation_is_idempotent(conn):
    from datetime import timedelta
    later=NOW+timedelta(days=1)
    assert escalate_overdue(conn,later)==1
    assert escalate_overdue(conn,later)==0
