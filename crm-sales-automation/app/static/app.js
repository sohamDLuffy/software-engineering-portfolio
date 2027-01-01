// CRM frontend: demo login (Admin vs Sales/Manager), full CRUD
// forms for clients, enquiries, quotations/orders, inventory items and
// follow-ups, plus KPIs/MIS/kanban. All API text escaped before insertion.
const STAGES=["New","Contacted","Qualified","Proposal","Negotiation","Won","Lost"];
const SOURCES=["Web","Referral","Campaign","WalkIn","Other"];
let page=1,pages=1;const pageSize=10;
let session=null;           // {access_token,email,name,role,role_label,permissions}
let cache={clients:[],contacts:[],vendors:[],leads:[],orders:[],inventory:[],products:[],followups:[]};
const $=id=>document.getElementById(id);
const esc=s=>String(s??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const fmt=n=>"₹"+Number(n||0).toLocaleString("en-IN",{maximumFractionDigits:0});
const setStatus=t=>{$("status").textContent=t};
const can=p=>!!session&&session.permissions.includes(p);

async function api(url,opts={}){
  const r=await fetch(url,{...opts,headers:{"Content-Type":"application/json",
    ...(session?{Authorization:"Bearer "+session.access_token}:{}),...(opts.headers||{})}});
  if(r.status===401&&session){logout("Session expired — sign in again.");throw new Error("Session expired")}
  if(!r.ok){let msg="HTTP "+r.status;
    try{const d=await r.json();
      msg=typeof d.detail==="string"?d.detail:
        (d.detail||[]).map(e=>`${(e.loc||[]).slice(-1)[0]}: ${e.msg}`).join("; ")||msg}catch(e){}
    throw new Error(msg)}
  return r.status===204?null:r.json();
}
const getJSON=u=>api(u);
function errorBox(el,msg,retry){el.innerHTML=`<p class="error" role="alert">${esc(msg)}
  <button type="button" class="retry">Retry</button></p>`;el.querySelector(".retry").onclick=retry}
const actions=(kind,id,extra="")=>`<span class="row-actions">
  <button type="button" data-edit="${kind}" data-id="${id}">Edit</button>${extra}
  ${can("delete")?`<button type="button" class="danger" data-delete="${kind}" data-id="${id}">Delete</button>`:""}
  </span>`;

function route(){
 const path=location.pathname.replace(/^\/crm\/?/,"");
 const page=path||"overview";
 const pageMap={overview:["dashboard"],clients:["clients-section","vendors-section","contacts-section"],enquiries:["pipeline","leads-section"],
                orders:["orders-section"],inventory:["inventory-section"],mis:["intelligence"],
                followups:["reminders"]};
 const moduleTitles={overview:"Overview",clients:"Clients + Vendors",enquiries:"Enquiries",
                     orders:"Orders",inventory:"Inventory",mis:"MIS / Forecast",followups:"Site Follow-ups"};
 const targets=new Set(pageMap[page]||["dashboard"]);
 document.querySelectorAll(".crm-page").forEach(s=>s.classList.toggle("active",targets.has(s.dataset.page)));
 document.querySelectorAll(".module-dashboard").forEach(h=>h.classList.toggle("active",h.dataset.module===page));
 document.querySelectorAll(".sidebar a").forEach(a=>a.classList.toggle("active",a.pathname===`/crm/${page}`));
 $("module-title").textContent=moduleTitles[page]||"Overview";
 document.title=`${moduleTitles[page]||"Overview"} — Construction CRM`;
}
window.addEventListener("hashchange",route);

/* ---------------- login ---------------- */
function showApp(){
  document.title="Dashboard";
  $("login-screen").hidden=true;$("app").hidden=false;
  $("user-name").textContent=`${session.name} (${session.email})`;
  $("user-role").textContent=session.role_label;
  $("csv-import-button").hidden=!can("import");
  $("audit-toggle").hidden=!can("audit");
  load();
  route();
}
function logout(msg){
  document.title="Login";
  session=null;localStorage.removeItem("crm-session");
  $("app").hidden=true;$("login-screen").hidden=false;
  if(msg){const e=$("login-error");e.textContent=msg;e.hidden=false}
}
$("login-form").addEventListener("submit",async ev=>{
  ev.preventDefault();
  const email=$("login-email").value.trim(),password=$("login-password").value;
  const err=$("login-error");err.hidden=true;
  if(!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)){err.textContent="Enter a valid email address.";err.hidden=false;return}
  if(!password){err.textContent="Enter your password.";err.hidden=false;return}
  $("login-submit").disabled=true;
  try{session=await api("/api/auth/login",{method:"POST",body:JSON.stringify({email,password})});
    localStorage.setItem("crm-session",JSON.stringify(session));showApp()}
  catch(e){err.textContent=e.message;err.hidden=false}
  finally{$("login-submit").disabled=false}
});
$("logout").onclick=()=>logout();

/* ---------------- rendering ---------------- */
function renderKpis(k){$("kpis").innerHTML=
 [["Project enquiries",k.total_leads],["Conversion",k.conversion_rate_pct+"%"],
  ["Open enquiry pipeline",fmt(k.open_pipeline_value)],["Won projects",fmt(k.won_value)],
  ["Overdue site follow-ups",k.overdue_follow_ups],["Low-stock materials",k.low_stock_items]]
 .map(([l,v])=>`<div class="card kpi"><b>${esc(v)}</b><span>${esc(l)}</span></div>`).join("")}

