-- Each query returns failing ingestion rows. Run independently.
-- CLI-01 | Completeness | Client ID required
SELECT 'CLI-01' AS rule_id, x.row_id FROM clients x WHERE (x.client_id IS NULL OR CAST(x.client_id AS TEXT) = '');

-- CLI-02 | Uniqueness | Client ID unique
SELECT 'CLI-02' AS rule_id, x.row_id FROM clients x WHERE EXISTS (SELECT 1 FROM clients y WHERE y.client_id=x.client_id AND y.row_id<x.row_id);

-- CLI-03 | Validity | Country approved
SELECT 'CLI-03' AS rule_id, x.row_id FROM clients x WHERE (x.country IS NOT NULL AND CAST(x.country AS TEXT) NOT IN ('DE','LU','FR','GB','CH','NL'));

-- CLI-04 | Validity | Email contains at sign
SELECT 'CLI-04' AS rule_id, x.row_id FROM clients x WHERE x.email IS NOT NULL AND x.email NOT LIKE '%@%';

-- CLI-05 | Consistency | KYC approved for active clients
SELECT 'CLI-05' AS rule_id, x.row_id FROM clients x WHERE x.client_status='Active' AND x.kyc_status<>'Approved';

-- CLI-06 | Timeliness | Client record updated in November
SELECT 'CLI-06' AS rule_id, x.row_id FROM clients x WHERE (x.updated_at IS NULL OR x.updated_at < '2026-11-01');

-- CLI-07 | Validity | Risk band approved
SELECT 'CLI-07' AS rule_id, x.row_id FROM clients x WHERE (x.risk_band IS NOT NULL AND CAST(x.risk_band AS TEXT) NOT IN ('Low','Medium','High'));

-- CLI-08 | Consistency | Review follows onboarding
SELECT 'CLI-08' AS rule_id, x.row_id FROM clients x WHERE x.review_date < x.onboard_date;

-- SEC-01 | Completeness | ISIN required
SELECT 'SEC-01' AS rule_id, x.row_id FROM securities x WHERE (x.isin IS NULL OR CAST(x.isin AS TEXT) = '');

-- SEC-02 | Uniqueness | ISIN unique
SELECT 'SEC-02' AS rule_id, x.row_id FROM securities x WHERE EXISTS (SELECT 1 FROM securities y WHERE y.isin=x.isin AND y.row_id<x.row_id);

-- SEC-03 | Validity | ISIN has 12 characters and DE prefix
SELECT 'SEC-03' AS rule_id, x.row_id FROM securities x WHERE x.isin IS NOT NULL AND (length(x.isin)<>12 OR substr(x.isin,1,2)<>'DE');

-- SEC-04 | Validity | Currency approved
SELECT 'SEC-04' AS rule_id, x.row_id FROM securities x WHERE (x.currency IS NOT NULL AND CAST(x.currency AS TEXT) NOT IN ('EUR','USD','GBP','CHF'));

-- SEC-05 | Accuracy | Instrument currency matches reference
SELECT 'SEC-05' AS rule_id, x.row_id FROM securities x WHERE EXISTS (SELECT 1 FROM trades t WHERE t.isin=x.isin AND t.currency IN ('EUR','USD','GBP','CHF') AND t.currency<>x.currency);

-- SEC-06 | Timeliness | Security record updated in November
SELECT 'SEC-06' AS rule_id, x.row_id FROM securities x WHERE (x.updated_at IS NULL OR x.updated_at < '2026-11-01');

-- SEC-07 | Validity | Lot size positive
SELECT 'SEC-07' AS rule_id, x.row_id FROM securities x WHERE x.lot_size <= 0;

-- SEC-08 | Consistency | Maturity follows issue date
SELECT 'SEC-08' AS rule_id, x.row_id FROM securities x WHERE x.maturity_date IS NOT NULL AND x.maturity_date < x.issue_date;

-- TRA-01 | Completeness | Transaction amount required
SELECT 'TRA-01' AS rule_id, x.row_id FROM trades x WHERE (x.transaction_amount IS NULL OR CAST(x.transaction_amount AS TEXT) = '');

-- TRA-02 | Uniqueness | Transaction ID unique
SELECT 'TRA-02' AS rule_id, x.row_id FROM trades x WHERE EXISTS (SELECT 1 FROM trades y WHERE y.transaction_id=x.transaction_id AND y.row_id<x.row_id);

-- TRA-03 | Validity | Quantity positive
SELECT 'TRA-03' AS rule_id, x.row_id FROM trades x WHERE x.quantity <= 0;

-- TRA-04 | Validity | Price positive
SELECT 'TRA-04' AS rule_id, x.row_id FROM trades x WHERE x.price <= 0;

-- TRA-05 | Validity | Currency approved
SELECT 'TRA-05' AS rule_id, x.row_id FROM trades x WHERE (x.currency IS NOT NULL AND CAST(x.currency AS TEXT) NOT IN ('EUR','USD','GBP','CHF'));

-- TRA-06 | Consistency | Amount equals quantity times price
SELECT 'TRA-06' AS rule_id, x.row_id FROM trades x WHERE abs(x.transaction_amount-x.quantity*x.price)>0.011;

-- TRA-07 | Accuracy | Client exists
SELECT 'TRA-07' AS rule_id, x.row_id FROM trades x WHERE NOT EXISTS (SELECT 1 FROM clients y WHERE y.client_id=x.client_id);

