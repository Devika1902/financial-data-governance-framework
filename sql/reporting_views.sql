CREATE VIEW IF NOT EXISTS governance_quality AS
 SELECT run_id,dataset,domain,dimension, SUM(passed) AS passed, SUM(total) AS total,
 100.0*SUM(passed)/NULLIF(SUM(total),0) AS quality_pct
 FROM quality_results GROUP BY run_id,dataset,domain,dimension;
CREATE VIEW IF NOT EXISTS governance_issues AS
 SELECT dataset,severity,status,owner,COUNT(*) AS issue_count
 FROM issues GROUP BY dataset,severity,status,owner;
CREATE VIEW IF NOT EXISTS governance_coverage AS
 SELECT i.dataset, i.domain, COUNT(*) AS attributes,
 COUNT(c.field) AS critical_attributes,
 SUM(CASE WHEN c.owner IS NOT NULL AND c.owner<>'' THEN 1 ELSE 0 END) AS owned_cdes,
 COUNT(l.field) AS mapped_attributes
 FROM inventory i LEFT JOIN cde_register c ON i.dataset=c.dataset AND i.field=c.field
 LEFT JOIN lineage l ON i.dataset=l.dataset AND i.field=l.field
 GROUP BY i.dataset,i.domain;
CREATE VIEW IF NOT EXISTS governance_sla AS
 SELECT severity,COUNT(*) AS resolved,
 SUM(CASE WHEN resolved_at<=due_at THEN 1 ELSE 0 END) AS within_sla,
 100.0*SUM(CASE WHEN resolved_at<=due_at THEN 1 ELSE 0 END)/NULLIF(COUNT(*),0) AS sla_pct
 FROM issues WHERE status='Closed' AND resolved_at IS NOT NULL GROUP BY severity;
CREATE VIEW IF NOT EXISTS financial_overview AS
 SELECT t.row_id,t.transaction_id,t.client_id,t.account_id,t.isin,t.trade_date,t.value_date,
 t.quantity,t.price,t.currency,t.transaction_amount,t.side,t.trade_status,t.venue,
 ROUND(CAST(t.quantity*t.price AS NUMERIC),2) AS calculated_amount,
 ROUND(CAST(t.transaction_amount-t.fee_amount AS NUMERIC),2) AS net_trade_amount,
 CASE WHEN t.quantity>0 AND t.price>0 THEN 1 ELSE 0 END AS positive_trade,
 s.settlement_date,s.settlement_status,s.settlement_amount,
 CASE WHEN s.settlement_date<t.trade_date THEN 1 ELSE 0 END AS date_exception
 FROM trades t LEFT JOIN settlements s ON s.row_id=(
 SELECT MIN(z.row_id) FROM settlements z WHERE z.transaction_id=t.transaction_id);