function renderIntelligence(d){
 const f=d.forecast,k=d.kpis;
 $("forecast").innerHTML=
  [["Weighted forecast (open)",fmt(f.weighted_open_pipeline),"value × win probability"],
   ["Expected next 30 days",fmt(f.next_30_days.weighted_value),f.next_30_days.leads+" lead(s) due to close"],
   ["Stale leads",k.stale_leads,"untouched ≥ "+k.stale_days_threshold+" days"],
   ["At-risk value",fmt(k.at_risk_value),"stale or overdue follow-up"],
   ["Score mix",`${d.score_mix.hot} hot · ${d.score_mix.warm} warm · ${d.score_mix.cold} cold`,"open leads"]]
  .map(([l,v,h])=>`<div class="mini"><span>${esc(l)}</span><b>${esc(v)}</b><small>${esc(h)}</small></div>`).join("");
 $("priority").innerHTML=d.priority_queue.length?d.priority_queue.map(r=>
  `<article class="priority-row">
     <span class="score grade-${esc(r.grade)}">${r.score}<small>${esc(r.grade)}</small></span>
     <div><strong>${esc(r.title)}</strong>
       <span class="muted">${esc(r.stage)} · ${fmt(r.estimated_value)} · ${r.probability}%</span>
       <p class="action">Next: ${esc(r.next_best_action.action)}
         <span class="badge prio-${esc(r.next_best_action.priority)}">${esc(r.next_best_action.priority)}</span><br>
         <small class="muted">${esc(r.next_best_action.reason)}</small></p></div>
   </article>`).join("")
  :`<p class="empty">No open leads to prioritise — add an enquiry to get started.</p>`;
 const rem=d.reminders;
 const bucket=(title,rows,cls)=>`<div class="bucket"><h4>${title} <span class="badge">${rows.length}</span></h4>${
   rows.length?rows.map(t=>`<p class="${cls}">${esc(t.title)}<br><small>due ${esc(new Date(t.due_at).toLocaleString())} · ${esc(t.priority)}${t.days_overdue?` · ${t.days_overdue}d overdue`:""}</small></p>`).join("")
   :`<p class="empty">Nothing here.</p>`}</div>`;
 $("reminder-buckets").innerHTML=`<div class="buckets">
   ${bucket("Overdue",rem.overdue,"overdue")}${bucket("Due today",rem.due_today,"due")}
   ${bucket("Due soon (7d)",rem.due_soon,"")}${bucket("Later",rem.upcoming,"muted")}</div>`;
}


function barRows(rows,max,format=v=>v){
 return rows.map(([label,value])=>`<div class="bar-row"><span>${esc(label)}</span>
  <span class="bar-track"><span class="bar-fill" style="width:${max?Math.max(3,Math.round(value/max*100)):0}%"></span></span>
  <b>${esc(format(value))}</b></div>`).join("")||`<p class="empty">No data yet.</p>`}
function summaryTable(headers,rows,empty){
 return rows.length?`<div class="table-wrap"><table><thead><tr>${headers.map(h=>`<th>${esc(h)}</th>`).join("")}</tr></thead>
  <tbody>${rows.join("")}</tbody></table></div>`:`<p class="empty">${esc(empty)}</p>`}
function renderDashboard(k,intel,mis){
 const quotes=cache.orders.filter(o=>o.status==="Draft");
 const sales=cache.orders.filter(o=>o.status!=="Draft");
 const sum=(rows,f)=>rows.reduce((a,r)=>a+Number(f(r)||0),0);
 const stageRows=STAGES.map(st=>[st,cache.leads.filter(l=>l.stage===st).length]);
 const low=cache.inventory.filter(i=>i.is_low_stock);
 const pending=cache.followups.filter(t=>t.status==="Pending");
 const overdue=pending.filter(t=>t.is_overdue);
 const topClients=[...cache.clients].slice(0,5);
 const recentOrders=[...cache.orders].slice(0,5);
 const priority=(intel.priority_queue||[]).slice(0,5);
 $("dashboard-summary").innerHTML=`
  <article class="card dash-card"><h3>Clients</h3>
    <p class="dash-big">${cache.clients.length}</p>
    ${summaryTable(["Client","City / site"],topClients.map(c=>`<tr><td>${esc(c.name)}</td><td>${esc(c.city||"—")}</td></tr>`),"No clients yet.")}
    <a href="#clients-section">View / add clients →</a></article>
  <article class="card dash-card"><h3>Enquiries by stage</h3>
    <p class="dash-big">${cache.leads.length} <small>enquiries · ${fmt(k.open_pipeline_value)} open</small></p>
    ${barRows(stageRows,Math.max(1,...stageRows.map(r=>r[1])))}
    <a href="#leads-section">View / add enquiries →</a></article>
  <article class="card dash-card"><h3>Quotations & sales orders</h3>
    ${barRows([["Quotations",sum(quotes,o=>o.total_amount)],["Sales orders",sum(sales,o=>o.total_amount)]],
      Math.max(1,sum(quotes,o=>o.total_amount),sum(sales,o=>o.total_amount)),fmt)}
    ${summaryTable(["Number","Client","Status","Value"],recentOrders.map(o=>`<tr><td>${esc(o.order_number)}</td><td>${esc(o.customer_name)}</td><td>${esc(o.status)}</td><td>${fmt(o.total_amount)}</td></tr>`),"No quotations or orders yet.")}
    <a href="#orders-section">View / add quotations & orders →</a></article>
  <article class="card dash-card"><h3>Inventory</h3>
    <p class="dash-big">${fmt(mis.totals.stock_value_selling)} <small>stock at selling price</small></p>
    ${barRows(mis.by_site.map(x=>[x.site,x.stock_value_selling]),
      Math.max(1,...mis.by_site.map(x=>x.stock_value_selling)),fmt)}
    <p class="${low.length?"low":"ok"}">${low.length?`⚠ ${low.length} low-stock: ${low.map(i=>esc(i.product_name)+" at "+esc(i.warehouse)).join(", ")}`:"✓ No low-stock materials"}</p>
    <a href="#inventory-section">View / add inventory →</a></article>
  <article class="card dash-card"><h3>Follow-ups</h3>
    <p class="dash-big">${pending.length} <small>pending · ${overdue.length} overdue</small></p>
    ${summaryTable(["Follow-up","Due","Priority"],pending.slice(0,5).map(t=>`<tr><td>${esc(t.title)}</td><td class="${t.is_overdue?"overdue":""}">${esc(new Date(t.due_at).toLocaleDateString())}</td><td>${esc(t.priority)}</td></tr>`),"No pending follow-ups.")}
    <a href="#reminders">View / add follow-ups →</a></article>
  <article class="card dash-card"><h3>Forecast & priority</h3>
    <p class="dash-big">${fmt(intel.forecast.weighted_open_pipeline)} <small>weighted forecast</small></p>
    <p class="muted">Expected next 30 days: ${fmt(intel.forecast.next_30_days.weighted_value)} · At-risk value: ${fmt(intel.kpis.at_risk_value)}</p>
    ${summaryTable(["Work first","Stage","Value"],priority.map(r=>`<tr><td>${esc(r.title)}</td><td>${esc(r.stage)}</td><td>${fmt(r.estimated_value)}</td></tr>`),"No open enquiries to prioritise.")}
    <a href="#intelligence">Full MIS / forecast →</a></article>`;
}

const TRANSITIONS={
 "New":["Contacted","Lost"],"Contacted":["New","Qualified","Lost"],
 "Qualified":["Contacted","Proposal","Lost"],"Proposal":["Qualified","Negotiation","Lost"],
 "Negotiation":["Proposal","Won","Lost"],"Won":[],"Lost":[]};
