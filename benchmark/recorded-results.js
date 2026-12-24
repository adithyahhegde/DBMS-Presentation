(function(root){
"use strict";
function formatMs(value){return Number(value).toLocaleString("en-IN",{maximumFractionDigits:2})+" ms";}
function renderCatalogue(data,doc){
 const status=doc.getElementById("recorded-status"),body=doc.getElementById("recorded-body"),meta=doc.getElementById("recorded-meta"),memory=doc.getElementById("recorded-memory"),link=doc.getElementById("recorded-run-link");
 if(!data||data.result_type!=="empirical_client_observation_catalogue"||!Array.isArray(data.runs))throw new Error("The recorded-results catalogue has an unsupported format.");
 if(!data.runs.length){status.textContent="No validated runs have been published yet. Complete a controlled benchmark workflow to populate this section.";body.innerHTML='<tr class="empty"><td colspan="4">No recorded benchmark sessions yet.</td></tr>';meta.textContent="NO RECORDED SESSIONS";memory.textContent="Not available";link.hidden=true;return;}
 const run=data.runs[0],summary=run.workload_summary||{},labels={select:"SELECT",join:"JOIN",count:"COUNT",sum:"SUM",insert:"INSERT",update:"UPDATE"};
 const order=["select","join","count","sum","insert","update"];
 const rows=order.map(workload=>({workload,mysql:summary.mysql?.[workload]?.mean_ms,postgresql:summary.postgresql?.[workload]?.mean_ms}));
 if(rows.some(r=>![r.mysql,r.postgresql].every(v=>typeof v==="number"&&Number.isFinite(v)&&v>0)))throw new Error("The latest recorded run is missing valid workload means.");
 body.innerHTML=rows.map(r=>'<tr><td>'+labels[r.workload]+'</td><td class="num">'+formatMs(r.postgresql)+'</td><td class="num">'+formatMs(r.mysql)+'</td><td class="num">'+(r.postgresql<r.mysql?"PostgreSQL":r.mysql<r.postgresql?"MySQL":"Tie")+'</td></tr>').join("");
 meta.textContent="RUN #"+run.workflow_run_number+" · "+Number(run.scale_rows).toLocaleString("en-IN")+" ROWS · "+(data.runs.length)+" RECORDED SESSION(S)";
 status.textContent="Latest validated paired run. Means are within-session averages of three measured repetitions; this is descriptive, not a universal ranking.";
 const pg=run.engines?.postgresql?.batch_memory?.peak_usage_bytes,mysql=run.engines?.mysql?.batch_memory?.peak_usage_bytes;
 memory.textContent=typeof pg==="number"&&typeof mysql==="number"?"PostgreSQL "+(pg/1048576).toFixed(1)+" MiB · MySQL "+(mysql/1048576).toFixed(1)+" MiB":"Not reported";
 memory.title="Peak Docker container memory sampled across each entire engine batch; not per-query memory.";
 link.href=run.run_url;link.hidden=false;
 return run;
}
async function load(url,doc,fetcher){
 const status=doc.getElementById("recorded-status");
 try{const response=await fetcher(url,{cache:"no-store"});if(!response.ok)throw new Error("Catalogue request failed ("+response.status+").");const data=await response.json();return renderCatalogue(data,doc);}
 catch(error){status.textContent="Recorded results could not be loaded: "+(error.message||"network error")+". The original Actions artifacts remain available from the repository.";throw error;}
}
if(typeof module!=="undefined"&&module.exports)module.exports={renderCatalogue,load};
if(typeof document!=="undefined"){const node=document.getElementById("recorded-results");if(node){const url=node.dataset.catalogue||"data/recorded-results.json";load(url,document,window.fetch.bind(window)).catch(()=>{});}}
})(typeof window!=="undefined"?window:globalThis);
