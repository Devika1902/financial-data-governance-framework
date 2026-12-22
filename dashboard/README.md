# Power BI Desktop

Publish the local database to PostgreSQL using the command in the root README.
In Power BI Desktop choose Get data > PostgreSQL database and connect to
localhost:5432 / finbridge. Select the finbridge schema. Import quality_results,
cde_register, inventory, lineage, issues, issue_events and governance_coverage.
Rename quality_results to FinBridgeQuality and filter run_id to current.
The query in finbridge.pq provides the same filter. Import the other tables as
CDE, Inventory, Lineage, Issues, IssueEvents and Coverage respectively.

Create the measures in measures.dax individually. Format ratios as percentages.
Use text comparisons for the ISO UTC timestamp SLA measure or convert both
timestamp fields to Date/Time with the same UTC convention before creating it.

## Page layout

1. Executive overview. Cards for records, quality, CDE ownership and SLA.
   Add a domain quality bar chart. Record count is 130,000 in this scenario.
2. Quality analysis. Matrix by domain and dimension, failed checks by rule,
   and a run_id slicer if both baseline and current snapshots are imported.
3. Remediation. Stack issue counts by severity and status. Add owner,
   due_at and root_cause in a table. Filter open issues for overdue work.
4. Governance coverage. Show attribute counts, mapped attributes and owned CDEs
   by domain. Add a searchable CDE table with owner and steward.

Create relationships only where keys are unique. The CDE and lineage tables
have composite dataset/field keys. Use a composite key in Power Query if
relationships are needed. Save the finished report as governance_dashboard.pbix
from Power BI Desktop. A native PBIX is not included because Desktop authoring
is unavailable in this environment. The Streamlit dashboard runs locally.