const allowedTransitions=stage=>TRANSITIONS[stage]||[];

function renderKanban(leads){$("kanban").innerHTML=STAGES.map(s=>{
 const rows=leads.filter(l=>l.stage===s);
 return `<div class="col"><h3>${s} <span class="badge">${rows.length}</span></h3>${
  rows.map(l=>`<div class="lead">${esc(l.title)}<br><span class="muted">${fmt(l.estimated_value)} · ${l.probability}%</span>
    ${allowedTransitions(l.stage).length?`<button type="button" data-transition="${l.id}" class="transition-btn">Move stage</button>`:""}</div>`).join("")
  ||`<p class="empty">No enquiries</p>`}</div>`}).join("")}

function renderLeads(items,total){pages=Math.max(1,Math.ceil(total/pageSize));
 $("leads").innerHTML=items.length?items.map(l=>
  `<tr><td>${esc(l.title)}</td><td><span class="badge">${esc(l.stage)}</span></td>
   <td>${fmt(l.estimated_value)}</td><td>${l.probability}%</td><td>${esc(l.source)}</td>
   <td>${actions("lead",l.id,allowedTransitions(l.stage).length
     ?`<button type="button" data-transition="${l.id}">Move stage</button>`:"")}</td></tr>`).join("")
  :`<tr><td colspan="6" class="empty">No enquiries match — clear search/filter or add one.</td></tr>`;
 $("pageinfo").textContent=`Page ${page} of ${pages} · ${total} enquiries`;
 $("prev").disabled=page<=1;$("next").disabled=page>=pages}

async function loadLeads(){const q=$("q").value,st=$("stage").value;
 const sort=$("lead-sort").value,desc=sort==="title"?"false":"true";
 const d=await getJSON(`/api/leads?page=${page}&page_size=${pageSize}&q=${encodeURIComponent(q)}${st?"&stage="+encodeURIComponent(st):""}&sort=${sort}&desc=${desc}`);
 renderLeads(d.items,d.total);
 const all=await getJSON("/api/leads?page_size=100");cache.leads=all.items;renderKanban(all.items)}

function renderClients(){const rows=cache.clients;
 $("clients").innerHTML=rows.length?
  `<div class="table-wrap"><table><thead><tr><th>Client</th><th>Type</th><th>City / site region</th><th>Email</th><th>Phone</th><th>Actions</th></tr></thead><tbody>${
   rows.map(c=>`<tr><td><strong>${esc(c.name)}</strong>
    <button type="button" data-invoice-client="${c.id}" class="invoice-btn">Invoice</button></td><td>${esc(c.industry||"")}</td>
    <td>${esc(c.city||"")}</td><td>${esc(c.email||"")}</td><td>${esc(c.phone||"")}</td>
    <td>${actions("client",c.id)}</td></tr>`).join("")}</tbody></table></div>`
  :`<p class="empty">No clients yet — use “Add client”.</p>`}

function renderVendors(){const rows=cache.vendors;
 $("vendors").innerHTML=rows.length?
  `<div class="table-wrap"><table><thead><tr><th>Vendor</th><th>Category</th><th>Contact</th><th>Email</th><th>Phone</th><th>Actions</th></tr></thead><tbody>${
   rows.map(v=>`<tr><td><strong>${esc(v.name)}</strong></td><td>${esc(v.category||"")}</td>
    <td>${esc(v.contact_name||"")}</td><td>${esc(v.email||"")}</td><td>${esc(v.phone||"")}</td>
    <td>${actions("vendor",v.id)}</td></tr>`).join("")}</tbody></table></div>`
  :`<p class="empty">No vendors yet — use “Add vendor”.</p>`}

function renderContacts(){const rows=cache.contacts;
 const clientName=id=>cache.clients.find(c=>c.id===id)?.name||"—";
 $("contacts").innerHTML=rows.length?
  `<div class="table-wrap"><table><thead><tr><th>Client</th><th>Contact</th><th>Title</th><th>Email</th><th>Phone</th><th>Primary</th><th>Actions</th></tr></thead><tbody>${
   rows.map(c=>`<tr><td>${esc(clientName(c.customer_id))}</td><td><strong>${esc(c.name)}</strong></td>
    <td>${esc(c.title||"")}</td><td>${esc(c.email||"")}</td><td>${esc(c.phone||"")}</td>
    <td>${c.is_primary?"Yes":"No"}</td><td>${actions("contact",c.id)}</td></tr>`).join("")}</tbody></table></div>`
  :`<p class="empty">No contacts yet — use “Add contact”.</p>`}

function renderAudit(rows){$("audit-log").innerHTML=rows.length?
 `<div class="table-wrap"><table><thead><tr><th>When</th><th>Actor</th><th>Role</th><th>Action</th><th>Entity</th><th>Details</th></tr></thead><tbody>${
  rows.map(a=>`<tr><td>${esc(new Date(a.created_at).toLocaleString())}</td><td>${esc(a.actor)}</td><td>${esc(a.role)}</td>
   <td>${esc(a.action)}</td><td>${esc(a.entity_type)}${a.entity_id?` #${a.entity_id}`:""}</td><td>${esc(a.details||"")}</td></tr>`).join("")}</tbody></table></div>`
 :`<p class="empty">No audit records.</p>`}

function renderOrders(){const rows=cache.orders;
 const table=(title,list)=>`<h3>${title}</h3>`+(list.length?
  `<div class="table-wrap"><table><thead><tr><th>Number</th><th>Client</th><th>Status</th><th>Value</th><th>Lines</th><th>Actions</th></tr></thead><tbody>${
   list.map(o=>`<tr><td>${esc(o.order_number)}</td><td>${esc(o.customer_name)}</td>
    <td><span class="badge">${esc(o.status)}</span></td><td>${fmt(o.total_amount)}</td>
    <td>${o.lines.length}</td><td>${actions("order",o.id,
      o.status==="Draft"?`<button type="button" data-status="Confirmed" data-id="${o.id}">Confirm order</button>`:
      o.status==="Confirmed"?`<button type="button" data-status="Fulfilled" data-id="${o.id}">Fulfil</button>
        <button type="button" data-status="Cancelled" data-id="${o.id}">Cancel</button>`:"")}</td></tr>`).join("")}
   </tbody></table></div>`:`<p class="empty">None yet.</p>`);
 $("orders").innerHTML=table("Quotations (draft)",rows.filter(o=>o.status==="Draft"))
  +table("Sales orders",rows.filter(o=>o.status!=="Draft"))}

