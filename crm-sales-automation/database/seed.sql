-- Construction CRM fictional seed (converted from original generic sales CRM).
-- Relative dates keep overdue/low-stock/ageing examples meaningful.
INSERT INTO users (id,name,email,role) VALUES
 (1,'Asha Admin (fictional)','admin@example.com','Admin'),
 (2,'Milan Manager - Projects (fictional)','manager@example.com','Manager'),
 (3,'Riya Sales Engineer (fictional)','rep@example.com','SalesRep'),
 (4,'Dev Site Coordinator (fictional)','dev.rep@example.com','SalesRep');
INSERT INTO customers (id,name,industry,city,email,owner_id) VALUES
 (1, 'Shree Ganesh Developers (fictional)', 'Residential developer', 'Thane', 'projects@ganeshdev.example', 3),
 (2, 'BluePeak Infra Projects (fictional)', 'Industrial construction', 'Bhiwandi', 'site@bluepeak.example', 3),
 (3, 'MetroNest Realty (fictional)', 'Commercial developer', 'Mumbai', 'build@metronest.example', 4),
 (4, 'Sahyadri Warehousing (fictional)', 'Warehouse / logistics park', 'Nashik', 'ops@sahyadri.example', 3),
 (5, 'Sunrise Housing Society (fictional)', 'Housing society redevelopment', 'Navi Mumbai', 'committee@sunrise.example', 4);
INSERT INTO leads (id,title,customer_id,contact_name,email,source,stage,estimated_value,probability,owner_id,lost_reason,created_at) VALUES
 (1,'Tower B RCC + finishing package - Thane site',1,'Client contact 1 (fictional)','enquiry1@example.com','Referral','Negotiation',4500000,85,3,NULL,datetime('now','-20 days')),
 (2,'Warehouse shed fabrication - Bhiwandi site',2,'Client contact 2 (fictional)','enquiry2@example.com','Web','Proposal',2800000,65,3,NULL,datetime('now','-18 days')),
 (3,'Commercial fit-out enquiry - Andheri',3,'Client contact 3 (fictional)','enquiry3@example.com','Campaign','Qualified',1200000,45,4,NULL,datetime('now','-16 days')),
 (4,'Dealer onboarding - building materials',4,'Client contact 4 (fictional)','enquiry4@example.com','WalkIn','Contacted',2000000,25,3,NULL,datetime('now','-14 days')),
 (5,'Society redevelopment material supply',5,'Client contact 5 (fictional)','enquiry5@example.com','Web','New',950000,10,4,NULL,datetime('now','-12 days')),
 (6,'Clubhouse civil works package',1,'Client contact 6 (fictional)','enquiry6@example.com','Referral','Won',3100000,100,3,NULL,datetime('now','-10 days')),
 (7,'Legacy warehouse repair package',2,'Client contact 7 (fictional)','enquiry7@example.com','Other','Lost',1500000,0,4,'Budget deferred (fictional)',datetime('now','-8 days')),
 (8,'Township phase-2 material + civil package',5,'Client contact 8 (fictional)','enquiry8@example.com','Campaign','Proposal',3900000,65,3,NULL,datetime('now','-6 days'));
INSERT INTO follow_up_tasks (lead_id,assignee_id,title,due_at,status,priority,completed_at) VALUES
 (1,3,'Send revised quotation terms - Tower B',datetime('now','-5 days'),'Pending','Urgent',NULL),
 (2,3,'Confirm shed fabrication BOQ criteria',datetime('now','-1 day'),'Pending','High',NULL),
 (3,4,'Site visit + measurement call',datetime('now','+6 hours'),'Pending','Medium',NULL),
 (4,3,'Share material price list with dealer',datetime('now','+2 days'),'Pending','Medium',NULL),
 (6,3,'Project kickoff scheduling',datetime('now','-2 days'),'Done','Low',datetime('now','-2 days'));
INSERT INTO products (id,sku,name,category,unit,vendor_name,cost_price,unit_price) VALUES
 (1,'MAT-CEM-01','OPC 53 Cement - 50kg bag (fictional)','Cement','bag','UltraBuild Cement Distributors (fictional)',340,380),
 (2,'MAT-STL-02','TMT Steel Fe550 (fictional)','Steel','MT','Shree Steel Traders (fictional)',58000,62000),
 (3,'MAT-RMC-03','Ready-mix Concrete M25 (fictional)','Concrete','m3','CityMix RMC (fictional)',5900,6500),
 (4,'MAT-AAC-04','AAC Blocks 600x200x100 - pallet (fictional)','Blocks','pallet','EcoBlock Industries (fictional)',26000,30000),
 (5,'MAT-SND-05','River Sand (fictional)','Aggregates','brass','Riverbed Aggregates (fictional)',5200,6000),
 (6,'MAT-PNT-06','Exterior Paint 20L drum (fictional)','Finishing','drum','ColourKart Supplies (fictional)',7800,9200);
INSERT INTO inventory_items (product_id,warehouse,quantity_on_hand,quantity_reserved,reorder_level,received_at) VALUES
 (1,'Thane Site Store',4200,600,500,datetime('now','-12 days')),(1,'Bhiwandi Yard',1800,200,400,datetime('now','-45 days')),
 (1,'Navi Mumbai Depot',900,100,300,datetime('now','-75 days')),
 (2,'Thane Site Store',8,3,10,datetime('now','-20 days')),(2,'Bhiwandi Yard',42,10,10,datetime('now','-35 days')),
 (2,'Navi Mumbai Depot',25,5,8,datetime('now','-95 days')),
 (3,'Thane Site Store',120,40,50,datetime('now','-2 days')),
 (4,'Thane Site Store',250,30,50,datetime('now','-55 days')),(4,'Bhiwandi Yard',140,20,40,datetime('now','-100 days')),
 (5,'Bhiwandi Yard',180,25,40,datetime('now','-65 days')),(5,'Thane Site Store',95,15,30,datetime('now','-28 days')),
 (6,'Navi Mumbai Depot',160,20,30,datetime('now','-85 days')),(6,'Thane Site Store',110,10,25,datetime('now','-15 days'));
INSERT INTO sales_orders (id,order_number,customer_id,lead_id,owner_id,status,total_amount,created_at) VALUES
 (1,'SO-DEMO-1001',1,6,3,'Confirmed',3100000,datetime('now','-4 days')),
 (2,'SO-DEMO-1002',5,NULL,4,'Fulfilled',720000,datetime('now','-35 days')),
 (3,'QT-DEMO-2001',1,1,3,'Draft',2955000,datetime('now','-3 days')),
 (4,'QT-DEMO-2002',2,2,3,'Draft',2049500,datetime('now','-6 days'));
INSERT INTO order_lines (order_id,product_id,quantity,unit_price) VALUES
 (1,1,2000,380),(1,2,20,62000),(1,3,100,6500),(1,4,15,30000),
 (2,5,60,6000),(2,6,40,9000),
 (3,2,30,61000),(3,1,3000,375),
 (4,2,25,61500),(4,3,80,6400);
INSERT INTO audit_logs (actor,role,action,entity_type,entity_id,details) VALUES
 ('rep@example.com','SalesRep','stage_transition','lead',6,'Negotiation -> Won (fictional construction seed)');
