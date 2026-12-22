"""Portable SQL quality rules. Predicates select failing ingestion rows."""
from dataclasses import dataclass
from .catalog import DOMAIN

@dataclass(frozen=True)
class Rule:
    id: str
    table: str
    dimension: str
    description: str
    predicate: str
    severity: str

RULES = []
def add(table, dim, label, predicate, severity="Medium"):
    RULES.append(Rule(f"{table[:3].upper()}-{sum(r.table == table for r in RULES)+1:02d}",
                      table, dim, label, predicate, severity))

def missing(col):
    return f"(x.{col} IS NULL OR CAST(x.{col} AS TEXT) = '')"
def duplicate(table, col):
    return f"EXISTS (SELECT 1 FROM {table} y WHERE y.{col}=x.{col} AND y.row_id<x.row_id)"
def reference(table, col, target=None):
    return f"NOT EXISTS (SELECT 1 FROM {table} y WHERE y.{target or col}=x.{col})"
def allowed(col, values):
    vals = ",".join("'" + str(v) + "'" for v in values)
    return f"(x.{col} IS NOT NULL AND CAST(x.{col} AS TEXT) NOT IN ({vals}))"
def stale():
    return "(x.updated_at IS NULL OR x.updated_at < '2026-11-01')"
CC = ["EUR","USD","GBP","CHF"]

add("clients","Completeness","Client ID required",missing("client_id"),"Critical")
add("clients","Uniqueness","Client ID unique",duplicate("clients","client_id"),"High")
add("clients","Validity","Country approved",allowed("country",["DE","LU","FR","GB","CH","NL"]))
add("clients","Validity","Email contains at sign","x.email IS NOT NULL AND x.email NOT LIKE '%@%'","Low")
add("clients","Consistency","KYC approved for active clients","x.client_status='Active' AND x.kyc_status<>'Approved'","High")
add("clients","Timeliness","Client record updated in November",stale())
add("clients","Validity","Risk band approved",allowed("risk_band",["Low","Medium","High"]))
add("clients","Consistency","Review follows onboarding","x.review_date < x.onboard_date")

add("securities","Completeness","ISIN required",missing("isin"),"Critical")
add("securities","Uniqueness","ISIN unique",duplicate("securities","isin"),"High")
add("securities","Validity","ISIN has 12 characters and DE prefix","x.isin IS NOT NULL AND (length(x.isin)<>12 OR substr(x.isin,1,2)<>'DE')","High")
add("securities","Validity","Currency approved",allowed("currency",CC))
add("securities","Accuracy","Instrument currency matches reference","EXISTS (SELECT 1 FROM trades t WHERE t.isin=x.isin AND t.currency IN ('EUR','USD','GBP','CHF') AND t.currency<>x.currency)","High")
add("securities","Timeliness","Security record updated in November",stale())
add("securities","Validity","Lot size positive","x.lot_size <= 0")
add("securities","Consistency","Maturity follows issue date","x.maturity_date IS NOT NULL AND x.maturity_date < x.issue_date")

add("trades","Completeness","Transaction amount required",missing("transaction_amount"),"Critical")
add("trades","Uniqueness","Transaction ID unique",duplicate("trades","transaction_id"),"High")
add("trades","Validity","Quantity positive","x.quantity <= 0")
add("trades","Validity","Price positive","x.price <= 0")
add("trades","Validity","Currency approved",allowed("currency",CC))
add("trades","Consistency","Amount equals quantity times price","abs(x.transaction_amount-x.quantity*x.price)>0.011","High")
add("trades","Accuracy","Client exists",reference("clients","client_id"),"Critical")
add("trades","Accuracy","Security exists",reference("securities","isin"),"Critical")
add("trades","Accuracy","Account exists",reference("accounts","account_id"),"High")
add("trades","Consistency","Account belongs to client","EXISTS (SELECT 1 FROM accounts a WHERE a.account_id=x.account_id AND a.client_id<>x.client_id)","High")
add("trades","Consistency","Value date follows trade date","x.value_date < x.trade_date","High")
add("trades","Timeliness","Trade record updated in November",stale())

