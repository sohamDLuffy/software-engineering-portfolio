'''Dashboard reporting with explicit SQL (text()) — mirrors database/queries.sql.
Aggregates run in the database over indexed columns; Python only shapes rows.
SQLite date functions are used for the demo; PostgreSQL/SQL Server equivalents
are noted in database/queries.sql.'''
from sqlalchemy import text
from sqlalchemy.orm import Session

def compute_kpis(total:int,won:int,lost:int,open_value:float,won_value:float,
                 overdue:int,low_stock:int)->dict:
    closed=won+lost
    return {"total_leads":total,"won":won,"lost":lost,"open_leads":total-closed,
            "conversion_rate_pct":round(100*won/closed,1) if closed else 0.0,
            "win_rate_of_total_pct":round(100*won/total,1) if total else 0.0,
            "open_pipeline_value":round(open_value,2),"won_value":round(won_value,2),
            "overdue_follow_ups":overdue,"low_stock_items":low_stock}

def kpis(db:Session)->dict:
    row=db.execute(text("""
        SELECT
          (SELECT COUNT(*) FROM leads) AS total,
          (SELECT COUNT(*) FROM leads WHERE stage='Won') AS won,
          (SELECT COUNT(*) FROM leads WHERE stage='Lost') AS lost,
          (SELECT COALESCE(SUM(estimated_value),0) FROM leads
             WHERE stage NOT IN ('Won','Lost')) AS open_value,
          (SELECT COALESCE(SUM(estimated_value),0) FROM leads WHERE stage='Won') AS won_value,
          (SELECT COUNT(*) FROM follow_up_tasks
             WHERE status='Pending' AND due_at < CURRENT_TIMESTAMP) AS overdue,
          (SELECT COUNT(*) FROM inventory_items
             WHERE quantity_on_hand - quantity_reserved <= reorder_level) AS low_stock
    """)).mappings().one()
    return compute_kpis(row["total"],row["won"],row["lost"],float(row["open_value"]),
                        float(row["won_value"]),row["overdue"],row["low_stock"])

def funnel(db:Session)->list[dict]:
    rows=db.execute(text("""
        SELECT stage, COUNT(*) AS leads, COALESCE(SUM(estimated_value),0) AS value
        FROM leads GROUP BY stage
    """)).mappings().all()
    order=["New","Contacted","Qualified","Proposal","Negotiation","Won","Lost"]
    by={r["stage"]:r for r in rows}; total=sum(r["leads"] for r in rows) or 1
    return [{"stage":s,"leads":by[s]["leads"] if s in by else 0,
             "value":float(by[s]["value"]) if s in by else 0.0,
             "pct_of_total":round(100*(by[s]["leads"] if s in by else 0)/total,1)}
            for s in order]

def top_customers(db:Session,limit:int=5)->list[dict]:
    rows=db.execute(text("""
        SELECT c.id, c.name, COUNT(o.id) AS orders,
               COALESCE(SUM(o.total_amount),0) AS revenue
        FROM customers c LEFT JOIN sales_orders o
          ON o.customer_id=c.id AND o.status IN ('Confirmed','Fulfilled')
        GROUP BY c.id, c.name ORDER BY revenue DESC LIMIT :limit
    """),{"limit":limit}).mappings().all()
    return [dict(r, revenue=float(r["revenue"])) for r in rows]

def monthly_sales(db:Session)->list[dict]:
    # SQLite: strftime. PostgreSQL: to_char(created_at,'YYYY-MM').
    # SQL Server: FORMAT(created_at,'yyyy-MM').
    rows=db.execute(text("""
        SELECT strftime('%Y-%m', created_at) AS month, COUNT(*) AS orders,
               COALESCE(SUM(total_amount),0) AS revenue
        FROM sales_orders WHERE status IN ('Confirmed','Fulfilled')
        GROUP BY month ORDER BY month
    """)).mappings().all()
    return [dict(r, revenue=float(r["revenue"])) for r in rows]
