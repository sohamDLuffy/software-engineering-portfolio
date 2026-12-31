<div align="center">

**SOHAM DHURI · SOFTWARE ENGINEERING PORTFOLIO**

# Construction CRM — Projects, Clients, Material Inventory & Sales

### Project enquiries, clients, quotations, site stock, vendors and MIS — automated, SQL-first

![Python](https://img.shields.io/badge/Python-0B1220?style=flat-square&logo=python&logoColor=white) ![FastAPI](https://img.shields.io/badge/FastAPI-0B1220?style=flat-square&logo=fastapi&logoColor=white) ![SQL](https://img.shields.io/badge/SQL-0B1220?style=flat-square) ![tests: 46](https://img.shields.io/badge/tests-61-0E9F6E?style=flat-square&labelColor=1E293B)

[← Portfolio](../) · [Demo dashboard](demo/dashboard.html) · [LinkedIn](https://www.linkedin.com/in/soham-dhuri-79920936b)

</div>

---

A full-stack **construction-company CRM**: prominent **clients** module
(developers, industrial clients, housing societies), **project/site enquiries**
pipeline kanban with validated stage transitions, **quotations** (Draft orders)
and **sales orders**, **material inventory by branch/site** (cement, steel,
RMC, AAC blocks, sand, paint) with **vendors, cost-vs-selling margins, stock
ageing and low-stock alerts**, site follow-up escalation, and a SQL-driven
**MIS dashboard** (KPIs, weighted forecast, funnel, top clients, monthly sales,
inventory-sales margins/ageing), CSV import/export, search/filter/pagination/
sorting, an audit log, and role-based access (Admin / Manager / SalesRep).

> **Conversion note.** This demo was converted from the **original generic
> sales CRM** recreation (leads / customers / products / warehouses) to
> construction language — enquiries / clients / materials / branch-site stock —
> keeping the same tested pipeline, stock-reservation and MIS logic. The
> original generic project remains the resume source described below.

> **Honesty note — clean-room recreation.** The original project on Soham
> Dhuri's resume was built in **C# with SQL Server (May 2025)**. The original
> source files are unavailable and no proprietary company code or data is used
> here. This repository is a clean-room recreation from the resume description,
> **implemented in Python (FastAPI + SQLAlchemy) at Soham's request**, with
> **entirely fictional seed data** (invented companies/people, `example.com`
> emails). The resume states the original system *"reduced manual data entry
> by 50%"* — that figure is a **resume claim about the original project**, not a
> measurement of this recreation, and no new metrics are claimed here.

**Stack:** Python 3.11+ · FastAPI · SQLAlchemy 2.0 · Pydantic v2 · SQLite (demo
default) · PostgreSQL / SQL Server-compatible schema · vanilla JS frontend ·
pytest. Alembic optional for migrations.

**Quick look without running anything:** open [`demo/dashboard.html`](demo/dashboard.html).

---

## Resume mapping

| Resume line (May 2025, C# / SQL Server) | Where it lives in this recreation |
|---|---|
| Full-stack CRM automating lead tracking | `app/routers/leads.py`, pipeline service, kanban UI |
| Customer follow-ups | `app/routers/followups.py`, overdue + escalation logic |
| Sales data pipelines | CSV import/export (`app/services/csv_io.py`), orders flow |
| Intuitive UI | `app/static/` dashboard (KPIs, kanban, table, inventory) |
| Inventory tracking / sales workflows | `app/routers/inventory.py`, `app/routers/orders.py` (stock reservation) |
| CRUD + business logic reduced manual data entry (resume claim: 50%) | Validated transitions, auto probability per stage, CSV bulk import, audit log |
| Optimised queries, real-time customer data | Indexed schema + explicit SQL reporting — see **SQL** below |

## SQL — schema, seed, queries, optimisation

SQL is a first-class part of this project, not an afterthought:

- [`database/schema.sql`](database/schema.sql) — 10 tables (`users`, `customers`,
  `contacts`, `leads`, `follow_up_tasks`, `products`, `inventory_items`,
  `sales_orders`, `order_lines`, `audit_logs`) with primary/foreign keys,
  `CHECK` constraints (stage/source/status vocabularies, non-negative money and
  stock, probability 0–100), unique constraints (email, SKU, order number,
  product+warehouse) and **indexes on every filter/join column** the API uses:
  `leads(stage, owner_id)`, `leads(stage, created_at)`,
  `follow_up_tasks(status, due_at)`, `sales_orders(status, created_at)`, …
  SQLite-runnable as-is, with inline **PostgreSQL / SQL Server dialect notes**
  (`IDENTITY`/`SERIAL`, `DATETIME2`/`TIMESTAMPTZ`, `BIT`, `NVARCHAR`, …).
- [`database/seed.sql`](database/seed.sql) — fictional demo data with relative
  dates so overdue/low-stock examples stay meaningful whenever you run it.
- [`database/queries.sql`](database/queries.sql) — 10 commented reporting
  queries: one-round-trip dashboard KPIs, conversion funnel, weighted pipeline
  forecast, overdue follow-ups with escalation age, low-stock inventory, top
  customers, monthly sales, search+filter+pagination with `COUNT(*) OVER()`,
  conversion by lead source, audit trail. Parameter and per-dialect date
  function notes included.
- **SQLAlchemy models map 1:1 to the schema** (`app/models.py`), and the
  dashboard endpoints run **explicit SQL via `text()`** (`app/services/dashboard.py`)
  mirroring `queries.sql` — aggregates execute in the database over indexed
  columns instead of pulling rows into Python.
- List endpoints filter/sort/paginate **in SQL** (`LIMIT`/`OFFSET` + a `COUNT`
  query), use `joinedload`/`selectinload` to avoid N+1 queries, and bind all
  parameters (no string-interpolated user input).

Verify the SQL yourself:

```bash
sqlite3 /tmp/crm.db < database/schema.sql
sqlite3 /tmp/crm.db < database/seed.sql
sqlite3 /tmp/crm.db < database/queries.sql
```

## Architecture

```mermaid
flowchart LR
  UI["Static frontend<br/>app/static (KPIs · kanban · table)"] --> API
  subgraph API["FastAPI app/"]
    R["Routers<br/>leads · customers · follow-ups<br/>inventory · orders · dashboard · auth"]
    S["Services<br/>pipeline · follow-ups · inventory<br/>csv_io · dashboard (SQL text)"]
    SEC["Demo login<br/>Admin vs Sales/Manager"]
    R --> S
    R --> SEC
  end
  S --> ORM["SQLAlchemy 2.0 models<br/>(mirror database/schema.sql)"]
  ORM --> DB[("SQLite demo<br/>PostgreSQL / SQL Server<br/>via DATABASE_URL")]
  SQL["database/*.sql<br/>schema · seed · queries"] -.-> DB
```

### Entity relationships

```mermaid
erDiagram
  USERS ||--o{ CUSTOMERS : owns
  USERS ||--o{ LEADS : owns
  USERS ||--o{ FOLLOW_UP_TASKS : assigned
  CUSTOMERS ||--o{ CONTACTS : has
  CUSTOMERS ||--o{ LEADS : has
  CUSTOMERS ||--o{ SALES_ORDERS : places
  LEADS ||--o{ FOLLOW_UP_TASKS : has
  LEADS ||--o{ SALES_ORDERS : converts_to
  PRODUCTS ||--|| INVENTORY_ITEMS : stocked_as
  SALES_ORDERS ||--|{ ORDER_LINES : contains
  PRODUCTS ||--o{ ORDER_LINES : ordered_in
```

## Features

- **Lead pipeline** `New → Contacted → Qualified → Proposal → Negotiation → Won/Lost`
  with transition validation: one step forward, one step back for correction,
  `Lost` from any open stage (reason required), terminal stages locked, and
  win-probability auto-set per stage.
- **Follow-ups/tasks** with overdue detection and escalation ladder
  (`due_soon → overdue → escalated (>3d) → critical (>7d)`).
- **Customers & contacts**, **products & inventory** (available = on-hand −
  reserved; low-stock vs reorder level; guarded stock adjustments),
  **sales orders** with a stock lifecycle: Draft reserves nothing,
  Confirmed reserves stock and rejects overselling (including products
  with no inventory record), Cancelled releases the reservation, and
  Fulfilled ships it (on-hand and reserved both drop).
- **Dashboard KPIs** — totals, conversion rate, open/won pipeline value,
  overdue follow-ups, low-stock count — plus funnel, top customers and
  monthly sales, all from explicit SQL.
- **Pipeline intelligence** (`app/services/intelligence.py`) — proactive,
  explainable help instead of passive reporting:
  - **Lead scoring (0–100)** from stage/status, log-scaled deal value,
    recency of last touch and contactability, with the component
    breakdown and reasons returned alongside every score (hot/warm/cold;
    Won/Lost are closed, not ranked).
  - **Priority queue + next-best-action** per lead: overdue follow-up
    first, then passed close dates, stale re-engagement, missing
    follow-up scheduling, then the stage-appropriate move.
  - **Follow-up reminders** bucketed overdue / due today / due soon /
    upcoming, sorted by priority then due time.
  - **Forecast KPIs**: weighted open pipeline (value × probability),
    expected value closing in 30/90 days, close-date-passed value,
    stale leads (untouched ≥14d by default), at-risk value, score mix
    and conversion by lead source. Conversion is `null`, not a fake 0%,
    when nothing has closed yet.
- **Search / filter / pagination / sorting** on list endpoints (in SQL).
- **CSV import/export** for leads with per-row error reporting (valid rows
  import even if some rows fail) — the bulk-entry automation. Export →
  import round-trips stage, probability, customer/owner and lost_reason
  (id/created_at regenerate); non-finite amounts are rejected per-row.
- **Audit log** of creates, transitions, imports, stock adjustments, deletes.
- **Full CRUD in UI + API** — add/edit/delete clients (and contacts), project
  enquiries, follow-ups, quotations/orders (draft lines editable; confirmed
  lines stock-locked) and inventory items (add material + site stock in one
  form; edit material/stock; delete guarded by reservations/order history),
  with client- and server-side validation (required fields, email format,
  non-negative money/stock, reserved ≤ on-hand, duplicate SKU/site checks).
- **Two demo logins** — login screen with fictional accounts: **Admin**
  (full access: deletes, material price changes, CSV import, audit log) and
  **Sales/Manager** (view/add/edit day-to-day records and confirm orders; no
  deletes, price changes, import or audit). Passwords are PBKDF2-hashed,
  login returns a signed token; credentials are not in this repo.

## API

Interactive docs at `/docs` (OpenAPI) once running.

| Method | Path | Purpose | Role |
|---|---|---|---|
| GET | `/api/leads?q&stage&source&owner_id&sort&page&page_size` | Search/filter/paginate leads | any |
| POST | `/api/leads` | Create lead | any |
| GET/PATCH | `/api/leads/{id}` | Read / update lead | any |
| POST | `/api/leads/{id}/transition` | Validated stage change | any |
| DELETE | `/api/leads/{id}` | Delete lead | Admin |
| GET | `/api/leads/export.csv` | Export leads CSV | any |
| POST | `/api/leads/import` | Import leads (raw CSV body) | Admin |
| GET/POST/PATCH/DELETE | `/api/customers`, `/api/customers/contacts` | Clients & contacts CRUD | edit any, delete Admin |
| GET/POST/PATCH/DELETE | `/api/follow-ups`, POST `/api/follow-ups/{id}/complete` | Follow-up tasks CRUD | edit any, delete Admin |
| GET/POST/PATCH/DELETE | `/api/inventory`, `/api/inventory/products`, POST `/api/inventory/items` | Materials + site stock CRUD (add item = material+stock) | Admin+Sales/Manager; delete/price-change Admin |
| GET/POST/PATCH/DELETE | `/api/orders`, PATCH `/api/orders/{id}/status` | Quotations/orders CRUD (draft lines editable) | edit any, status Admin+Sales/Manager, delete Admin |
| GET | `/api/dashboard/kpis` · `/funnel` · `/top-customers` · `/monthly-sales` | SQL reporting | any |
| GET | `/api/dashboard/intelligence?stale_days&top_n` | Scores, priority queue, forecast, stale/at-risk, reminders | any |
| GET | `/api/leads/priority?limit` · `/api/leads/{id}/score` | Ranked queue / one lead's score + next-best-action | any |
| GET | `/api/follow-ups/reminders?horizon_days` | Overdue/today/soon/upcoming reminder buckets | any |
| GET | `/api/dashboard/audit-log` | Audit trail | Admin |
| POST | `/api/auth/login`, GET `/api/auth/me` | Demo login (Admin / Sales-Manager), signed token + permissions | — |
| GET | `/health`, `/` | Health check, dashboard UI | — |

The UI opens on a login screen (two fictional demo accounts, credentials
handed out separately — not in this repo). API calls send
`Authorization: Bearer <token>`; legacy `X-Demo-Role: Admin|Manager|SalesRep`
headers still work for scripts/tests.

## Design & UX

The [standalone demo dashboard](demo/dashboard.html) and the app UI share a
dark premium language: deep-navy surface (`#0F172A`), slate cards
(`#1E293B`), off-white text, and status colours reserved for pipeline stage,
overdue follow-ups and stock warnings. Typography is the native system stack
(`system-ui, "Segoe UI", Roboto`) for a fast, native feel. The layout is
status-first — KPI cards, pipeline intelligence (forecast, priority queue
with scores and next actions, reminder buckets), kanban, inventory —
with section navigation, loading/empty/error states with retry,
keyboard-visible focus, labelled controls, live-region status updates,
escaped rendering of all API text, and a responsive layout that stacks
cleanly on mobile (tables scroll horizontally instead of overflowing).
and the full app adds live search/filter/pagination/sorting and validated
kanban stage transitions. The demo opens with no server and fictional data.

## Setup

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
# → http://127.0.0.1:8000/        dashboard (fictional seed loads on first run)
# → http://127.0.0.1:8000/docs    OpenAPI docs
```

Database selection via `DATABASE_URL` (default `sqlite:///./crm_demo.db`):

```bash
# PostgreSQL (pip install "psycopg[binary]")
DATABASE_URL=postgresql+psycopg://user:pass@localhost:5432/crm uvicorn app.main:app
# SQL Server — the original resume stack (pip install pyodbc + ODBC Driver 18)
DATABASE_URL="mssql+pyodbc://user:pass@localhost:1433/crm?driver=ODBC+Driver+18+for+SQL+Server" uvicorn app.main:app
```

The demo creates tables and seeds fictional data on first startup. For a
managed schema lifecycle use Alembic (`pip install alembic`, autogenerate from
`app.models.Base.metadata`) or apply `database/schema.sql` directly.

## Testing

```bash
pip install -r requirements.txt   # includes pytest + httpx
python -m pytest -q
```

Tests (61) cover pipeline transition rules (full 7×7 matrix),
overdue/escalation logic and boundaries, dashboard KPI SQL vs Python
recomputation (KPIs, funnel, top customers, monthly sales), CSV
parsing/export/round-trip, inventory and order stock lifecycle
(reserve/cancel/fulfil/draft, oversell and duplicate-line rejection),
auth role matrix, FK-orphan and delete-conflict handling, lead scoring /
reminder bucketing / forecast / next-best-action rules and their API
endpoints, and
`database/schema.sql` + `seed.sql` + `queries.sql` execution with
constraint checks — against a throwaway SQLite database with the
fictional seed.

## Project layout

```
app/
  main.py            FastAPI app, lifespan (create tables + seed), static UI
  database.py        engine/session, DATABASE_URL (SQLite/PG/SQL Server)
  models.py          SQLAlchemy 2.0 models mirroring database/schema.sql
  schemas.py         Pydantic v2 request/response models
  security.py        demo logins (Admin/Sales-Manager), token + role policies
  audit.py           audit-log helper
  seed.py            fictional demo data
  services/          pipeline · followups · inventory · csv_io · dashboard (SQL) · intelligence
  routers/           leads · customers · followups · inventory · orders · dashboard · auth
  static/            dashboard frontend (index.html / app.js / styles.css)
database/            schema.sql · seed.sql · queries.sql
demo/dashboard.html  standalone preview, fictional data, no server needed
tests/               pytest suite (unit + API)
```

## Limitations (deliberate, demo scope)

- **Demo auth**: two fictional logins with PBKDF2-hashed passwords and an
  HMAC-signed token — enough to demonstrate Admin vs Sales/Manager
  permissions, not production identity. Replace `app/security.py` with
  JWT/OIDC + a real user table before any real deployment.
- **SQLite demo default**; monthly-sales SQL uses SQLite `strftime` (PostgreSQL
  / SQL Server equivalents are noted in `database/queries.sql`).
- Tables are created with `create_all` for the demo; Alembic migrations are
  optional and not bundled.
- Single-warehouse inventory in the UI (schema supports multiple warehouses);
  no email/calendar integration for follow-up reminders.
- Fictional data only — figures shown in the demo are illustrative, and the
  50% manual-entry reduction remains a resume claim about the original
  C#/SQL Server project, not a result measured here.

---

<div align="center">

Part of the **Soham Dhuri** portfolio · [Software Engineering Portfolio](../) · [LinkedIn](https://www.linkedin.com/in/soham-dhuri-79920936b)

</div>
