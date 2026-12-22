"""Inject controlled defects and retain an independent mutation ledger."""
import random

# category -> table: (field, rule ID, replacement); duplicate handled separately.
MAPPINGS = {
 "missing": {
  "clients":("client_id","CLI-01",None), "securities":("isin","SEC-01",None),
  "trades":("transaction_amount","TRA-01",None), "settlements":("settlement_amount","SET-01",None),
  "accounts":("account_id","ACC-01",None)},
 "duplicate": {
  "clients":("client_id","CLI-02","duplicate"), "securities":("isin","SEC-02","duplicate"),
  "trades":("transaction_id","TRA-02","duplicate"), "settlements":("settlement_id","SET-02","duplicate"),
  "accounts":("account_id","ACC-02","duplicate")},
 "format": {
  "clients":("email","CLI-04","invalid"), "securities":("isin","SEC-03","BAD-ISIN"),
  "trades":("currency","TRA-05","ZZZ"), "settlements":("currency","SET-03","ZZZ"),
  "accounts":("base_currency","ACC-03","ZZZ")},
 "inconsistent": {
  "clients":("review_date","CLI-08","2010-01-01"), "securities":("maturity_date","SEC-08","2010-01-01"),
  "trades":("transaction_amount","TRA-06",-1), "settlements":("settlement_date","SET-05","2010-01-01"),
  "accounts":("account_status","ACC-05","Closed")},
 "relationship": {
  "trades":("client_id","TRA-07","CL999999"), "settlements":("transaction_id","SET-04","TR9999999"),
  "accounts":("client_id","ACC-04","CL999999")},
 "outdated": {
  "clients":("updated_at","CLI-06","2025-01-01"), "securities":("updated_at","SEC-06","2025-01-01"),
  "trades":("updated_at","TRA-12","2025-01-01"), "settlements":("updated_at","SET-08","2025-01-01"),
  "accounts":("updated_at","ACC-06","2025-01-01")},
}
RATES = {"missing":.05,"duplicate":.03,"format":.04,"inconsistent":.03,"relationship":.02,"outdated":.03}

def inject(tables, seed=43):
    rng = random.Random(seed)
    ledger, touched = [], set()
    total = sum(map(len,tables.values()))
    for category, rate in RATES.items():
        options = [(t, r["row_id"]-1) for t in MAPPINGS[category] for r in tables[t]
                   if r["row_id"] > 1 and (t,r["row_id"],MAPPINGS[category][t][0]) not in touched]
        for table, idx in rng.sample(options, round(total*rate)):
            field, rule, value = MAPPINGS[category][table]
            row = tables[table][idx]
            old = row[field]
            if category == "duplicate":
                # Choose the previous key, which may itself have been changed.
                value = tables[table][idx-1][field]
            if value == old:
                # A non-changing mutation would invalidate the ground truth.
                continue
            row[field] = value
            touched.add((table,row["row_id"],field))
            ledger.append((table,row["row_id"],category,rule,field,str(old) if old is not None else None))
    return ledger
