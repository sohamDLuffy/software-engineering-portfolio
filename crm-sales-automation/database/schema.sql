-- ============================================================================
-- CRM Sales Automation — schema.sql  (SQLite-runnable as-is)
-- Clean-room recreation; fictional demo. Original resume project: C# / SQL Server (May 2025).
--
-- Dialect notes:
--   PostgreSQL : INTEGER PRIMARY KEY -> BIGINT GENERATED ALWAYS AS IDENTITY
--                (or SERIAL); DATETIME -> TIMESTAMPTZ; NUMERIC stays; BOOLEAN stays.
--   SQL Server : INTEGER PRIMARY KEY -> INT IDENTITY(1,1); DATETIME -> DATETIME2;
--                BOOLEAN -> BIT; NUMERIC(14,2) -> DECIMAL(14,2); TEXT -> NVARCHAR(MAX);
--                VARCHAR(n) -> NVARCHAR(n). CURRENT_TIMESTAMP works in all three.
--   Enums are VARCHAR + CHECK here (portable); SQLAlchemy models mirror this.
-- Optimisation: indexes cover every list filter (stage/owner), the overdue
-- scan (status,due_at), funnel grouping (stage,created_at) and order reporting
-- (status,created_at / customer_id). Unique SKU/email/order_number prevent dupes.
-- ============================================================================
PRAGMA foreign_keys = ON;  -- SQLite only; PG/SQL Server enforce FKs by default

CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY,
  name VARCHAR(120) NOT NULL,
  email VARCHAR(255) NOT NULL UNIQUE,
  role VARCHAR(20) NOT NULL DEFAULT 'SalesRep'
       CHECK (role IN ('Admin','Manager','SalesRep')),
  is_active BOOLEAN NOT NULL DEFAULT 1,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS customers (
  id INTEGER PRIMARY KEY,
  name VARCHAR(200) NOT NULL,
  industry VARCHAR(120), city VARCHAR(120),
  email VARCHAR(255), phone VARCHAR(40),
  owner_id INTEGER REFERENCES users(id),
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_customers_name ON customers(name);
CREATE INDEX IF NOT EXISTS ix_customers_industry ON customers(industry);
CREATE INDEX IF NOT EXISTS ix_customers_owner ON customers(owner_id);

CREATE TABLE IF NOT EXISTS contacts (
  id INTEGER PRIMARY KEY,
  customer_id INTEGER NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
  name VARCHAR(160) NOT NULL, email VARCHAR(255), phone VARCHAR(40),
  title VARCHAR(120), is_primary BOOLEAN NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS ix_contacts_customer ON contacts(customer_id);
CREATE INDEX IF NOT EXISTS ix_contacts_email ON contacts(email);

CREATE TABLE IF NOT EXISTS leads (
  id INTEGER PRIMARY KEY,
  title VARCHAR(200) NOT NULL,
  customer_id INTEGER REFERENCES customers(id),
  contact_name VARCHAR(160), email VARCHAR(255), phone VARCHAR(40),
  source VARCHAR(20) NOT NULL DEFAULT 'Web'
         CHECK (source IN ('Web','Referral','Campaign','WalkIn','Other')),
  stage VARCHAR(20) NOT NULL DEFAULT 'New'
        CHECK (stage IN ('New','Contacted','Qualified','Proposal','Negotiation','Won','Lost')),
  estimated_value NUMERIC(14,2) NOT NULL DEFAULT 0 CHECK (estimated_value >= 0),
  probability INTEGER NOT NULL DEFAULT 10 CHECK (probability BETWEEN 0 AND 100),
  owner_id INTEGER REFERENCES users(id),
  expected_close_date DATETIME, lost_reason TEXT,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_leads_stage ON leads(stage);
CREATE INDEX IF NOT EXISTS ix_leads_stage_owner ON leads(stage, owner_id);
CREATE INDEX IF NOT EXISTS ix_leads_stage_created ON leads(stage, created_at);
CREATE INDEX IF NOT EXISTS ix_leads_owner ON leads(owner_id);
CREATE INDEX IF NOT EXISTS ix_leads_customer ON leads(customer_id);
CREATE INDEX IF NOT EXISTS ix_leads_email ON leads(email);
CREATE INDEX IF NOT EXISTS ix_leads_created ON leads(created_at);
CREATE INDEX IF NOT EXISTS ix_leads_source ON leads(source);

CREATE TABLE IF NOT EXISTS follow_up_tasks (
  id INTEGER PRIMARY KEY,
  lead_id INTEGER REFERENCES leads(id) ON DELETE CASCADE,
  customer_id INTEGER REFERENCES customers(id),
  assignee_id INTEGER REFERENCES users(id),
  title VARCHAR(200) NOT NULL, notes TEXT,
  due_at DATETIME NOT NULL,
  status VARCHAR(20) NOT NULL DEFAULT 'Pending'
         CHECK (status IN ('Pending','Done','Cancelled')),
  priority VARCHAR(20) NOT NULL DEFAULT 'Medium'
           CHECK (priority IN ('Low','Medium','High','Urgent')),
  completed_at DATETIME,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_followups_status_due ON follow_up_tasks(status, due_at);
CREATE INDEX IF NOT EXISTS ix_followups_assignee_status_due
  ON follow_up_tasks(assignee_id, status, due_at);
CREATE INDEX IF NOT EXISTS ix_followups_lead ON follow_up_tasks(lead_id);

CREATE TABLE IF NOT EXISTS products (
  id INTEGER PRIMARY KEY,
  sku VARCHAR(60) NOT NULL UNIQUE,
  name VARCHAR(200) NOT NULL, category VARCHAR(120),
  unit VARCHAR(30), vendor_name VARCHAR(200),
  cost_price NUMERIC(14,2) NOT NULL DEFAULT 0 CHECK (cost_price >= 0),
  unit_price NUMERIC(14,2) NOT NULL DEFAULT 0 CHECK (unit_price >= 0),
  is_active BOOLEAN NOT NULL DEFAULT 1
);
CREATE INDEX IF NOT EXISTS ix_products_name ON products(name);
CREATE INDEX IF NOT EXISTS ix_products_category ON products(category);

CREATE TABLE IF NOT EXISTS inventory_items (
  id INTEGER PRIMARY KEY,
  product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
  warehouse VARCHAR(80) NOT NULL DEFAULT 'Main',
  quantity_on_hand INTEGER NOT NULL DEFAULT 0 CHECK (quantity_on_hand >= 0),
  quantity_reserved INTEGER NOT NULL DEFAULT 0 CHECK (quantity_reserved >= 0),
  reorder_level INTEGER NOT NULL DEFAULT 10 CHECK (reorder_level >= 0),
  received_at DATETIME,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CHECK (quantity_reserved <= quantity_on_hand),  -- available can never go negative
  UNIQUE (product_id, warehouse)
);
CREATE INDEX IF NOT EXISTS ix_inventory_product ON inventory_items(product_id);

CREATE TABLE IF NOT EXISTS sales_orders (
  id INTEGER PRIMARY KEY,
  order_number VARCHAR(40) NOT NULL UNIQUE,
  customer_id INTEGER NOT NULL REFERENCES customers(id),
  lead_id INTEGER REFERENCES leads(id),
  owner_id INTEGER REFERENCES users(id),
  status VARCHAR(20) NOT NULL DEFAULT 'Draft'
         CHECK (status IN ('Draft','Confirmed','Fulfilled','Cancelled')),
  total_amount NUMERIC(14,2) NOT NULL DEFAULT 0 CHECK (total_amount >= 0),
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_orders_status_created ON sales_orders(status, created_at);
CREATE INDEX IF NOT EXISTS ix_orders_customer ON sales_orders(customer_id);
CREATE INDEX IF NOT EXISTS ix_orders_created ON sales_orders(created_at);

CREATE TABLE IF NOT EXISTS order_lines (
  id INTEGER PRIMARY KEY,
  order_id INTEGER NOT NULL REFERENCES sales_orders(id) ON DELETE CASCADE,
  product_id INTEGER NOT NULL REFERENCES products(id),
  quantity INTEGER NOT NULL CHECK (quantity > 0),
  unit_price NUMERIC(14,2) NOT NULL CHECK (unit_price >= 0)
);
CREATE INDEX IF NOT EXISTS ix_order_lines_order ON order_lines(order_id);
CREATE INDEX IF NOT EXISTS ix_order_lines_product ON order_lines(product_id);

CREATE TABLE IF NOT EXISTS audit_logs (
  id INTEGER PRIMARY KEY,
  actor VARCHAR(160) NOT NULL, role VARCHAR(30) NOT NULL,
  action VARCHAR(80) NOT NULL, entity_type VARCHAR(80) NOT NULL,
  entity_id INTEGER, details TEXT,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_audit_entity ON audit_logs(entity_type, entity_id);
CREATE INDEX IF NOT EXISTS ix_audit_created ON audit_logs(created_at);
CREATE INDEX IF NOT EXISTS ix_audit_actor ON audit_logs(actor);
