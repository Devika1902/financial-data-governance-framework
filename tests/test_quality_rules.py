import sqlite3
import pytest
from src.catalog import SCHEMAS, FIELDS, assessment
from src.pipeline import source_schema, indexes
from src.generate_data import generate, isin_number
from src.inject_defects import inject
from src.data_quality import RULES, evaluate

@pytest.fixture(scope="module")
def clean_tables():
    return generate(sizes=dict(zip(SCHEMAS,[100,50,500,500,150])))

def load(tables):
    conn=sqlite3.connect(":memory:")
    conn.executescript(source_schema())
    conn.executescript(indexes().split("CREATE INDEX idx_issues")[0])
    for t,rows in tables.items():
        cols=SCHEMAS[t]
        conn.executemany(f"INSERT INTO {t} VALUES ({','.join('?' for _ in cols)})",
                         (tuple(r[c] for c in cols) for r in rows))
    return conn

def test_clean_data_passes_all_rules(clean_tables):
    with load(clean_tables) as conn:
        results,failures=evaluate(conn)
    assert len(RULES)==45
    assert len({r.dimension for r in RULES})==6
    assert not failures
    assert all(r[5]==r[6] for r in results)

def test_injected_defects_are_detected():
    tables=generate(sizes=dict(zip(SCHEMAS,[100,50,500,500,150])))
    truth=inject(tables)
    with load(tables) as conn:
        _, failures=evaluate(conn)
    found={(t,i,r) for r,t,i,_ in failures}
    assert sum((t,i,r) in found for t,i,_,r,_,_ in truth)/len(truth) > .95

def test_catalogue_and_criticality():
    assert sum(map(len,SCHEMAS.values()))>=75
    assert all(f in FIELDS for fields in SCHEMAS.values() for f in fields)
    assert sum(assessment(t,f)[-1]=="Critical" for t,fields in SCHEMAS.items() for f in fields)==25

def test_isin_structure():
    assert len(isin_number(123))==12
    assert isin_number(123).startswith("DE")