function renderInventory(){const rows=cache.inventory;
 $("inventory").innerHTML=rows.length?
  `<div class="table-wrap"><table><thead><tr><th>Material</th><th>Branch / site</th><th>Vendor</th>
   <th>On hand</th><th>Reserved</th><th>Available</th><th>Reorder</th><th>Margin</th><th>Status</th><th>Actions</th></tr></thead><tbody>${
   rows.map(i=>`<tr><td>${esc(i.product_name)}<br><small class="muted">${esc(i.sku)} · per ${esc(i.unit||"unit")}</small></td>
    <td>${esc(i.warehouse)}</td><td>${esc(i.vendor_name||"")}</td>
    <td>${i.quantity_on_hand}</td><td>${i.quantity_reserved}</td><td>${i.available} ${esc(i.unit||"")}</td>
    <td>${i.reorder_level}</td><td>${i.margin_pct==null?"—":i.margin_pct+"%"}</td>
    <td class="${i.is_low_stock?"low":"ok"}">${i.is_low_stock?"⚠ Low stock":"✓ In stock"}</td>
    <td>${actions("inventory",i.id,can("delete")?`<button type="button" class="danger" data-delete-product="${i.product_id}">Delete material</button>`:"")}</td></tr>`).join("")}</tbody></table></div>`
  :`<p class="empty">No material stock yet — use “Add inventory item”.</p>`}

function renderFollowups(){const rows=cache.followups;
 $("followups").innerHTML=rows.length?
  `<div class="table-wrap"><table><thead><tr><th>Follow-up</th><th>Due</th><th>Priority</th><th>Status</th><th>Actions</th></tr></thead><tbody>${
   rows.map(t=>`<tr><td>${esc(t.title)}${t.notes?`<br><small class="muted">${esc(t.notes)}</small>`:""}</td>
    <td class="${t.is_overdue?"overdue":""}">${esc(new Date(t.due_at).toLocaleString())}${t.is_overdue?" (overdue)":""}</td>
    <td><span class="badge prio-${esc(t.priority.toLowerCase())}">${esc(t.priority)}</span></td>
    <td>${esc(t.status)}</td><td>${actions("followup",t.id,
      t.status==="Pending"?`<button type="button" data-complete="${t.id}">Complete</button>`:"")}</td></tr>`).join("")}
   </tbody></table></div>`
  :`<p class="empty">No follow-ups yet — use “Add follow-up”.</p>`}

async function load(){
 try{
  $("csv-import-button").hidden=!can("import");
  $("audit-toggle").hidden=!can("audit");
  const kpis=await getJSON("/api/dashboard/kpis");renderKpis(kpis);
  const intel=await getJSON("/api/dashboard/intelligence");renderIntelligence(intel);
  cache.clients=(await getJSON("/api/customers?page_size=100")).items;renderClients();
  cache.contacts=(await Promise.all(cache.clients.map(c=>getJSON(`/api/customers/${c.id}/contacts`)))).flat();
  renderContacts();
  cache.vendors=await getJSON("/api/vendors");renderVendors();
  await loadLeads();
  cache.orders=(await getJSON("/api/orders?page_size=100")).items;renderOrders();
  cache.inventory=(await getJSON("/api/inventory?page_size=100")).items;renderInventory();
  cache.products=await getJSON("/api/inventory/products");
  cache.followups=(await getJSON("/api/follow-ups?page_size=100")).items;renderFollowups();
  const mis=await getJSON("/api/dashboard/inventory-sales");
  $("inventory-mis").innerHTML=
   `<div class="forecast">${mis.by_site.map(x=>`<div class="mini"><span>${esc(x.site)}</span>
     <b>${fmt(x.stock_value_selling)}</b><small>stock at selling · cost ${fmt(x.stock_value_cost)} · margin ${x.margin_pct}% · ${x.low_stock} low-stock</small></div>`).join("")}</div>`
   +`<p><strong>Stock ageing (at cost):</strong> ${mis.ageing.map(a=>`${esc(a.bucket)}: ${a.rows} row(s), ${fmt(a.stock_value_cost)}`).join(" · ")}</p>`
   +`<p><strong>Vendors:</strong> ${mis.vendors.map(v=>`${esc(v.vendor)} (${v.materials} material(s), ${fmt(v.stock_value_cost)} stock at cost)`).join(" · ")}</p>`
   +`<p class="muted">Quotation pipeline ${fmt(mis.totals.quotation_value)} · Sales orders ${fmt(mis.totals.sales_order_value)} · Total stock ${fmt(mis.totals.stock_value_selling)} at selling / ${fmt(mis.totals.stock_value_cost)} at cost.</p>`;
  renderDashboard(kpis,intel,mis);
  setStatus(`Signed in as ${session.role_label}. Live fictional demo data — add/edit records with the buttons; changes save to the API.`);
 }catch(e){setStatus("Could not load dashboard: "+e.message)}
}

/* ---------------- generic add/edit modal ---------------- */
let modalSave=null;
function fieldHTML(f){
 const v=f.value??"";
 if(f.type==="select")return `<label>${esc(f.label)}${f.required?" *":""}
   <select name="${f.name}" ${f.required?"required":""}>${f.options.map(o=>
     `<option value="${esc(o.value)}" ${String(o.value)===String(v)?"selected":""}>${esc(o.label)}</option>`).join("")}</select></label>`;
 if(f.type==="textarea")return `<label class="wide">${esc(f.label)}
   <textarea name="${f.name}" rows="2">${esc(v)}</textarea></label>`;
 return `<label>${esc(f.label)}${f.required?" *":""}
   <input name="${f.name}" type="${f.type||"text"}" value="${esc(v)}"
     ${f.required?"required":""} ${f.min!=null?`min="${f.min}"`:""}
     ${f.max!=null?`max="${f.max}"`:""} ${f.step?`step="${f.step}"`:""}
     ${f.placeholder?`placeholder="${esc(f.placeholder)}"`:""}></label>`;
}
function openModal(title,fields,onSave,extraHTML=""){
 $("modal-title").textContent=title;
 $("modal-fields").innerHTML=fields.map(fieldHTML).join("")+extraHTML;
 $("modal-error").hidden=true;$("modal-backdrop").hidden=false;
 modalSave=onSave;
 const first=$("modal-fields").querySelector("input,select,textarea");if(first)first.focus();
}
function closeModal(){$("modal-backdrop").hidden=true;modalSave=null;$("modal-save").textContent="Save"}
$("modal-close").onclick=closeModal;$("modal-cancel").onclick=closeModal;
$("modal-backdrop").addEventListener("click",e=>{if(e.target.id==="modal-backdrop")closeModal()});
function formValues(){const out={};
 new FormData($("modal-form")).forEach((v,k)=>{out[k]=typeof v==="string"?v.trim():v});return out}
