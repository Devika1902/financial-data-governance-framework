CREATE TABLE IF NOT EXISTS inventory (
 dataset TEXT, field TEXT, data_type TEXT, mandatory INTEGER, definition TEXT,
 source_system TEXT, domain TEXT, PRIMARY KEY(dataset,field)
);
CREATE TABLE IF NOT EXISTS cde_register (
 dataset TEXT, field TEXT, regulatory INTEGER, financial INTEGER, operational INTEGER,
 reporting INTEGER, score DOUBLE PRECISION, classification TEXT, owner TEXT, steward TEXT,
 threshold DOUBLE PRECISION, PRIMARY KEY(dataset,field)
);
CREATE TABLE IF NOT EXISTS glossary (
 term TEXT PRIMARY KEY, definition TEXT, domain TEXT
);
CREATE TABLE IF NOT EXISTS raci (
 activity TEXT PRIMARY KEY, domain_owner TEXT, data_steward TEXT, data_custodian TEXT, governance_office TEXT
);
CREATE TABLE IF NOT EXISTS lineage (
 dataset TEXT, field TEXT, source_system TEXT, transformation TEXT, target TEXT, report TEXT,
 PRIMARY KEY(dataset,field)
);
CREATE TABLE IF NOT EXISTS quality_results (
 run_id TEXT, rule_id TEXT, dataset TEXT, domain TEXT, dimension TEXT, description TEXT,
 total BIGINT, passed BIGINT, failed BIGINT, PRIMARY KEY(run_id,rule_id)
);
CREATE TABLE IF NOT EXISTS issues (
 issue_id TEXT PRIMARY KEY, rule_id TEXT, dataset TEXT, row_id INTEGER, severity TEXT,
 owner TEXT, steward TEXT, status TEXT, created_at TEXT, due_at TEXT,
 resolved_at TEXT, root_cause TEXT, simulated INTEGER
);
CREATE TABLE IF NOT EXISTS issue_events (
 event_id TEXT PRIMARY KEY, issue_id TEXT, event_at TEXT, action TEXT, detail TEXT
);
CREATE TABLE IF NOT EXISTS defect_truth (
 dataset TEXT, row_id INTEGER, category TEXT, rule_id TEXT, field TEXT, original_value TEXT,
 PRIMARY KEY(dataset,row_id,category)
);
CREATE TABLE IF NOT EXISTS run_metrics (
 run_id TEXT PRIMARY KEY, elapsed_seconds DOUBLE PRECISION, injected BIGINT,
 detected BIGINT, detection_rate DOUBLE PRECISION, gx_validated INTEGER
);
