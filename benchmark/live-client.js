(function(root){
"use strict";
const WORKLOADS={select:["select"],join:["join"],aggregate:["count","sum"],insert:["insert"],update:["update"]};
const IDS={"PostgreSQL":"postgresql","MySQL":"mysql"};
function buildRequest(c){
 const engines=(c.engines||[]).map(x=>IDS[x]||x).filter(x=>x==="postgresql"||x==="mysql");
 if(engines.length!==2||new Set(engines).size!==2)throw new Error("Live runs require PostgreSQL and MySQL.");
 if(![1000000,3000000,5000000].includes(Number(c.scale_rows)))throw new Error("Choose 1M, 3M or 5M rows.");
 const operation=c.operation==="write"?c.write_operation:c.operation;
 if(!WORKLOADS[operation])throw new Error("Unsupported workload category or write operation.");
 return {mode:"live",engines,scale_rows:Number(c.scale_rows),workloads:WORKLOADS[operation],repetitions:3,write_rows:10000};
}
const COMPARISON_CV_LIMIT_PCT=10;
function sampleStats(values){
 const sorted=[...values].sort((a,b)=>a-b),mean=values.reduce((a,b)=>a+b,0)/values.length;
 const median=sorted.length%2?sorted[(sorted.length-1)/2]:(sorted[sorted.length/2-1]+sorted[sorted.length/2])/2;
 const sample_stdev_ms=sorted.length>1?Math.sqrt(sorted.reduce((sum,value)=>sum+(value-mean)**2,0)/(sorted.length-1)):null;
 return {mean_ms:mean,median_ms:median,sample_stdev_ms,cv_pct:sample_stdev_ms===null?null:sample_stdev_ms/mean*100};
}
function aggregateMeasurements(items){
 const m=new Map();
 for(const x of items||[]){const n=Number(x.duration_ms);if(x.status!=="completed"||!Number.isFinite(n)||n<=0)continue;const k=x.workload+"|"+x.engine;if(!m.has(k))m.set(k,{workload:x.workload,engine:x.engine,values:[]});m.get(k).values.push(n);}
 const rows=[...m.values()].map(x=>({...sampleStats(x.values),workload:x.workload,engine:x.engine,repetitions:x.values.length,rank:null,relative_to_fastest:null,comparison_status:"Withheld: incomplete engine pair"}));
 for(const w of new Set(rows.map(x=>x.workload))){
  const group=rows.filter(x=>x.workload===w);
  let status="Comparable";
  if(group.length!==2)status="Withheld: incomplete engine pair";
  else if(group.some(x=>x.repetitions!==3))status="Withheld: three repetitions required";
  else if(group.some(x=>x.cv_pct===null||x.cv_pct>COMPARISON_CV_LIMIT_PCT))status="Withheld: CV > 10%";
  if(status!=="Comparable"){group.forEach(x=>{x.comparison_status=status;});continue;}
  group.sort((x,y)=>x.mean_ms-y.mean_ms).forEach((x,i)=>{x.rank=i+1;x.relative_to_fastest=x.mean_ms/group[0].mean_ms;x.comparison_status=status;});
 }
 return rows.sort((x,y)=>x.workload.localeCompare(y.workload)||(x.rank??99)-(y.rank??99));
}
function csvForResults(result){
 const rows=result.measurements||[];if(!rows.length)throw new Error("No raw measurements to export.");
 const cols=[...new Set(["result_type","job_id",...Object.keys(rows[0])])],q=v=>'"'+String(v??"").replaceAll('"','""')+'"';
 return [cols.join(","),...rows.map(r=>cols.map(c=>q(c==="result_type"?(r.result_type||result.result_type):c==="job_id"?(r.job_id||result.job_id):r[c])).join(","))].join("\r\n");
}
if(typeof module!=="undefined"&&module.exports)module.exports={buildRequest,aggregateMeasurements,csvForResults,sampleStats,COMPARISON_CV_LIMIT_PCT};
if(typeof document==="undefined")return;
let resultCache=null;
const $=id=>document.getElementById(id);
function fail(message){
 $("run-meta").textContent="LIVE RUN FAILED";$("result-title").textContent="No live result";$("result-subtitle").textContent=message;
 $("chart").className="chart-empty";$("chart").textContent="No measured chart is available.";
 $("result-body").innerHTML='<tr class="empty"><td colspan="5">No live measurements were returned.</td></tr>';
 $("table-caption").textContent="LIVE RUN FAILED";$("insight-label").textContent="Live benchmark unavailable";$("insight-text").textContent=message;$("export-csv").hidden=true;resultCache=null;
}
function render(result,op,scale){
 const rows=aggregateMeasurements(result.measurements);if(!rows.length)throw new Error("The API returned no valid completed measurement rows.");
 const names={select:"SELECT",join:"JOIN",count:"COUNT",sum:"SUM",insert:"INSERT",update:"UPDATE"};
 $("result-title").textContent=(op==="aggregate"?"COUNT / SUM":names[WORKLOADS[op][0]])+" · "+(scale/1000000)+"M rows";
 $("result-subtitle").textContent="Client-observed timings. Comparisons require three repetitions per engine and within-run sample CV at or below 10%; otherwise the mean is shown without a winner.";
 $("run-meta").textContent=result.status==="partial"?"LIVE RUN PARTIAL · REVIEW ENGINE ERROR":"LIVE RUN COMPLETE · EMPIRICAL CLIENT OBSERVATIONS";
 const chosen=op==="aggregate"?rows:rows.filter(x=>x.workload===WORKLOADS[op][0]),best=chosen.find(x=>x.rank===1)||chosen[0],comparable=!!best&&best.rank===1;
 $("metric-fastest").textContent=op==="aggregate"?"See operation rows":(comparable?best.engine:"Comparison withheld");
 $("metric-fastest-sub").textContent=op==="aggregate"?"COUNT and SUM assessed separately":(best?best.comparison_status:"No valid observations");
 $("metric-time").textContent=op==="aggregate"||!comparable?"—":best.mean_ms.toFixed(2)+" ms";$("metric-count").textContent=String(new Set(rows.map(x=>x.engine)).size);
 $("table-caption").textContent=scale.toLocaleString("en-IN")+" ROWS · THREE REPETITIONS REQUESTED";
 const palette={postgresql:"#285c48",mysql:"#b75b37"},max=Math.max(...rows.map(x=>x.mean_ms),1)*1.18,left=160,plot=475,row=38,top=12,w=700,h=top+rows.length*row+20;
 let svg='<svg class="chart" viewBox="0 0 '+w+' '+h+'" role="img" aria-label="Mean client-observed duration by workload and engine">';
 rows.forEach((x,i)=>{const y=top+i*row+4,b=plot*x.mean_ms/max;svg+='<text x="'+(left-9)+'" y="'+(y+13)+'" text-anchor="end" font-size="11" fill="#343d34">'+x.workload.toUpperCase()+" · "+x.engine+'</text><rect x="'+left+'" y="'+y+'" width="'+b+'" height="18" fill="'+palette[x.engine]+'"/><text x="'+(left+b+7)+'" y="'+(y+13)+'" font-size="10" fill="#343d34">'+x.mean_ms.toFixed(2)+'</text>';});
 $("chart").className="";$("chart").innerHTML=svg+"</svg>";
 $("result-body").innerHTML=rows.map(x=>'<tr><td>'+x.engine+" · "+names[x.workload]+'</td><td class="num">'+x.mean_ms.toFixed(3)+' ms<br><small>Median '+x.median_ms.toFixed(3)+' ms · CV '+(x.cv_pct===null?"n/a":x.cv_pct.toFixed(2)+"%")+'</small></td><td class="num">'+(x.relative_to_fastest===null?'—':x.relative_to_fastest.toFixed(2)+'×')+'</td><td class="num">Not measured</td><td>'+(x.rank===null?x.comparison_status:x.rank===1?'<span class="best">1st · fastest</span>':x.rank+" of 2")+'<br><small>'+x.repetitions+' repetition(s)</small></td></tr>').join("");
 $("insight-label").textContent="Measured comparison";$("insight-text").textContent="SELECT/JOIN include full fetch; COUNT/SUM include scalar fetch; INSERT/UPDATE include commit. Memory is not measured. Schema, engine count and VM controls differ from the paper; this is not a full replication.";
 if(result.status==="partial"||result.status==="failed")$("insight-label").textContent="Partial live observations";
 resultCache=result;$("export-csv").hidden=false;
}
async function api(url,opts){const r=await fetch(url,opts);let d={};try{d=await r.json();}catch(e){}if(!r.ok){const x=d.detail;throw new Error(typeof x==="string"?x:x?.message||"API request failed ("+r.status+").");}return d;}
async function runLiveBenchmark(c){
 const b=c.button;b.disabled=true;$("export-csv").hidden=true;resultCache=null;
 const locked=[$("execution-mode"),$("dataset"),$("operation"),$("write-operation"),$("reset"),...document.querySelectorAll(".engine input")];
 const previousDisabled=locked.map(x=>x.disabled);locked.forEach(x=>x.disabled=true);
 try{
  const base=$("api-url").value.trim().replace(/\/+$/,""),token=$("api-token").value.trim();if(!base||!token)throw new Error("Enter the benchmark API URL and bearer token.");
  const u=new URL(base);if(u.protocol!=="https:"&&u.hostname!=="localhost"&&u.hostname!=="127.0.0.1")throw new Error("Use HTTPS for a remote API.");
  const req=buildRequest(c),headers={"Authorization":"Bearer "+token,"Content-Type":"application/json"};
  b.firstElementChild.textContent="Checking API…";$("run-meta").textContent="LIVE · CHECKING SERVICE AND ENGINE CONFIGURATION";
  const h=await api(base+"/api/v1/health");if(h.status!=="ok")throw new Error("API health check failed.");
  const maximum=Number(h.max_scale_rows);
  if(![1000000,3000000,5000000].includes(maximum))throw new Error("API did not advertise a valid configured dataset ceiling.");
  [...$("dataset").options].forEach(option=>{option.disabled=Number(option.value)>maximum;});
  $("scale-cap-note").textContent="Connected API ceiling: "+(maximum/1000000)+"M rows. Larger scales are disabled until the operator explicitly raises the server limit after a capacity review.";
  if(req.scale_rows>maximum)throw new Error("This API is configured for a maximum of "+(maximum/1000000)+"M rows. The selected scale was not submitted.");
  const states=(await api(base+"/api/v1/engines")).engines||[],missing=req.engines.filter(id=>!states.some(x=>x.engine===id&&x.available_for_submission));
  if(missing.length)throw new Error("Missing driver or credentials for: "+missing.join(", ")+".");
  b.firstElementChild.textContent="Submitting…";const job=await api(base+"/api/v1/benchmark-jobs",{method:"POST",headers,body:JSON.stringify(req)});
  if(!job.job_id)throw new Error("API did not return a job ID.");
  const start=Date.now();let state;
  while(Date.now()-start<7200000){
   await new Promise(resolve=>setTimeout(resolve,1500));state=await api(base+"/api/v1/benchmark-jobs/"+encodeURIComponent(job.job_id),{headers});
   const p=state.progress||{};
   const operation=p.workload?String(p.workload).toUpperCase():"database setup";
   const phase=p.phase==="warmup"?"warm-up "+(p.repetition||"") : p.phase==="measurement"?"measured run "+(p.repetition||"") : p.phase==="complete"?"workload complete":"preparing";
   const detail=p.workload?" · "+operation+" · "+phase:"";
   b.firstElementChild.textContent=state.status==="queued"?"Queued…":state.status==="running"?"Running "+(p.engine||"database")+detail+"…":"Retrieving results…";
   const percent=Number.isFinite(Number(p.percent))?" · "+Number(p.percent)+"%":"";
   $("run-meta").textContent="LIVE · "+String(state.status).toUpperCase()+" · "+(p.completed_engines||0)+"/"+(p.engine_count||2)+" ENGINES COMPLETE"+(p.workload?" · "+operation+" "+(p.workload_index||1)+"/"+(p.workload_count||1):"")+percent;
   if(["completed","partial","failed"].includes(state.status))break;
  }
  if(!state||!["completed","partial","failed"].includes(state.status))throw new Error("Client wait limit reached. Check the API job status before submitting again.");
  const data=await api(base+"/api/v1/benchmark-jobs/"+encodeURIComponent(job.job_id)+"/results",{headers});data.status=state.status;render(data,c.operation==="write"?c.write_operation:c.operation,c.scale_rows);
  if(state.error)$("insight-text").textContent+=" Worker details: "+state.error;
 }catch(e){fail(e instanceof Error?e.message:"Unexpected live benchmark error.");}
 finally{locked.forEach((x,i)=>x.disabled=previousDisabled[i]);b.disabled=false;b.firstElementChild.textContent=$("execution-mode").value==="live"?"Run live benchmark":"Run simulation";}
}
function clearDisplayedResults(live){
 resultCache=null;$("export-csv").hidden=true;
 $("result-title").textContent="A benchmark waiting to run";
 $("result-subtitle").textContent=live?"Configure the API and run a live database comparison.":"Choose a workload and run the simulation to see a comparison.";
 $("run-meta").textContent=live?"NO LIVE RUN YET · API NOT CONTACTED":"NO RUN YET · MODEL STATUS: READY";
 $("metric-fastest").textContent="—";$("metric-fastest-sub").textContent=live?"Awaiting database measurements":"Awaiting simulation";
 $("metric-time").textContent="—";$("metric-count").textContent=String(document.querySelectorAll(".engine input:checked").length);
 $("chart").className="chart-empty";$("chart").innerHTML="<div><strong>No results yet</strong>Run a comparison to populate this view.</div>";
 $("table-caption").textContent="NO DATA GENERATED";
 $("result-body").innerHTML='<tr class="empty"><td colspan="5">No results yet. Configure a run to populate this table.</td></tr>';
 $("insight-label").textContent="Waiting for results";
 $("insight-text").textContent=live?"Only completed observations returned by the configured API will appear here.":"The illustrative model is deterministic and is not a database measurement.";
}
function updateMode(){
 const live=$("execution-mode").value==="live";$("live-config").hidden=!live;
 [...$("dataset").options].forEach(option=>{option.disabled=false;});
 $("scale-cap-note").textContent=live?"The API must advertise its maximum permitted scale before a job is submitted. Higher scales are not assumed to be available.":"Illustrative dataset sizes are teaching scenarios, not capacity claims.";
 document.querySelectorAll(".engine input").forEach(x=>{if(live&&x.value!=="PostgreSQL"&&x.value!=="MySQL"){x.checked=false;x.disabled=true;}else if(!live)x.disabled=false;});
 $("run").firstElementChild.textContent=live?"Run live benchmark":"Run simulation";
 const metricLabels=document.querySelectorAll(".metrics .metric-label");
 if(metricLabels[0])metricLabels[0].textContent=live?"Fastest observed system":"Lowest modelled time";
 if(metricLabels[1])metricLabels[1].textContent=live?"Mean observed time":"Fastest modelled time";
 $("chart-title").textContent=live?"Measured client-observed time":"Modelled execution time";
 const memoryHeading=document.querySelector(".tablewrap thead th:nth-child(4)");
 if(memoryHeading)memoryHeading.textContent=live?"Memory (not measured)":"Illustrative memory estimate";
 $("export-csv").textContent=live?"Export raw measurements · CSV":"Export this simulation · CSV";
 document.querySelectorAll(".legend-item").forEach(item=>{item.hidden=live&&(item.textContent.includes("SQL Server")||item.textContent.includes("Oracle"));});
 clearDisplayedResults(live);
}
$("execution-mode").addEventListener("change",updateMode);$("reset").addEventListener("click",()=>{resultCache=null;setTimeout(updateMode,0);});
$("run").addEventListener("click",()=>{if($("execution-mode").value!=="live")resultCache=null;},true);
root.runLiveBenchmark=runLiveBenchmark;
root.exportLiveBenchmark=function(){if(!resultCache)return;const blob=new Blob(["\uFEFF"+csvForResults(resultCache)],{type:"text/csv;charset=utf-8"}),url=URL.createObjectURL(blob),a=document.createElement("a");a.href=url;a.download="db-performance-lab-raw-measurements.csv";document.body.append(a);a.click();a.remove();URL.revokeObjectURL(url);};
updateMode();
})(typeof window!=="undefined"?window:globalThis);