function validate(fields,vals){
 for(const f of fields){const v=vals[f.name];
  if(f.required&&(v===""||v==null))return `${f.label} is required.`;
  if(v===""||v==null)continue;
  if(f.type==="email"&&!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(v))return `${f.label} must be a valid email.`;
  if(f.type==="number"){const n=Number(v);
    if(!Number.isFinite(n))return `${f.label} must be a number.`;
    if(f.min!=null&&n<f.min)return `${f.label} must be at least ${f.min}.`;
    if(f.max!=null&&n>f.max)return `${f.label} must be at most ${f.max}.`}}
 return null;
}
$("modal-form").addEventListener("submit",async ev=>{
 ev.preventDefault();if(!modalSave)return;
 const err=$("modal-error");err.hidden=true;$("modal-save").disabled=true;
 try{await modalSave(formValues());closeModal();await load()}
 catch(e){err.textContent=e.message;err.hidden=false}
 finally{$("modal-save").disabled=false}
});
const num=(v,fallback=null)=>v===""||v==null?fallback:Number(v);
const opt=v=>v===""?null:v;
const clientOptions=(sel)=>[{value:"",label:"— No client —"},
  ...cache.clients.map(c=>({value:c.id,label:c.name}))];
const leadOptions=()=>[{value:"",label:"— No enquiry —"},
  ...cache.leads.map(l=>({value:l.id,label:l.title}))];

