"""Construction inventory-sales MIS: material stock by branch/site,
low-stock, margins (selling vs cost), stock ageing, quotations (Draft
orders) vs sales orders (Confirmed/Fulfilled), and vendor summary.

Pure aggregation over ORM rows so it is unit-testable; all demo data fictional.
Original generic CRM called these products / warehouses / sales orders.
"""
from collections import defaultdict
from datetime import datetime, timezone


def _f(v):
    return float(v or 0)


def margin_pct(cost, price):
    cost, price = _f(cost), _f(price)
    return round(100 * (price - cost) / price, 1) if price else None


def age_days(received_at, now=None):
    if received_at is None:
        return None
    now = now or datetime.now(timezone.utc)
    if received_at.tzinfo is None:
        received_at = received_at.replace(tzinfo=timezone.utc)
    return max(0, (now - received_at).days)


def ageing_bucket(days):
    if days is None:
        return "unknown"
    if days <= 30:
        return "0-30d"
    if days <= 60:
        return "31-60d"
    if days <= 90:
        return "61-90d"
    return "90d+"


def inventory_sales(items, orders, now=None):
    """items: InventoryItem rows (product loaded); orders: SalesOrder rows
    (lines + customer loaded). Returns the MIS payload for the UI."""
    now = now or datetime.now(timezone.utc)
    materials, sites, vendors = [], {}, {}
    ageing = defaultdict(lambda: {"rows": 0, "stock_value_cost": 0.0})
    low_stock = []
    for it in items:
        p = it.product
        cost, price = _f(p.cost_price), _f(p.unit_price)
        days = age_days(it.received_at, now)
        row = {
            "sku": p.sku, "material": p.name, "category": p.category,
            "unit": p.unit, "vendor": p.vendor_name, "site": it.warehouse,
            "on_hand": it.quantity_on_hand, "reserved": it.quantity_reserved,
            "available": it.available, "reorder_level": it.reorder_level,
            "is_low_stock": it.is_low_stock, "cost_price": cost,
            "selling_price": price, "margin_pct": margin_pct(cost, price),
            "stock_value_cost": round(it.quantity_on_hand * cost, 2),
            "stock_value_selling": round(it.quantity_on_hand * price, 2),
            "age_days": days, "ageing_bucket": ageing_bucket(days),
        }
        materials.append(row)
        if it.is_low_stock:
            low_stock.append(row)
        site = sites.setdefault(it.warehouse, {
            "site": it.warehouse, "materials": 0, "low_stock": 0,
            "stock_value_cost": 0.0, "stock_value_selling": 0.0})
        site["materials"] += 1
        site["low_stock"] += int(it.is_low_stock)
        site["stock_value_cost"] += row["stock_value_cost"]
        site["stock_value_selling"] += row["stock_value_selling"]
        vendor = vendors.setdefault(p.vendor_name or "—", {
            "vendor": p.vendor_name or "—", "materials": set(),
            "stock_value_cost": 0.0})
        vendor["materials"].add(p.sku)
        vendor["stock_value_cost"] += row["stock_value_cost"]
        bucket = ageing[row["ageing_bucket"]]
        bucket["rows"] += 1
        bucket["stock_value_cost"] += row["stock_value_cost"]

    def order_row(o):
        cost_total = sum(_f(l.product.cost_price) * l.quantity
                         for l in o.lines if l.product)
        total = _f(o.total_amount)
        return {
            "order_number": o.order_number,
            "client": o.customer.name if o.customer else "",
            "status": o.status.value if hasattr(o.status, "value") else str(o.status),
            "total_amount": total,
            "margin_amount": round(total - cost_total, 2),
            "margin_pct": margin_pct(cost_total, total) if total else None,
            "created_at": o.created_at.isoformat() if o.created_at else None,
            "lines": len(o.lines),
        }

    quotations = [order_row(o) for o in orders
                  if (o.status.value if hasattr(o.status, "value") else o.status) == "Draft"]
    sales_orders = [order_row(o) for o in orders
                    if (o.status.value if hasattr(o.status, "value") else o.status)
                    in ("Confirmed", "Fulfilled")]
    for site in sites.values():
        site["stock_value_cost"] = round(site["stock_value_cost"], 2)
        site["stock_value_selling"] = round(site["stock_value_selling"], 2)
        site["margin_pct"] = margin_pct(site["stock_value_cost"],
                                        site["stock_value_selling"])
    return {
        "materials": sorted(materials, key=lambda r: (r["site"], r["sku"])),
        "by_site": sorted(sites.values(), key=lambda r: r["site"]),
        "low_stock": low_stock,
        "ageing": [{"bucket": b, "rows": ageing[b]["rows"],
                    "stock_value_cost": round(ageing[b]["stock_value_cost"], 2)}
                   for b in ("0-30d", "31-60d", "61-90d", "90d+", "unknown")
                   if b in ageing],
        "vendors": sorted(
            ({"vendor": v["vendor"], "materials": len(v["materials"]),
              "stock_value_cost": round(v["stock_value_cost"], 2)}
             for v in vendors.values()),
            key=lambda r: -r["stock_value_cost"]),
        "quotations": quotations,
        "sales_orders": sales_orders,
        "totals": {
            "stock_value_cost": round(sum(m["stock_value_cost"] for m in materials), 2),
            "stock_value_selling": round(sum(m["stock_value_selling"] for m in materials), 2),
            "quotation_value": round(sum(q["total_amount"] for q in quotations), 2),
            "sales_order_value": round(sum(o["total_amount"] for o in sales_orders), 2),
            "low_stock_rows": len(low_stock),
        },
    }
