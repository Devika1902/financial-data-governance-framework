# FinBridge Securities

## Financial Data Governance & Data Quality Management System

An end-to-end portfolio project for a fictional European securities institution. The pipeline generates synthetic records, documents their meaning and ownership, validates them, creates remediation tickets and serves management reporting.

## Results from the included run

| Measure | Observed result |
|---|---:|
| Synthetic records | 130,000 |
| Datasets / source systems | 5 / 5 |
| Documented attributes | 86 |
| Business glossary terms | 71 |
| Critical data elements | 25 |
| Automated SQL rules / quality dimensions | 45 / 6 |
| Injected defects detected by their mapped rule | 25,821 / 26,000 (99.31%) |
| Current weighted check pass rate | 96.025% |
| CDE ownership coverage | 25 / 25 |
| Issues created | 53,265 |
| Simulated closed tickets within SLA | 576 / 600 (96%) |

These are synthetic demonstration results. A single record can fail several rules, and relationship failures can propagate from a corrupted master record. Detection is measured against the injected row and its expected rule. It is not precision or recall against real financial data. The current snapshot follows 600 simulated repairs. The remaining tickets are open.

## Run locally

Use Python 3.12 from the repository root.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m src.pipeline build --gx
.\.venv\Scripts\python.exe -m src.pipeline summary
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run app.py
```

The included local SQLite database can be used immediately. A build refuses to overwrite an existing database. Use `build --replace --gx` when you intend to reset the local demonstration and its generated CSV exports. The build uses fixed seeds and an as-of date of 1 December 2026.

## PostgreSQL

Docker Desktop and a free local port 5432 are required.

```powershell
docker compose up -d --wait
$env:FINBRIDGE_DSN = 'postgresql://finbridge:local_demo_only@localhost:5432/finbridge'
.\.venv\Scripts\python.exe -m src.publish_postgres
.\.venv\Scripts\python.exe -m src.verify_postgres
```

Publication creates a new `finbridge` schema and stops if that schema already exists. The local demo password is configured in the compose file and can be overridden with `FINBRIDGE_DB_PASSWORD`. Set the DSN to match. Publication copies the source tables, governance registers, results, issue history and reporting views. PostgreSQL verification reruns all 45 controls and compares results and reporting-view counts with the local snapshot.

## Business context

FinBridge processes trades, maintains client and securities master data and reconciles cash and securities movements. Operations may consider a trade settled after securities transfer while Finance requires reconciliation of both legs. The governance policy uses a settled status with a reconciled flag for the reporting scenario. Duplicate client keys and inconsistent settlement values make exposure reporting difficult to trust.

The five source systems feed staging tables.

| Dataset | Source | Records | Domain |
|---|---|---:|---|
| clients | Client Management System | 10,000 | Client Management |
| securities | Securities Reference System | 5,000 | Securities Operations |
| trades | Trading System | 50,000 | Securities Operations |
| settlements | Settlement System | 50,000 | Finance |
| accounts | Account Ledger | 15,000 | Risk Management |

Compliance owns the due diligence CDE. Risk Management also owns the client country CDE. The inventory includes field definitions, data types and mandatory status. The glossary gives business meaning in plain language. The CDE register assigns a business owner, steward and quality threshold.

## Governance operating model

The domain owner is accountable for definitions, priorities and acceptance. The steward maintains definitions, investigates exceptions and coordinates resolution. The custodian implements technical controls and corrections. The Governance Office maintains policy and reviews performance. The RACI workbook covers 18 activities.

Criticality uses scores from 1 to 5 across regulatory importance, financial impact, operational impact and reporting dependency. The weights are 30%, 30%, 25% and 15%. Scores of 4 or more are Critical, 3 to below 4 are High, 2 to below 3 are Medium and lower scores are Low. The selected CDE assessments represent proposed business judgments for this fictional institution.

## Quality and remediation

The SQL controls cover completeness, uniqueness, validity, consistency, accuracy and timeliness. Each rule applies to every row of its dataset. A rule only flags the conditions in its predicate. For example, the ISIN format control checks length and prefix and does not validate its checksum. Reference checks use the staged source tables. Timeliness uses the fixed November 2026 cutoff.

The optional `--gx` step runs Great Expectations gates on each rule's measured pass rate with a 99.9% threshold. The deliberately flawed baseline fails some gates. The result is recorded in `reports/gx_validation.json`. SQL produces the row-level findings used for tickets.

The defect ledger is kept separately from the rule evaluation. Injection rates are 5% missing, 3% duplicate, 4% format, 3% inconsistent, 2% relationship and 3% outdated, with overlap permitted. Some expected defects are not matched. The reported detection rate uses the actual ledger and matching rule IDs.

Each failed row and rule creates a ticket. The lifecycle is Open, Investigating, Corrected, Revalidated and Closed. Revalidation and closure check the original rule again. A correction can affect other rules, so refresh the full suite afterwards. Critical and High targets are 4 and 24 elapsed hours. Medium and Low targets are 3 and 5 weekdays. The demonstration calendar excludes weekends and does not model public holidays.

Use the dashboard to investigate and correct a ticket, or use the CLI.

```powershell
.\.venv\Scripts\python.exe -m src.pipeline list-issues --status Open --limit 10
.\.venv\Scripts\python.exe -m src.pipeline transition ISSUE_ID Investigating "Review source record"
.\.venv\Scripts\python.exe -m src.pipeline correct ISSUE_ID FIELD VALUE
.\.venv\Scripts\python.exe -m src.pipeline transition ISSUE_ID Revalidated "Rule passed"
.\.venv\Scripts\python.exe -m src.pipeline transition ISSUE_ID Closed "Steward approved"
.\.venv\Scripts\python.exe -m src.pipeline refresh
```

Choose an existing open issue ID from the list or dashboard and substitute it throughout. Correct a field relevant to the failed rule. A failed revalidation can return to investigation. Refresh creates new findings and reopens previously closed tickets when their rule fails again. Refresh also records overdue escalations. Use `python -m src.pipeline escalate` to record them independently.

## Lineage and metrics

```mermaid
flowchart LR
  A[Five source systems] --> B[Staging tables]
  B --> C[SQL quality controls]
  B --> D[Canonical views]
  C --> E[Quality results and issues]
  D --> F[Financial reporting]
  E --> G[Governance dashboard]
  F --> G