/* ---------------- CRUD forms ---------------- */
function clientForm(c=null){
 const fields=[
  {name:"name",label:"Client name",required:true,value:c?.name},
  {name:"industry",label:"Client type",value:c?.industry,placeholder:"Residential developer"},
  {name:"city",label:"City / site region",value:c?.city},
  {name:"email",label:"Email",type:"email",value:c?.email},
  {name:"phone",label:"Phone",value:c?.phone}];
 openModal(c?"Edit client":"Add client",fields,async v=>{
  const e=validate(fields,v);if(e)throw new Error(e);
  const body={name:v.name,industry:opt(v.industry),city:opt(v.city),email:opt(v.email),phone:opt(v.phone)};
  await api(c?`/api/customers/${c.id}`:"/api/customers",
            {method:c?"PATCH":"POST",body:JSON.stringify(body)});
  setStatus(c?"Client updated.":"Client added.")});
}
function vendorForm(v=null){
 const fields=[
  {name:"name",label:"Vendor name",required:true,value:v?.name},
  {name:"category",label:"Category",value:v?.category},
  {name:"contact_name",label:"Contact name",value:v?.contact_name},
  {name:"email",label:"Email",type:"email",value:v?.email},
  {name:"phone",label:"Phone",value:v?.phone}];
 openModal(v?"Edit vendor":"Add vendor",fields,async x=>{
  const e=validate(fields,x);if(e)throw new Error(e);
  const body={name:x.name,category:opt(x.category),contact_name:opt(x.contact_name),
    email:opt(x.email),phone:opt(x.phone)};
  await api(v?`/api/vendors/${v.id}`:"/api/vendors",
    {method:v?"PATCH":"POST",body:JSON.stringify(body)});
  setStatus(v?"Vendor updated.":"Vendor added.")});
}
function contactForm(c=null){
 const fields=[
  {name:"customer_id",label:"Client",type:"select",required:true,
   options:cache.clients.map(x=>({value:x.id,label:x.name})),
   value:c?.customer_id??cache.clients[0]?.id},
  {name:"name",label:"Contact name",required:true,value:c?.name},
  {name:"title",label:"Job title",value:c?.title},
  {name:"email",label:"Email",type:"email",value:c?.email},
  {name:"phone",label:"Phone",value:c?.phone},
  {name:"is_primary",label:"Primary contact",type:"select",value:c?.is_primary?"true":"false",
   options:[{value:"false",label:"No"},{value:"true",label:"Yes"}]}];
 openModal(c?"Edit contact":"Add contact",fields,async x=>{
  const e=validate(fields,x);if(e)throw new Error(e);
  const body={customer_id:num(x.customer_id),name:x.name,title:opt(x.title),
    email:opt(x.email),phone:opt(x.phone),is_primary:x.is_primary==="true"};
  await api(c?`/api/customers/contacts/${c.id}`:"/api/customers/contacts",
    {method:c?"PATCH":"POST",body:JSON.stringify(body)});
  setStatus(c?"Contact updated.":"Contact added.")});
}
function invoiceOrderOptions(clientId){
 return cache.orders.filter(o=>o.customer_id===Number(clientId)).map(o=>({
  value:o.id,label:`${o.order_number} · ${o.status} · ${fmt(o.total_amount)}`}));
}
async function loadInvoiceOrders(clientId){
  if(!clientId)return;
  const d=await getJSON(`/api/orders?customer_id=${clientId}&page_size=100`);
  const ids=new Set(cache.orders.map(o=>o.id));
  cache.orders=[...cache.orders,...d.items.filter(o=>!ids.has(o.id))];
}
function getInvoiceData(v){
 const client=cache.clients.find(c=>c.id===Number(v.client_id));
 const order=cache.orders.find(o=>o.id===Number(v.order_id));
 if(!client||!order)throw new Error("Select a client and their quotation/order.");
 const amount=v.amount_override===""?Number(order.total_amount):Number(v.amount_override);
 if(!Number.isFinite(amount)||amount<0)throw new Error("Amount override must be zero or greater.");
 const date=new Date();
 return {client,order,amount,date,
  number:`INV-${date.toISOString().slice(0,10).replace(/-/g,"")}-${order.id}`,
  dateLabel:date.toLocaleDateString("en-IN")};
}
function invoiceText(d){
 return `Invoice ${d.number}\nDate: ${d.dateLabel}\nClient: ${d.client.name}\nOrder/Quotation: ${d.order.order_number} (${d.order.status})\nAmount: INR ${d.amount.toLocaleString("en-IN",{maximumFractionDigits:2})}`;
}
function generateInvoicePDF(v){
 const d=getInvoiceData(v);
 if(!window.jspdf?.jsPDF)throw new Error("jsPDF CDN did not load. Check your internet connection.");
 const doc=new window.jspdf.jsPDF();
 doc.setFontSize(22);doc.text("INVOICE",20,25);
 doc.setFontSize(11);
 doc.text(`Invoice number: ${d.number}`,20,40);
 doc.text(`Date: ${d.dateLabel}`,20,48);
 doc.text(`Client: ${d.client.name}`,20,58);
 doc.text(`Order/Quotation: ${d.order.order_number} (${d.order.status})`,20,68);
 doc.text(`Amount: INR ${d.amount.toLocaleString("en-IN",{maximumFractionDigits:2})}`,20,78);
 doc.text(`Email: ${d.client.email||"—"}`,20,88);
 doc.text(`Phone: ${d.client.phone||"—"}`,20,96);
 doc.save(`${d.number}.pdf`);
 setStatus(`Invoice ${d.number} downloaded.`);
}
function invoiceHandoff(kind){
 const d=getInvoiceData(formValues());
 const subject=`Invoice ${d.number} — ${d.client.name}`;
 const text=invoiceText(d);
 if(kind==="email"){
  const recipient=d.client.email||"";
  window.location.href=`mailto:${recipient}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(text)}`;
 }else{
  const digits=(d.client.phone||"").replace(/\D/g,"");
  const url=digits?`https://wa.me/${digits}?text=${encodeURIComponent(text)}`
    :`https://wa.me/?text=${encodeURIComponent(text)}`;
  window.open(url,"_blank","noopener");
 }
 setStatus(`${kind==="email"?"Email":"WhatsApp"} handoff opened — complete/send in the opened app.`);
}
async function openInvoice(clientId=null){
 const initial=clientId||cache.clients[0]?.id||"";
 await loadInvoiceOrders(initial);
 const fields=[
  {name:"client_id",label:"Client",type:"select",required:true,
   options:cache.clients.map(c=>({value:c.id,label:c.name})),value:initial},
  {name:"order_id",label:"Quotation / order",type:"select",required:true,
   options:invoiceOrderOptions(initial),value:""},
  {name:"amount_override",label:"Amount override (blank = order value)",
   type:"number",min:0,step:"any",value:""}];
 openModal("Generate invoice",fields,v=>generateInvoicePDF(v),
  `<div class="wide"><p class="hint">Email / WhatsApp buttons open draft/handoff only; automated sending requires SMTP/WhatsApp credentials.</p>
   <div class="modal-actions"><button type="button" data-invoice-email>Email draft (mailto)</button>
   <button type="button" data-invoice-whatsapp>WhatsApp draft (wa.me)</button></div></div>`);
 $("modal-save").textContent="Download PDF";
 const clientSelect=$("modal-fields").querySelector('[name="client_id"]');
 const orderSelect=$("modal-fields").querySelector('[name="order_id"]');
 clientSelect.addEventListener("change",async()=>{
  try{await loadInvoiceOrders(clientSelect.value)}
  catch(e){alert(e.message);return}
  const options=invoiceOrderOptions(clientSelect.value);
  orderSelect.innerHTML=options.map(o=>`<option value="${o.value}">${esc(o.label)}</option>`).join("");
 });
}
function leadForm(l=null){
 const fields=[
  {name:"title",label:"Project / site enquiry",required:true,value:l?.title},
  {name:"customer_id",label:"Client",type:"select",options:clientOptions(),value:l?.customer_id??""},
  {name:"contact_name",label:"Contact name",value:l?.contact_name},
  {name:"email",label:"Email",type:"email",value:l?.email},
  {name:"phone",label:"Phone",value:l?.phone},
  {name:"source",label:"Source",type:"select",value:l?.source||"Web",
   options:SOURCES.map(s=>({value:s,label:s}))},
  {name:"estimated_value",label:"Estimated value (₹)",type:"number",min:0,step:"any",value:l?.estimated_value??0},
  {name:"probability",label:"Win probability %",type:"number",min:0,max:100,value:l?.probability??10}];
 openModal(l?"Edit enquiry":"Add enquiry",fields,async v=>{
  const e=validate(fields,v);if(e)throw new Error(e);
  const body={title:v.title,customer_id:num(v.customer_id),contact_name:opt(v.contact_name),
    email:opt(v.email),phone:opt(v.phone),source:v.source,
    estimated_value:num(v.estimated_value,0),probability:num(v.probability,10)};
  await api(l?`/api/leads/${l.id}`:"/api/leads",
            {method:l?"PATCH":"POST",body:JSON.stringify(body)});
  setStatus(l?"Enquiry updated.":"Enquiry added.")});
}
async function transitionForm(id){
 let l=cache.leads.find(x=>x.id===id);
 if(!l)l=await getJSON(`/api/leads/${id}`);
 const options=allowedTransitions(l.stage).map(s=>({value:s,label:s}));
 const fields=[
  {name:"to_stage",label:"Target stage",type:"select",required:true,
   options,value:options[0]?.value},
  {name:"lost_reason",label:"Lost reason (required for Lost)",type:"textarea",value:l.lost_reason||""}];
 openModal(`Move enquiry — ${l.title}`,fields,async v=>{
  const e=validate(fields,v);if(e)throw new Error(e);
  if(v.to_stage==="Lost"&&!v.lost_reason.trim())throw new Error("Lost reason is required when moving to Lost.");
  await api(`/api/leads/${id}/transition`,{method:"POST",
    body:JSON.stringify({to_stage:v.to_stage,lost_reason:opt(v.lost_reason)})});
  setStatus(`Enquiry moved to ${v.to_stage}.`)});
}
function followupForm(t=null){
 const due=t?new Date(t.due_at).toISOString().slice(0,16):"";
 const fields=[
  {name:"title",label:"Follow-up",required:true,value:t?.title},
  {name:"lead_id",label:"Enquiry",type:"select",options:leadOptions(),value:t?.lead_id??""},
  {name:"due_at",label:"Due date/time",type:"datetime-local",required:true,value:due},
  {name:"priority",label:"Priority",type:"select",value:t?.priority||"Medium",
   options:["Low","Medium","High","Urgent"].map(s=>({value:s,label:s}))},
  ...(t?[{name:"status",label:"Status",type:"select",value:t.status,
   options:["Pending","Done","Cancelled"].map(s=>({value:s,label:s}))}]:[]),
  {name:"notes",label:"Notes",type:"textarea",value:t?.notes}];
 openModal(t?"Edit follow-up":"Add follow-up",fields,async v=>{
  const e=validate(fields,v);if(e)throw new Error(e);
  const body={title:v.title,lead_id:num(v.lead_id),due_at:new Date(v.due_at).toISOString(),
    priority:v.priority,notes:opt(v.notes),...(t?{status:v.status}:{})};
  await api(t?`/api/follow-ups/${t.id}`:"/api/follow-ups",
            {method:t?"PATCH":"POST",body:JSON.stringify(body)});
  setStatus(t?"Follow-up updated.":"Follow-up added.")});
}
function inventoryForm(item=null){
 const p=item?cache.products.find(x=>x.id===item.product_id):null;
 const fields=[
  ...(item?[]:[{name:"sku",label:"SKU",required:true,placeholder:"MAT-XXX-01"}]),
  {name:"name",label:"Material name",required:true,value:p?.name||item?.product_name},
  {name:"category",label:"Category",value:p?.category},
  {name:"unit",label:"Unit",value:p?.unit||item?.unit,placeholder:"bag / MT / m3 / pallet"},
  {name:"vendor_name",label:"Vendor",value:p?.vendor_name||item?.vendor_name},
  ...(can("prices")||!item?[
    {name:"cost_price",label:"Cost price (₹)",type:"number",min:0,step:"any",value:p?.cost_price??item?.cost_price??0},
    {name:"unit_price",label:"Selling price (₹)",type:"number",min:0,step:"any",value:p?.unit_price??item?.unit_price??0}]
    :[]),
  {name:"warehouse",label:"Branch / site",required:true,value:item?.warehouse||"Thane Site Store"},
  {name:"quantity_on_hand",label:"Quantity on hand",type:"number",min:0,required:true,value:item?.quantity_on_hand??0},
  {name:"quantity_reserved",label:"Quantity reserved",type:"number",min:0,value:item?.quantity_reserved??0},
  {name:"reorder_level",label:"Reorder level",type:"number",min:0,value:item?.reorder_level??10}];
 openModal(item?"Edit inventory item":"Add inventory item",fields,async v=>{
  const e=validate(fields,v);if(e)throw new Error(e);
  if(num(v.quantity_reserved,0)>num(v.quantity_on_hand,0))
    throw new Error("Reserved quantity cannot exceed quantity on hand.");
  if(!item){
    await api("/api/inventory/items",{method:"POST",body:JSON.stringify({
      sku:v.sku,name:v.name,category:opt(v.category),unit:opt(v.unit),
      vendor_name:opt(v.vendor_name),cost_price:num(v.cost_price,0),
      unit_price:num(v.unit_price,0),warehouse:v.warehouse,
      quantity_on_hand:num(v.quantity_on_hand,0),
      quantity_reserved:num(v.quantity_reserved,0),
      reorder_level:num(v.reorder_level,10)})});
    setStatus("Inventory item added.");
  }else{
    const productBody={name:v.name,category:opt(v.category),unit:opt(v.unit),
      vendor_name:opt(v.vendor_name)};
    if(can("prices")){productBody.cost_price=num(v.cost_price,0);
      productBody.unit_price=num(v.unit_price,0)}
    await api(`/api/inventory/products/${item.product_id}`,
              {method:"PATCH",body:JSON.stringify(productBody)});
    await api(`/api/inventory/${item.id}`,{method:"PATCH",body:JSON.stringify({
      warehouse:v.warehouse,quantity_on_hand:num(v.quantity_on_hand,0),
      quantity_reserved:num(v.quantity_reserved,0),
      reorder_level:num(v.reorder_level,10)})});
    setStatus("Inventory item updated.");
  }});
}
function orderForm(o=null){
 const lines=o?.lines?.length?o.lines:[{product_id:cache.products[0]?.id,quantity:1,unit_price:""}];
 const fields=[
  {name:"customer_id",label:"Client",type:"select",required:true,
   options:cache.clients.map(c=>({value:c.id,label:c.name})),value:o?.customer_id??cache.clients[0]?.id},
  {name:"lead_id",label:"Enquiry",type:"select",options:leadOptions(),value:o?.lead_id??""},
  ...(o?[]:[{name:"status",label:"Type",type:"select",value:"Draft",
    options:[{value:"Draft",label:"Quotation (draft)"},
             {value:"Confirmed",label:"Sales order (confirm + reserve stock)"}]}])];
 const locked=o&&o.status!=="Draft";
 const linesHTML=locked
  ?`<p class="hint wide">Lines are stock-locked on a ${esc(o.status)} order — cancel and re-create to change them. Client/enquiry can still be edited.</p>`
  :`<div class="wide"><h3>Material lines</h3><div id="order-lines">${
     lines.map((l,i)=>lineRow(l,i)).join("")}</div>
     <button type="button" id="add-line">+ Add line</button></div>`;
 openModal(o?`Edit ${o.status==="Draft"?"quotation":"order"} ${o.order_number}`
            :"Add quotation / order",fields,async v=>{
  const e=validate(fields,v);if(e)throw new Error(e);
  const body={customer_id:num(v.customer_id),lead_id:num(v.lead_id)};
  if(!locked){
    body.lines=[...document.querySelectorAll(".order-line")].map(row=>({
      product_id:num(row.querySelector("[name=line_product]").value),
      quantity:num(row.querySelector("[name=line_qty]").value),
      unit_price:opt(row.querySelector("[name=line_price]").value)}));
    if(!body.lines.length||body.lines.some(l=>!l.product_id||!(l.quantity>0)))
      throw new Error("Add at least one line with a material and quantity above 0.");
    body.lines.forEach(l=>{if(l.unit_price!==null)l.unit_price=Number(l.unit_price)});
  }
  if(o)await api(`/api/orders/${o.id}`,{method:"PATCH",body:JSON.stringify(body)});
  else await api("/api/orders",{method:"POST",
    body:JSON.stringify({...body,status:v.status})});
  setStatus(o?"Quotation/order updated.":"Quotation/order added.");
 },linesHTML);
 const addBtn=$("add-line");
 if(addBtn)addBtn.onclick=()=>{
   const box=$("order-lines");
   box.insertAdjacentHTML("beforeend",lineRow({product_id:cache.products[0]?.id,quantity:1,unit_price:""},box.children.length));
   bindLineRemove()};
 bindLineRemove();
}
function lineRow(l,i){
 return `<div class="order-line">
  <label>Material <select name="line_product">${cache.products.map(p=>
    `<option value="${p.id}" ${p.id===l.product_id?"selected":""}>${esc(p.name)} (${esc(p.sku)})</option>`).join("")}</select></label>
  <label>Qty <input name="line_qty" type="number" min="1" value="${esc(l.quantity)}" required></label>
  <label>Unit price ₹ (blank = list) <input name="line_price" type="number" min="0" step="any" value="${esc(l.unit_price??"")}"></label>
  <button type="button" class="remove-line" aria-label="Remove line">✕</button></div>`;
}
function bindLineRemove(){document.querySelectorAll(".remove-line").forEach(b=>
  b.onclick=()=>{if(document.querySelectorAll(".order-line").length>1)b.closest(".order-line").remove()})}