-- TRA-08 | Accuracy | Security exists
SELECT 'TRA-08' AS rule_id, x.row_id FROM trades x WHERE NOT EXISTS (SELECT 1 FROM securities y WHERE y.isin=x.isin);

-- TRA-09 | Accuracy | Account exists
SELECT 'TRA-09' AS rule_id, x.row_id FROM trades x WHERE NOT EXISTS (SELECT 1 FROM accounts y WHERE y.account_id=x.account_id);

-- TRA-10 | Consistency | Account belongs to client
SELECT 'TRA-10' AS rule_id, x.row_id FROM trades x WHERE EXISTS (SELECT 1 FROM accounts a WHERE a.account_id=x.account_id AND a.client_id<>x.client_id);

-- TRA-11 | Consistency | Value date follows trade date
SELECT 'TRA-11' AS rule_id, x.row_id FROM trades x WHERE x.value_date < x.trade_date;

-- TRA-12 | Timeliness | Trade record updated in November
SELECT 'TRA-12' AS rule_id, x.row_id FROM trades x WHERE (x.updated_at IS NULL OR x.updated_at < '2026-11-01');

-- SET-01 | Completeness | Settlement amount required
SELECT 'SET-01' AS rule_id, x.row_id FROM settlements x WHERE (x.settlement_amount IS NULL OR CAST(x.settlement_amount AS TEXT) = '');

-- SET-02 | Uniqueness | Settlement ID unique
SELECT 'SET-02' AS rule_id, x.row_id FROM settlements x WHERE EXISTS (SELECT 1 FROM settlements y WHERE y.settlement_id=x.settlement_id AND y.row_id<x.row_id);

-- SET-03 | Validity | Currency approved
SELECT 'SET-03' AS rule_id, x.row_id FROM settlements x WHERE (x.currency IS NOT NULL AND CAST(x.currency AS TEXT) NOT IN ('EUR','USD','GBP','CHF'));

-- SET-04 | Accuracy | Trade exists
SELECT 'SET-04' AS rule_id, x.row_id FROM settlements x WHERE NOT EXISTS (SELECT 1 FROM trades y WHERE y.transaction_id=x.transaction_id);

-- SET-05 | Consistency | Settlement follows trade
SELECT 'SET-05' AS rule_id, x.row_id FROM settlements x WHERE EXISTS (SELECT 1 FROM trades t WHERE t.transaction_id=x.transaction_id AND x.settlement_date<t.trade_date);

-- SET-06 | Consistency | Settlement currency matches trade
SELECT 'SET-06' AS rule_id, x.row_id FROM settlements x WHERE EXISTS (SELECT 1 FROM trades t WHERE t.transaction_id=x.transaction_id AND t.currency<>x.currency);

-- SET-07 | Accuracy | Settlement amount matches trade
SELECT 'SET-07' AS rule_id, x.row_id FROM settlements x WHERE EXISTS (SELECT 1 FROM trades t WHERE t.transaction_id=x.transaction_id AND abs(t.transaction_amount-x.settlement_amount)>0.011);

-- SET-08 | Timeliness | Settlement record updated in November
SELECT 'SET-08' AS rule_id, x.row_id FROM settlements x WHERE (x.updated_at IS NULL OR x.updated_at < '2026-11-01');

-- SET-09 | Validity | Reconciled flag binary
SELECT 'SET-09' AS rule_id, x.row_id FROM settlements x WHERE x.reconciled_flag NOT IN (0,1);

-- SET-10 | Consistency | Settled records reconciled
SELECT 'SET-10' AS rule_id, x.row_id FROM settlements x WHERE x.settlement_status='Settled' AND x.reconciled_flag<>1;

-- ACC-01 | Completeness | Account ID required
SELECT 'ACC-01' AS rule_id, x.row_id FROM accounts x WHERE (x.account_id IS NULL OR CAST(x.account_id AS TEXT) = '');

-- ACC-02 | Uniqueness | Account ID unique
SELECT 'ACC-02' AS rule_id, x.row_id FROM accounts x WHERE EXISTS (SELECT 1 FROM accounts y WHERE y.account_id=x.account_id AND y.row_id<x.row_id);

-- ACC-03 | Validity | Base currency approved
SELECT 'ACC-03' AS rule_id, x.row_id FROM accounts x WHERE (x.base_currency IS NOT NULL AND CAST(x.base_currency AS TEXT) NOT IN ('EUR','USD','GBP','CHF'));

-- ACC-04 | Accuracy | Client exists
SELECT 'ACC-04' AS rule_id, x.row_id FROM accounts x WHERE NOT EXISTS (SELECT 1 FROM clients y WHERE y.client_id=x.client_id);

-- ACC-05 | Consistency | Closed accounts have close date
SELECT 'ACC-05' AS rule_id, x.row_id FROM accounts x WHERE x.account_status='Closed' AND x.closed_date IS NULL;

-- ACC-06 | Timeliness | Account record updated in November
SELECT 'ACC-06' AS rule_id, x.row_id FROM accounts x WHERE (x.updated_at IS NULL OR x.updated_at < '2026-11-01');

-- ACC-07 | Validity | Restriction flag binary
SELECT 'ACC-07' AS rule_id, x.row_id FROM accounts x WHERE x.restriction_flag NOT IN (0,1);
