// Dashboard frontend: calls the FastAPI API; falls back to fictional demo
// data if the API is unreachable (e.g. opening the file directly).
const STAGES=["New","Contacted","Qualified","Proposal","Negotiation","Won","Lost"];
const DEMO={kpis:{total_leads:8,won:1,lost:1,conversion_rate_pct:50,open_pipeline_value:1535000,
  won_value:310000,overdue_follow_ups:2,low_stock_items:1},
 leads:[{title:"POS rollout — 12 stores (fictional)",stage:"Negotiation",estimated_value:450000,probability:85,source:"Referral"},
        {title:"Warehouse tracking pilot (fictional)",stage:"Proposal",estimated_value:280000,probability:65,source:"Web"},
        {title:"Membership CRM migration (fictional)",stage:"New",estimated_value:95000,probability:10,source:"Web"}]};
let page=1;const pageSize=10;
async function getJSON(url){const r=await fetch(url);if(!r.ok)throw new Error(r.status);return r.json()}
const fmt=n=>"₹"+Number(n).toLocaleString("en-IN");
function renderKpis(k){document.getElementById("kpis").innerHTML=
 [["Total leads",k.total_leads],["Conversion",k.conversion_rate_pct+"%"],
  ["Open pipeline",fmt(k.open_pipeline_value)],["Won value",fmt(k.won_value)],
  ["Overdue follow-ups",k.overdue_follow_ups],["Low-stock items",k.low_stock_items]]
 .map(([l,v])=>`<div class="card kpi"><b>${v}</b><span>${l}</span></div>`).join("")}
function renderKanban(leads){document.getElementById("kanban").innerHTML=STAGES.map(s=>
 `<div class="col"><h3>${s}</h3>${leads.filter(l=>l.stage===s)
   .map(l=>`<div class="lead">${l.title}<br>${fmt(l.estimated_value)} · ${l.probability}%</div>`).join("")||"<small>—</small>"}</div>`).join("")}
function renderLeads(items,total){document.getElementById("leads").innerHTML=items.map(l=>
 `<tr><td>${l.title}</td><td><span class="badge">${l.stage}</span></td><td>${fmt(l.estimated_value)}</td><td>${l.probability}%</td><td>${l.source}</td></tr>`).join("");
 document.getElementById("pageinfo").textContent=`Page ${page} · ${total} leads`}
async function loadLeads(){const q=document.getElementById("q").value,st=document.getElementById("stage").value;
 try{const d=await getJSON(`/api/leads?page=${page}&page_size=${pageSize}&q=${encodeURIComponent(q)}${st?"&stage="+st:""}`);
     renderLeads(d.items,d.total);const all=await getJSON("/api/leads?page_size=100");renderKanban(all.items)}
 catch(e){renderLeads(DEMO.leads,DEMO.leads.length);renderKanban(DEMO.leads)}}
async function load(){const sel=document.getElementById("stage");
 STAGES.forEach(s=>sel.insertAdjacentHTML("beforeend",`<option>${s}</option>`));
 try{renderKpis(await getJSON("/api/dashboard/kpis"))}catch(e){renderKpis(DEMO.kpis)}
 await loadLeads();
 try{const f=await getJSON("/api/follow-ups?overdue_only=true");
  document.getElementById("overdue").innerHTML=f.items.map(t=>
   `<p class="overdue">${t.title} — due ${new Date(t.due_at).toLocaleString()} (${t.escalation})</p>`).join("")||"<p class='ok'>None overdue</p>"}
 catch(e){document.getElementById("overdue").textContent="Demo: 2 overdue follow-ups (fictional)"}
 try{const inv=await getJSON("/api/inventory");
  document.getElementById("inventory").innerHTML="<table><tr><th>SKU</th><th>Product</th><th>Available</th><th>Status</th></tr>"+
   inv.items.map(i=>`<tr><td>${i.sku}</td><td>${i.product_name}</td><td>${i.available}</td>
    <td class="${i.is_low_stock?"low":"ok"}">${i.is_low_stock?"Low stock":"In stock"}</td></tr>`).join("")+"</table>"}
 catch(e){document.getElementById("inventory").textContent="Demo inventory unavailable offline"}}
document.getElementById("q").addEventListener("input",()=>{page=1;loadLeads()});
document.getElementById("stage").addEventListener("change",()=>{page=1;loadLeads()});
document.getElementById("prev").onclick=()=>{if(page>1){page--;loadLeads()}};
document.getElementById("next").onclick=()=>{page++;loadLeads()};
load();