const FORMS={client:()=>clientForm(),vendor:()=>vendorForm(),contact:()=>contactForm(),
  lead:()=>leadForm(),followup:()=>followupForm(),inventory:()=>inventoryForm(),
  order:()=>orderForm()};
const EDIT={client:id=>clientForm(cache.clients.find(x=>x.id===id)),
  vendor:id=>vendorForm(cache.vendors.find(x=>x.id===id)),
  contact:id=>contactForm(cache.contacts.find(x=>x.id===id)),
  lead:id=>leadForm(cache.leads.find(x=>x.id===id)),
  followup:id=>followupForm(cache.followups.find(x=>x.id===id)),
  inventory:id=>inventoryForm(cache.inventory.find(x=>x.id===id)),
  order:id=>orderForm(cache.orders.find(x=>x.id===id))};
const DELETE_PATH={client:id=>`/api/customers/${id}`,lead:id=>`/api/leads/${id}`,
  vendor:id=>`/api/vendors/${id}`,contact:id=>`/api/customers/contacts/${id}`,
  followup:id=>`/api/follow-ups/${id}`,inventory:id=>`/api/inventory/${id}`,
  order:id=>`/api/orders/${id}`};
document.addEventListener("click",async ev=>{
 const add=ev.target.closest("[data-add]");if(add){FORMS[add.dataset.add]();return}
 const invoice=ev.target.closest("[data-invoice-client]");
 if(invoice){openInvoice(Number(invoice.dataset.invoiceClient)).catch(e=>alert(e.message));return}
 const emailInvoice=ev.target.closest("[data-invoice-email]");
 if(emailInvoice){try{invoiceHandoff("email")}catch(e){alert(e.message)}return}
 const whatsappInvoice=ev.target.closest("[data-invoice-whatsapp]");
 if(whatsappInvoice){try{invoiceHandoff("whatsapp")}catch(e){alert(e.message)}return}
 const transition=ev.target.closest("[data-transition]");
 if(transition){try{await transitionForm(Number(transition.dataset.transition))}
   catch(e){alert(e.message)}return}
 const edit=ev.target.closest("[data-edit]");
 if(edit){EDIT[edit.dataset.edit](Number(edit.dataset.id));return}
 const del=ev.target.closest("[data-delete]");
 if(del){const kind=del.dataset.delete,id=Number(del.dataset.id);
   if(!confirm(`Delete this ${kind}? This cannot be undone.`))return;
   try{await api(DELETE_PATH[kind](id),{method:"DELETE"});
     setStatus(`${kind} deleted.`);await load()}
   catch(e){alert(e.message)}return}
 const delProduct=ev.target.closest("[data-delete-product]");
 if(delProduct){
   if(!confirm("Delete this material? This cannot be undone."))return;
   try{await api(`/api/inventory/products/${delProduct.dataset.deleteProduct}`,{method:"DELETE"});
     setStatus("Material deleted.");await load()}
   catch(e){alert(e.message)}return}
 const st=ev.target.closest("[data-status]");
 if(st){try{await api(`/api/orders/${st.dataset.id}/status`,
     {method:"PATCH",body:JSON.stringify({status:st.dataset.status})});
     setStatus(`Order ${st.dataset.status}.`);await load()}
   catch(e){alert(e.message)}return}
 const comp=ev.target.closest("[data-complete]");
 if(comp){try{await api(`/api/follow-ups/${comp.dataset.complete}/complete`,{method:"POST"});
     setStatus("Follow-up completed.");await load()}
   catch(e){alert(e.message)}}
});

