// Dashboard frontend: calls the FastAPI API; falls back to clearly-labelled
// fictional demo data if the API is unreachable (e.g. file opened directly).
// All API text is escaped before insertion — lead titles are user input.
const STAGES=["New","Contacted","Qualified","Proposal","Negotiation","Won","Lost"];
const DEMO={kpis:{total_leads:8,won:1,lost:1,conversion_rate_pct:50,open_pipeline_value:1535000,
  won_value:310000,overdue_follow_ups:2,low_stock_items:1},
 leads:[{title:"POS rollout — 12 stores (fictional)",stage:"Negotiation",estimated_value:450000,probability:85,source:"Referral"},
        {title:"Warehouse tracking pilot (fictional)",stage:"Proposal",estimated_value:280000,probability:65,source:"Web"},
        {title:"Membership CRM migration (fictional)",stage:"New",estimated_value:95000,probability:10,source:"Web"}]};
let page=1,pages=1;const pageSize=10;
const $=id=>document.getElementById(id);
const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
async function getJSON(url){const r=await fetch(url);if(!r.ok)throw new Error("HTTP "+r.status);return r.json()}
const fmt=n=>"₹"+Number(n||0).toLocaleString("en-IN",{maximumFractionDigits:0});
const setStatus=t=>{$("status").textContent=t};
function errorBox(el,msg,retry){el.innerHTML=`<p class="error" role="alert">${esc(msg)}
  <button type="button" class="retry">Retry</button></p>`;
  el.querySelector(".retry").onclick=retry}

function renderKpis(k){$("kpis").innerHTML=
 [["Total leads",k.total_leads],["Conversion",k.conversion_rate_pct+"%"],
  ["Open pipeline",fmt(k.open_pipeline_value)],["Won value",fmt(k.won_value)],
  ["Overdue follow-ups",k.overdue_follow_ups],["Low-stock items",k.low_stock_items]]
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
     <span class="score grade-${esc(r.grade)}" aria-label="Score ${r.score} of 100, ${esc(r.grade)}">${r.score}<small>${esc(r.grade)}</small></span>
     <div><strong>${esc(r.title)}</strong>
       <span class="muted">${esc(r.stage)} · ${fmt(r.estimated_value)} · ${r.probability}%</span>
       <p class="action">Next: ${esc(r.next_best_action.action)}
         <span class="badge prio-${esc(r.next_best_action.priority)}">${esc(r.next_best_action.priority)}</span><br>
         <small class="muted">${esc(r.next_best_action.reason)}</small></p></div>
   </article>`).join("")
  :`<p class="empty">No open leads to prioritise — add a lead to get started.</p>`;
 const rem=d.reminders;
 const bucket=(title,rows,cls)=>`<div class="bucket"><h4>${title} <span class="badge">${rows.length}</span></h4>${
   rows.length?rows.map(t=>`<p class="${cls}">${esc(t.title)}<br><small>due ${esc(new Date(t.due_at).toLocaleString())} · ${esc(t.priority)}${t.days_overdue?` · ${t.days_overdue}d overdue`:""}</small></p>`).join("")
   :`<p class="empty">Nothing here.</p>`}</div>`;
 $("reminder-buckets").innerHTML=`<div class="buckets">
   ${bucket("Overdue",rem.overdue,"overdue")}${bucket("Due today",rem.due_today,"due")}
   ${bucket("Due soon (7d)",rem.due_soon,"")}${bucket("Later",rem.upcoming,"muted")}</div>`;
}

function renderKanban(leads){$("kanban").innerHTML=STAGES.map(s=>{
 const rows=leads.filter(l=>l.stage===s);
 return `<div class="col"><h3>${s} <span class="badge">${rows.length}</span></h3>${
  rows.map(l=>`<div class="lead">${esc(l.title)}<br><span class="muted">${fmt(l.estimated_value)} · ${l.probability}%</span></div>`).join("")
  ||`<p class="empty">No leads</p>`}</div>`}).join("")}

function renderLeads(items,total){pages=Math.max(1,Math.ceil(total/pageSize));
 $("leads").innerHTML=items.length?items.map(l=>
  `<tr><td>${esc(l.title)}</td><td><span class="badge">${esc(l.stage)}</span></td>
   <td>${fmt(l.estimated_value)}</td><td>${l.probability}%</td><td>${esc(l.source)}</td></tr>`).join("")
  :`<tr><td colspan="5" class="empty">No leads match — try clearing the search or stage filter.</td></tr>`;
 $("pageinfo").textContent=`Page ${page} of ${pages} · ${total} leads`;
 $("prev").disabled=page<=1;$("next").disabled=page>=pages}

async function loadLeads(){const q=$("q").value,st=$("stage").value;
 try{const d=await getJSON(`/api/leads?page=${page}&page_size=${pageSize}&q=${encodeURIComponent(q)}${st?"&stage="+encodeURIComponent(st):""}`);
     renderLeads(d.items,d.total);
     const all=await getJSON("/api/leads?page_size=100");renderKanban(all.items)}
 catch(e){renderLeads(DEMO.leads,DEMO.leads.length);renderKanban(DEMO.leads);
     setStatus("API unreachable — showing fictional demo data. Start the server for live data.")}}

async function load(){
 const sel=$("stage");STAGES.forEach(s=>sel.insertAdjacentHTML("beforeend",`<option>${s}</option>`));
 let live=true;
 try{renderKpis(await getJSON("/api/dashboard/kpis"))}
 catch(e){live=false;renderKpis(DEMO.kpis)}
 try{renderIntelligence(await getJSON("/api/dashboard/intelligence"))}
 catch(e){errorBox($("priority"),"Could not load pipeline intelligence.",load);
          $("forecast").innerHTML="";$("reminder-buckets").innerHTML=""}
 await loadLeads();
 try{const inv=await getJSON("/api/inventory");
  $("inventory").innerHTML=inv.items.length?
   `<div class="table-wrap"><table><thead><tr><th scope="col">SKU</th><th scope="col">Product</th>
    <th scope="col">Available</th><th scope="col">Status</th></tr></thead><tbody>${
    inv.items.map(i=>`<tr><td>${esc(i.sku)}</td><td>${esc(i.product_name)}</td><td>${i.available}</td>
     <td class="${i.is_low_stock?"low":"ok"}">${i.is_low_stock?"⚠ Low stock":"✓ In stock"}</td></tr>`).join("")}
    </tbody></table></div>`
   :`<p class="empty">No inventory items yet.</p>`}
 catch(e){errorBox($("inventory"),"Could not load inventory.",load)}
 if(live)setStatus("Live data loaded (fictional seed). Scores and reminders update from the API.");
}
let debounce;$("q").addEventListener("input",()=>{clearTimeout(debounce);
 debounce=setTimeout(()=>{page=1;loadLeads()},250)});
$("stage").addEventListener("change",()=>{page=1;loadLeads()});
$("prev").onclick=()=>{if(page>1){page--;loadLeads()}};
$("next").onclick=()=>{if(page<pages){page++;loadLeads()}};
load();
