-- ============================================================================
-- CRM reporting queries — commented, SQLite-runnable after schema.sql+seed.sql.
-- Parameter notes: literals below (e.g. LIMIT 5) are the demo defaults; in the
-- API they are bound parameters (:limit etc. via SQLAlchemy text()) — never
-- string-interpolate user input. Date-bucket functions differ per dialect and
-- are noted inline. Every query is designed to hit the indexes in schema.sql.
-- ============================================================================

-- 1) Dashboard KPIs in ONE round-trip (scalar subqueries over indexed columns;
--    avoids N queries from the app). Conversion = Won / (Won+Lost).
SELECT
  (SELECT COUNT(*) FROM leads) AS total_leads,
  (SELECT COUNT(*) FROM leads WHERE stage='Won')  AS won,
  (SELECT COUNT(*) FROM leads WHERE stage='Lost') AS lost,
  (SELECT COALESCE(SUM(estimated_value),0) FROM leads
     WHERE stage NOT IN ('Won','Lost')) AS open_pipeline_value,
  (SELECT COALESCE(SUM(estimated_value),0) FROM leads WHERE stage='Won') AS won_value,
  (SELECT COUNT(*) FROM follow_up_tasks
     WHERE status='Pending' AND due_at < CURRENT_TIMESTAMP) AS overdue_follow_ups,
  (SELECT COUNT(*) FROM inventory_items
     WHERE quantity_on_hand - quantity_reserved <= reorder_level) AS low_stock_items;

-- 2) Pipeline conversion funnel: leads + value per stage (GROUP BY over
--    ix_leads_stage_created). App orders stages New..Lost and adds % of total.
SELECT stage, COUNT(*) AS leads, COALESCE(SUM(estimated_value),0) AS pipeline_value,
       ROUND(AVG(probability),1) AS avg_probability
FROM leads GROUP BY stage;

-- 3) Weighted pipeline forecast: SUM(value * probability/100) for open leads.
SELECT COALESCE(SUM(estimated_value * probability / 100.0),0) AS weighted_forecast
FROM leads WHERE stage NOT IN ('Won','Lost');

-- 4) Overdue follow-ups with escalation age (uses ix_followups_status_due).
--    julianday() is SQLite; PostgreSQL: CURRENT_DATE - due_at::date;
--    SQL Server: DATEDIFF(day, due_at, SYSUTCDATETIME()).
SELECT f.id, f.title, f.priority, f.due_at,
       CAST(julianday('now') - julianday(f.due_at) AS INTEGER) AS days_overdue,
       l.title AS lead_title, u.name AS assignee
FROM follow_up_tasks f
LEFT JOIN leads l ON l.id = f.lead_id
LEFT JOIN users u ON u.id = f.assignee_id
WHERE f.status='Pending' AND f.due_at < CURRENT_TIMESTAMP
ORDER BY f.due_at ASC;

-- 5) Low-stock inventory (available = on_hand - reserved <= reorder_level).
SELECT p.sku, p.name, i.warehouse, i.quantity_on_hand, i.quantity_reserved,
       (i.quantity_on_hand - i.quantity_reserved) AS available, i.reorder_level
FROM inventory_items i JOIN products p ON p.id = i.product_id
WHERE (i.quantity_on_hand - i.quantity_reserved) <= i.reorder_level
ORDER BY available ASC;

-- 6) Top customers by confirmed/fulfilled revenue (parameter: LIMIT :limit, demo 5).
SELECT c.id, c.name, COUNT(o.id) AS orders,
       COALESCE(SUM(o.total_amount),0) AS revenue
FROM customers c
LEFT JOIN sales_orders o
  ON o.customer_id = c.id AND o.status IN ('Confirmed','Fulfilled')
GROUP BY c.id, c.name
ORDER BY revenue DESC
LIMIT 5;

-- 7) Monthly sales trend. SQLite strftime; PostgreSQL to_char(created_at,'YYYY-MM');
--    SQL Server FORMAT(created_at,'yyyy-MM').
SELECT strftime('%Y-%m', created_at) AS month, COUNT(*) AS orders,
       COALESCE(SUM(total_amount),0) AS revenue
FROM sales_orders
WHERE status IN ('Confirmed','Fulfilled')
GROUP BY month ORDER BY month;

-- 8) Lead search + filter + pagination (the list endpoint shape).
--    Parameters: :q pattern, :stage, :page_size, :offset — demo literals shown.
--    COUNT(*) OVER() returns the total in the same query (PG/SQL Server too).
SELECT id, title, stage, estimated_value, probability, created_at,
       COUNT(*) OVER() AS total_matching
FROM leads
WHERE stage = 'Proposal'
  AND (title LIKE '%pipeline%' OR contact_name LIKE '%pipeline%')
ORDER BY created_at DESC
LIMIT 20 OFFSET 0;

-- 9) Conversion by lead source (which channels actually close?).
SELECT source, COUNT(*) AS leads,
       SUM(CASE WHEN stage='Won' THEN 1 ELSE 0 END) AS won,
       ROUND(100.0 * SUM(CASE WHEN stage='Won' THEN 1 ELSE 0 END)
             / NULLIF(SUM(CASE WHEN stage IN ('Won','Lost') THEN 1 ELSE 0 END),0),1)
         AS conversion_pct
FROM leads GROUP BY source ORDER BY conversion_pct DESC;

-- 10) Recent audit trail (who changed what; ix_audit_created).
SELECT created_at, actor, role, action, entity_type, entity_id, details
FROM audit_logs ORDER BY created_at DESC LIMIT 20;

-- 11. Construction: material stock by branch/site with margin + ageing
SELECT i.warehouse AS site, p.sku, p.name AS material, p.vendor_name,
       i.quantity_on_hand - i.quantity_reserved AS available,
       ROUND(100.0*(p.unit_price-p.cost_price)/NULLIF(p.unit_price,0),1) AS margin_pct,
       CAST(julianday('now')-julianday(i.received_at) AS INTEGER) AS age_days
FROM inventory_items i JOIN products p ON p.id=i.product_id
ORDER BY i.warehouse, p.sku;

-- 12. Construction: quotations (Draft) vs sales orders with margin
SELECT o.order_number, c.name AS client, o.status, o.total_amount,
       o.total_amount - COALESCE(SUM(l.quantity*p.cost_price),0) AS margin_amount
FROM sales_orders o JOIN customers c ON c.id=o.customer_id
LEFT JOIN order_lines l ON l.order_id=o.id
LEFT JOIN products p ON p.id=l.product_id
GROUP BY o.id ORDER BY o.created_at DESC;
