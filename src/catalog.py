"""Authoritative field definitions and business governance policy."""
from dataclasses import dataclass

AS_OF = "2026-12-01"
DOMAINS = ["Client Management", "Securities Operations", "Risk Management", "Compliance", "Finance"]
OWNERS = {d: d + " Head" for d in DOMAINS}
STEWARDS = {d: d + " Data Steward" for d in DOMAINS}
SYSTEMS = dict(zip(["clients", "securities", "trades", "settlements", "accounts"], ["Client Management System", "Securities Reference System", "Trading System", "Settlement System", "Account Ledger"]))
DOMAIN = dict(zip(SYSTEMS, ["Client Management", "Securities Operations", "Securities Operations", "Finance", "Risk Management"]))

# Each entry is field name, SQL type, and business definition. All dates use ISO 8601.
FIELDS = {
 "legal_form": ("TEXT", "Legal form of the client entity"),
 "residency": ("TEXT", "Country of tax residence"),
 "kyc_status": ("TEXT", "Status of client due diligence review"),
 "review_date": ("TEXT", "Date of the latest due diligence review"),
 "lei": ("TEXT", "Synthetic legal entity reference of the issuer"),
 "asset_class": ("TEXT", "Broad asset category of the security"),
 "coupon_rate": ("REAL", "Annual coupon rate as a decimal"),
 "rating": ("TEXT", "Internal credit rating of the instrument"),
 "settlement_cycle": ("INTEGER", "Expected settlement cycle in business days"),
 "trade_channel": ("TEXT", "Channel through which the trade was submitted"),
 "broker_id": ("TEXT", "Reference identifying the executing broker"),
 "notional": ("REAL", "Gross economic value before fees"),
 "order_reference": ("TEXT", "Reference to the originating order"),
 "failure_reason": ("TEXT", "Reason category for a failed settlement"),
 "net_amount": ("REAL", "Cash amount after applicable fees"),
 "processing_batch": ("TEXT", "Reference to the processing batch"),
 "reconciliation_date": ("TEXT", "Date reconciliation was completed"),
 "restriction_flag": ("INTEGER", "Indicator of an account restriction"),
 "opening_currency": ("TEXT", "Currency used at account opening"),
 "review_frequency": ("TEXT", "Frequency of account review"),
 "row_id": ("INTEGER", "Internal immutable ingestion row reference"),
 "client_id": ("TEXT", "Unique reference identifying a client"),
 "client_name": ("TEXT", "Registered or synthetic display name of the client"),
 "country": ("TEXT", "Two-letter country of client registration"),
 "classification": ("TEXT", "Client segment used for service reporting"),
 "email": ("TEXT", "Contact email address for client communications"),
 "phone": ("TEXT", "Telephone contact for the client"),
 "onboard_date": ("TEXT", "Date the client joined the institution"),
 "client_status": ("TEXT", "Current operational status of the client"),
 "risk_band": ("TEXT", "Internal client risk category"),
 "updated_at": ("TEXT", "Date of the latest source record update"),
 "region": ("TEXT", "Geographic reporting region"),
 "isin": ("TEXT", "International identifier for a security"),
 "security_name": ("TEXT", "Descriptive name of the security"),
 "security_type": ("TEXT", "Category of financial instrument"),
 "issuer": ("TEXT", "Entity issuing the security"),
 "currency": ("TEXT", "Currency denomination using an approved three-letter code"),
 "issue_date": ("TEXT", "Date the security was issued"),
 "maturity_date": ("TEXT", "Date a term security reaches maturity"),
 "listing_market": ("TEXT", "Market on which the instrument is listed"),
 "lot_size": ("INTEGER", "Standard number of units in a trading lot"),
 "active_flag": ("INTEGER", "Indicator that the record is active"),
 "transaction_id": ("TEXT", "Business reference identifying a trade"),
 "account_id": ("TEXT", "Reference identifying a client securities account"),
 "trade_date": ("TEXT", "Date on which a securities transaction is executed"),
 "value_date": ("TEXT", "Contractual value date for a transaction"),
 "quantity": ("INTEGER", "Number of security units traded"),
 "price": ("REAL", "Price per security unit in trade currency"),
 "transaction_amount": ("REAL", "Monetary value of a trade before fees"),
 "side": ("TEXT", "Direction of the trade from the client perspective"),
 "trade_status": ("TEXT", "Current processing status of a trade"),
 "venue": ("TEXT", "Execution venue for a trade"),
 "fee_amount": ("REAL", "Fees charged for processing a trade"),
 "settlement_id": ("TEXT", "Unique reference identifying a settlement record"),
 "settlement_date": ("TEXT", "Date on which settlement is completed"),
 "scheduled_date": ("TEXT", "Contractual date scheduled for settlement"),
 "settlement_status": ("TEXT", "Operational status of settlement"),
 "settlement_amount": ("REAL", "Cash amount recorded for settlement"),
 "cash_reference": ("TEXT", "Reference for the associated cash movement"),
 "securities_reference": ("TEXT", "Reference for the associated securities movement"),
 "market": ("TEXT", "Market responsible for processing the record"),
 "reconciled_flag": ("INTEGER", "Indicator that cash and securities have been reconciled"),
 "account_type": ("TEXT", "Category of the client account"),
 "opened_date": ("TEXT", "Date the account was opened"),
 "closed_date": ("TEXT", "Date the account was closed when applicable"),
 "account_status": ("TEXT", "Current operational status of the account"),
 "base_currency": ("TEXT", "Default reporting currency of the account"),
 "custody_market": ("TEXT", "Market in which assets are held in custody"),
 "service_tier": ("TEXT", "Service level assigned to an account"),
 "statement_frequency": ("TEXT", "Frequency of account statements"),
 "settlement_method": ("TEXT", "Method used to settle securities movements"),
}
SCHEMAS = {
 "clients": "row_id client_id client_name country classification email phone onboard_date client_status risk_band updated_at region legal_form residency kyc_status review_date".split(),
 "securities": "row_id isin security_name security_type issuer currency issue_date maturity_date listing_market lot_size active_flag updated_at lei asset_class coupon_rate rating settlement_cycle".split(),
 "trades": "row_id transaction_id client_id account_id isin trade_date value_date quantity price transaction_amount currency side trade_status venue fee_amount updated_at trade_channel broker_id notional order_reference".split(),
 "settlements": "row_id settlement_id transaction_id settlement_date scheduled_date settlement_status settlement_amount currency cash_reference securities_reference market reconciled_flag updated_at failure_reason net_amount processing_batch reconciliation_date".split(),
 "accounts": "row_id account_id client_id account_type opened_date closed_date account_status base_currency custody_market service_tier statement_frequency settlement_method updated_at restriction_flag opening_currency review_frequency".split(),
}
KEYS = dict(zip(SCHEMAS, ["client_id", "isin", "transaction_id", "settlement_id", "account_id"]))
SIZES = dict(zip(SCHEMAS, [10000, 5000, 50000, 50000, 15000]))
CRITICAL = set("client_id isin transaction_id account_id trade_date value_date quantity price transaction_amount currency settlement_id settlement_date scheduled_date settlement_status settlement_amount cash_reference securities_reference reconciled_flag account_status base_currency security_type client_status".split())
SELECTED = {
 "clients": "client_id country kyc_status client_status".split(),
 "securities": "isin currency security_type issuer".split(),
 "trades": "transaction_id client_id account_id isin trade_date quantity price transaction_amount".split(),
 "settlements": "settlement_id transaction_id settlement_date settlement_amount reconciled_flag".split(),
 "accounts": "account_id client_id account_status base_currency".split(),
}
HIGH = set("updated_at country classification risk_band issue_date maturity_date trade_status side market opened_date active_flag".split())

def assessment(table, field):
    if field in SELECTED[table]:
        scores = (5, 5 if field in CRITICAL else 4, 4, 4)
    elif field in HIGH:
        scores = (4, 3, 4, 3)
    elif field == "row_id":
        scores = (1, 1, 2, 1)
    else:
        scores = (2, 2, 2, 2)
    score = round(sum(a*b for a,b in zip(scores, (.30,.30,.25,.15))), 2)
    level = "Critical" if score >= 4 else "High" if score >= 3 else "Medium" if score >= 2 else "Low"
    return (*scores, score, level)

OPTIONAL = {"maturity_date", "closed_date", "phone", "email", "failure_reason", "reconciliation_date"}
def mandatory(field):
    return field not in OPTIONAL