async function exportCsv(){
 try{
  const r=await fetch("/api/leads/export.csv",{headers:
    session?{Authorization:"Bearer "+session.access_token}:{}})
  if(r.status===401&&session){logout("Session expired — sign in again.");return}
  if(!r.ok)throw new Error("CSV export failed: HTTP "+r.status);
  const blob=await r.blob(),url=URL.createObjectURL(blob),a=document.createElement("a");
  a.href=url;a.download="leads-export.csv";document.body.appendChild(a);a.click();
  a.remove();URL.revokeObjectURL(url);setStatus("CSV export downloaded.")
 }catch(e){alert(e.message)}
}
async function importCsv(file){
 try{
  const text=await file.text();
  const r=await fetch("/api/leads/import",{method:"POST",
    headers:{Authorization:"Bearer "+session.access_token,"Content-Type":"text/csv"},
    body:text});
  if(r.status===401&&session){logout("Session expired — sign in again.");return}
  let data;try{data=await r.json()}catch(e){data=null}
  if(!r.ok)throw new Error(data?.detail||"CSV import failed: HTTP "+r.status);
  setStatus(`CSV imported: ${data.imported} row(s); ${data.errors.length} error(s).`);
  if(data.errors.length)alert(data.errors.join("\n"));
  await load()
 }catch(e){alert(e.message)}
}

/* ---------------- boot ---------------- */
const sel=$("stage");STAGES.forEach(s=>sel.insertAdjacentHTML("beforeend",`<option>${s}</option>`));
const sortSel=$("lead-sort");
sortSel.insertAdjacentHTML("beforeend",
 `<option value="created_at">Newest created</option><option value="estimated_value">Highest value</option><option value="title">Title A–Z</option>`);
let debounce;$("q").addEventListener("input",()=>{clearTimeout(debounce);
 debounce=setTimeout(()=>{page=1;loadLeads().catch(e=>setStatus(e.message))},250)});
$("stage").addEventListener("change",()=>{page=1;loadLeads().catch(e=>setStatus(e.message))});
sortSel.addEventListener("change",()=>{page=1;loadLeads().catch(e=>setStatus(e.message))});
$("prev").onclick=()=>{if(page>1){page--;loadLeads()}};
$("next").onclick=()=>{if(page<pages){page++;loadLeads()}};
$("csv-export").onclick=exportCsv;
$("csv-import-button").onclick=()=>$("csv-import").click();
$("csv-import").onchange=async ev=>{
 const file=ev.target.files?.[0];if(file){await importCsv(file);ev.target.value=""}
};
$("audit-toggle").onclick=async()=>{
 const section=$("audit-section");
 section.hidden=!section.hidden;
 if(!section.hidden){
  try{renderAudit(await getJSON("/api/dashboard/audit-log?limit=50"))}
  catch(e){$("audit-log").innerHTML=`<p class="error">${esc(e.message)}</p>`}
 }
};
try{const saved=JSON.parse(localStorage.getItem("crm-session")||"null");
 if(saved&&saved.access_token){session=saved;showApp()}}catch(e){localStorage.removeItem("crm-session")}