```

The lineage register maps all 86 field occurrences to source systems and executable canonical views. Transformations include trimming, code normalisation, numeric rounding and integer casts. `financial_overview` computes trade values and selects the earliest ingested matching settlement to avoid multiplying rows when keys repeat.

Quality score is the sum of passed checks divided by the sum of applicable checks. This weights rules by their row count. Ownership coverage is owned CDEs divided by all CDEs. SLA compliance is closed tickets completed by their deadline divided by all closed tickets. An empty denominator is undefined. Baseline and current are two snapshots, not a time series.

The benchmark workbook records measured build duration and a separate productivity scenario. Four manual hours versus 0.25 hours per day over 250 days gives 937.5 hours of potential capacity, valued at EUR 32,812.50 at EUR 35 per hour. This is a scenario estimate.

## Reporting and deliverables

The Streamlit app has executive, quality, remediation and governance views. The `dashboard/` folder contains Power Query, DAX and instructions for four Power BI pages. Power BI Desktop is needed to save a native PBIX report.

| Location | Contents |
|---|---|
| `src/` | Generator, injection, catalog, rules, workflow, publishing and verification |
| `sql/` | Source schema, governance tables, 45 rule queries and reporting views |
| `data/generated/` | Generated CSVs, reference codes, ground truth and quality snapshot |
| `governance/` | Excel registers, quality policy and lineage PDF |
| `workflows/` | Remediation, CDE approval and escalation procedures |
| `reports/` | Executive summary, benchmark workbook and GX results |
| `tests/` | Quality, workflow and dashboard tests |

PDFs and register JSON can be regenerated with `python -m src.build_reports`. Excel files are generated from that JSON using `artifacts/build_workbooks.mjs` and the OpenAI artifact-tool runtime. The delivered workbooks can be opened directly in Excel.
