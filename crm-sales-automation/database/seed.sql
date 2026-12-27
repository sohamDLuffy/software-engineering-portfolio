-- Fictional seed data only (invented companies/people). Run after schema.sql.
-- Relative dates (SQLite datetime('now',...)) keep overdue/demo rows meaningful.
-- PostgreSQL: now() - interval '5 days'. SQL Server: DATEADD(day,-5,SYSUTCDATETIME()).
INSERT INTO users (id,name,email,role) VALUES
 (1,'Asha Admin (fictional)','admin@example.com','Admin'),
 (2,'Milan Manager (fictional)','manager@example.com','Manager'),
 (3,'Riya Rep (fictional)','rep@example.com','SalesRep'),
 (4,'Dev Rep (fictional)','dev.rep@example.com','SalesRep');
INSERT INTO customers (id,name,industry,city,email,owner_id) VALUES
 (1,'Northwind Traders (fictional)','Retail','Pune','hello@northwind.example',3),
 (2,'BluePeak Logistics (fictional)','Logistics','Thane','ops@bluepeak.example',3),
 (3,'Kite & Co Studio (fictional)','Design','Mumbai','studio@kite.example',4),
 (4,'Sahyadri Foods (fictional)','FMCG','Nashik','sales@sahyadri.example',3),
 (5,'OrbitFit Gyms (fictional)','Fitness','Navi Mumbai','team@orbitfit.example',4);
INSERT INTO leads (id,title,customer_id,contact_name,email,source,stage,estimated_value,probability,owner_id,lost_reason,created_at) VALUES
 (1,'POS rollout - 12 stores',1,'Contact 1 (fictional)','lead1@example.com','Referral','Negotiation',450000,85,3,NULL,datetime('now','-20 days')),
 (2,'Warehouse tracking pilot',2,'Contact 2 (fictional)','lead2@example.com','Web','Proposal',280000,65,3,NULL,datetime('now','-18 days')),
 (3,'Brand site + CRM enquiry',3,'Contact 3 (fictional)','lead3@example.com','Campaign','Qualified',120000,45,4,NULL,datetime('now','-16 days')),
 (4,'Distributor onboarding',4,'Contact 4 (fictional)','lead4@example.com','WalkIn','Contacted',200000,25,3,NULL,datetime('now','-14 days')),
 (5,'Membership CRM migration',5,'Contact 5 (fictional)','lead5@example.com','Web','New',95000,10,4,NULL,datetime('now','-12 days')),
 (6,'Inventory module renewal',1,'Contact 6 (fictional)','lead6@example.com','Referral','Won',310000,100,3,NULL,datetime('now','-10 days')),
 (7,'Legacy billing replacement',2,'Contact 7 (fictional)','lead7@example.com','Other','Lost',150000,0,4,'Budget deferred (fictional)',datetime('now','-8 days')),
 (8,'Franchise sales pipeline',5,'Contact 8 (fictional)','lead8@example.com','Campaign','Proposal',390000,65,3,NULL,datetime('now','-6 days'));
INSERT INTO follow_up_tasks (lead_id,assignee_id,title,due_at,status,priority,completed_at) VALUES
 (1,3,'Send revised commercial terms',datetime('now','-5 days'),'Pending','Urgent',NULL),
 (2,3,'Confirm pilot success criteria',datetime('now','-1 day'),'Pending','High',NULL),
 (3,4,'Discovery call',datetime('now','+6 hours'),'Pending','Medium',NULL),
 (4,3,'Share distributor price list',datetime('now','+2 days'),'Pending','Medium',NULL),
 (6,3,'Kickoff scheduling',datetime('now','-2 days'),'Done','Low',datetime('now','-2 days'));
INSERT INTO products (id,sku,name,category,unit_price) VALUES
 (1,'SKU-POS-01','POS Terminal (fictional)','Hardware',25000),
 (2,'SKU-SCN-02','Barcode Scanner (fictional)','Hardware',4500),
 (3,'SKU-LIC-03','CRM Seat Licence / yr (fictional)','Software',12000),
 (4,'SKU-SUP-04','Onboarding Pack (fictional)','Services',30000);
INSERT INTO inventory_items (product_id,warehouse,quantity_on_hand,quantity_reserved,reorder_level) VALUES
 (1,'Main',40,5,10),(2,'Main',8,3,10),(3,'Main',500,40,50),(4,'Main',25,0,5);
INSERT INTO sales_orders (id,order_number,customer_id,lead_id,owner_id,status,total_amount,created_at) VALUES
 (1,'SO-DEMO-1001',1,6,3,'Confirmed',310000,datetime('now','-4 days')),
 (2,'SO-DEMO-1002',5,NULL,4,'Fulfilled',72000,datetime('now','-35 days'));
INSERT INTO order_lines (order_id,product_id,quantity,unit_price) VALUES
 (1,1,8,25000),(1,3,10,11000),(2,3,6,12000);
INSERT INTO audit_logs (actor,role,action,entity_type,entity_id,details) VALUES
 ('rep@example.com','SalesRep','stage_transition','lead',6,'Negotiation -> Won (fictional seed)');