add("settlements","Completeness","Settlement amount required",missing("settlement_amount"),"Critical")
add("settlements","Uniqueness","Settlement ID unique",duplicate("settlements","settlement_id"),"High")
add("settlements","Validity","Currency approved",allowed("currency",CC))
add("settlements","Accuracy","Trade exists",reference("trades","transaction_id"),"Critical")
add("settlements","Consistency","Settlement follows trade","EXISTS (SELECT 1 FROM trades t WHERE t.transaction_id=x.transaction_id AND x.settlement_date<t.trade_date)","Critical")
add("settlements","Consistency","Settlement currency matches trade","EXISTS (SELECT 1 FROM trades t WHERE t.transaction_id=x.transaction_id AND t.currency<>x.currency)","High")
add("settlements","Accuracy","Settlement amount matches trade","EXISTS (SELECT 1 FROM trades t WHERE t.transaction_id=x.transaction_id AND abs(t.transaction_amount-x.settlement_amount)>0.011)","High")
add("settlements","Timeliness","Settlement record updated in November",stale())
add("settlements","Validity","Reconciled flag binary","x.reconciled_flag NOT IN (0,1)")
add("settlements","Consistency","Settled records reconciled","x.settlement_status='Settled' AND x.reconciled_flag<>1","High")

add("accounts","Completeness","Account ID required",missing("account_id"),"Critical")
add("accounts","Uniqueness","Account ID unique",duplicate("accounts","account_id"),"High")
add("accounts","Validity","Base currency approved",allowed("base_currency",CC))
add("accounts","Accuracy","Client exists",reference("clients","client_id"),"Critical")
add("accounts","Consistency","Closed accounts have close date","x.account_status='Closed' AND x.closed_date IS NULL","High")
add("accounts","Timeliness","Account record updated in November",stale())
add("accounts","Validity","Restriction flag binary","x.restriction_flag NOT IN (0,1)")
assert len(RULES) == 45

def evaluate(conn):
    results, failures = [], []
    for r in RULES:
        ids = [row[0] for row in conn.execute(f"SELECT x.row_id FROM {r.table} x WHERE {r.predicate}")]
        total = conn.execute(f"SELECT count(*) FROM {r.table}").fetchone()[0]
        results.append((r.id,r.table,DOMAIN[r.table],r.dimension,r.description,total,total-len(ids),len(ids)))
        failures.extend((r.id,r.table,i,r.severity) for i in ids)
    return results, failures

def validate_with_great_expectations(results):
    """Run GX gates on the measured pass rate of each SQL control."""
    import pandas as pd
    import great_expectations as gx
    context = gx.get_context(mode="ephemeral")
    source = context.data_sources.add_pandas(name="quality_results")
    asset = source.add_dataframe_asset(name="rule_outcomes")
    frame = pd.DataFrame(results, columns=["rule_id","dataset","domain","dimension","description","total","passed","failed"])
    if not ((frame.passed + frame.failed == frame.total) & (frame.passed >= 0)).all():
        raise ValueError("Invalid rule outcome counts")
    rates = {r.rule_id:r.passed/r.total for r in frame.itertuples()}
    batch = asset.add_batch_definition_whole_dataframe("current").get_batch(
        batch_parameters={"dataframe":pd.DataFrame([rates])})
    suite = gx.ExpectationSuite(name="finbridge_control_gates")
    for rule_id in rates:
        suite.add_expectation(gx.expectations.ExpectColumnValuesToBeBetween(
            column=rule_id, min_value=0.999, max_value=1.0))
    result = batch.validate(suite)
    return {"evaluated":len(rates), "passed":sum(bool(r.success) for r in result.results),
            "threshold":0.999, "success":bool(result.success)}
