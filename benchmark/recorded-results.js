(function(root){
"use strict";
function formatMs(value){return Number(value).toLocaleString("en-IN",{maximumFractionDigits:2})+" ms";}
const WITHIN_RUN_CV_LIMIT_PCT=10;
function withinRunCv(run,engine,workload){const values=run?.workload_summary?.[engine]?.[workload]?.repetitions_ms;if(!Array.isArray(values)||values.length<2)return null;const mean=values.reduce((sum,value)=>sum+value,0)/values.length;if(!(mean>0))return null;const variance=values.reduce((sum,value)=>sum+(value-mean)**2,0)/(values.length-1);return Math.sqrt(variance)/mean*100;}
function comparisonQuality(run,workload){const cvs=ENGINES.map(engine=>withinRunCv(run,engine,workload));if(run?.method?.repetitions!==3||cvs.some(value=>value===null))return {eligible:false,cvs,label:"Withheld · three repetitions required"};if(cvs.some(value=>value>WITHIN_RUN_CV_LIMIT_PCT))return {eligible:false,cvs,label:"Withheld · CV > 10%"};return {eligible:true,cvs,label:"Comparable"};}
function validResultEvidence(check,workload,scale,writeRows,repetition,method){
 if(!check||typeof check!=="object"||check.passed!==true||check.repetition!==repetition)return false;
 if(workload==="select"||workload==="join")return Number.isSafeInteger(check.rows_fetched)&&check.rows_fetched===scale&&check.expected_rows_match===true;
 if(workload==="count")return Number.isSafeInteger(check.count_result)&&check.count_result===scale&&check.expected_rows_match===true;
 if(workload==="sum"){
  if(check.sum_non_null!==true)return false;
  if(method.sum_validation_mode==="prepared_dataset_oracle")
   return Number.isSafeInteger(method.expected_sum_cents)&&method.expected_sum_cents>=0&&Number.isSafeInteger(check.sum_cents)&&check.sum_cents===method.expected_sum_cents&&check.expected_sum_match===true;
  if(method.sum_validation_mode==="external_dataset_non_null_only")
   return !Object.hasOwn(check,"sum_cents")&&!Object.hasOwn(check,"expected_sum_match");
  return false;
 }
 if(workload==="insert"||workload==="update")return Number.isSafeInteger(writeRows)&&writeRows>0&&Number.isSafeInteger(check.verified_write_rows)&&check.verified_write_rows===writeRows;
 return false;
}
const ENGINES=["mysql","postgresql"],WORKLOADS=["select","join","count","sum","insert","update"];
function validSession(run){
 if(!run||typeof run!=="object"||typeof run.workflow_run_id!=="string"||!run.workflow_run_id.trim()||
    typeof run.source_revision!=="string"||!run.source_revision.trim()||
    !Number.isSafeInteger(run.scale_rows)||run.scale_rows<=0)return false;
 const method=run.method;
 if(!method||typeof method.schema!=="string"||!method.schema.trim()||
    typeof method.timing_boundary!=="string"||!method.timing_boundary.trim()||
    !Number.isInteger(method.repetitions)||method.repetitions<1||
    !Number.isInteger(method.warmups)||method.warmups<0)return false;
 if(!run.engines||!run.workload_summary||
    !ENGINES.every(engine=>typeof run.engines[engine]?.version==="string"&&run.engines[engine].version.trim()))return false;
 for(const engine of ENGINES){
  const memory=run.engines[engine].batch_memory;
  if(!memory||memory.engine!==engine||memory.scale_rows!==run.scale_rows||
     memory.metric!=="peak_database_container_memory_bytes"||
     !Number.isFinite(memory.peak_usage_bytes)||memory.peak_usage_bytes<=0||
     !Number.isFinite(memory.container_memory_limit_bytes)||memory.container_memory_limit_bytes<=0||
     memory.peak_usage_bytes>memory.container_memory_limit_bytes||
     !Number.isInteger(memory.sample_count)||memory.sample_count<2||
     !Number.isFinite(memory.sample_interval_seconds)||memory.sample_interval_seconds<=0||
     typeof memory.source!=="string"||!memory.source.trim()||
     !String(memory.scope||"").includes("entire engine benchmark batch"))return false;
  const disk=run.engines[engine].host_disk_observation;
  if(disk!==undefined&&(!disk||disk.metric!=="host_root_filesystem_free_bytes"||
     !String(disk.scope||"").includes("runner root filesystem")||
     !Number.isSafeInteger(disk.total_bytes_at_start)||disk.total_bytes_at_start<=0||
     !Number.isSafeInteger(disk.free_bytes_at_start)||disk.free_bytes_at_start<0||disk.free_bytes_at_start>disk.total_bytes_at_start||
     !Number.isSafeInteger(disk.minimum_free_bytes_observed)||disk.minimum_free_bytes_observed<0||
     disk.minimum_free_bytes_observed>Math.min(disk.free_bytes_at_start,disk.free_bytes_at_end)||
     !Number.isSafeInteger(disk.free_bytes_at_end)||disk.free_bytes_at_end<0||disk.free_bytes_at_end>disk.total_bytes_at_start||
     !Number.isInteger(disk.sample_count)||disk.sample_count<2||
     !Number.isFinite(disk.sample_interval_seconds)||disk.sample_interval_seconds<0.5))return false;
  const storage=run.engines[engine].database_storage_observation;
  if(storage!==undefined&&(!storage||storage.engine!==engine||
     storage.metric!=="database_data_volume_bytes"||
     typeof storage.data_directory!=="string"||!storage.data_directory.startsWith("/")||
     typeof storage.mount_type!=="string"||!storage.mount_type.trim()||
     typeof storage.source!=="string"||!storage.source.trim()||
     typeof storage.measurement_boundary!=="string"||!storage.measurement_boundary.trim()||
     typeof storage.sampling_method!=="string"||!storage.sampling_method.trim()||
     !String(storage.scope||"").includes("database data mount")||
     !Number.isSafeInteger(storage.volume_bytes_at_start)||storage.volume_bytes_at_start<0||
     !Number.isSafeInteger(storage.volume_bytes_at_end)||storage.volume_bytes_at_end<0||
     !Number.isSafeInteger(storage.volume_growth_bytes)||
     storage.volume_growth_bytes!==storage.volume_bytes_at_end-storage.volume_bytes_at_start||
     !Number.isSafeInteger(storage.container_writable_layer_bytes_at_start)||storage.container_writable_layer_bytes_at_start<0||
     !Number.isSafeInteger(storage.container_writable_layer_bytes_at_end)||storage.container_writable_layer_bytes_at_end<0||
     !Number.isSafeInteger(storage.container_writable_layer_growth_bytes)||
     storage.container_writable_layer_growth_bytes!==storage.container_writable_layer_bytes_at_end-storage.container_writable_layer_bytes_at_start))return false;
  const nestedStorage=memory.database_storage_observation;
  if((storage===undefined)!==(nestedStorage===undefined))return false;
  if(storage&&nestedStorage){
   const storageKeys=Object.keys(storage).sort(),nestedKeys=Object.keys(nestedStorage).sort();
   if(storageKeys.length!==nestedKeys.length||storageKeys.some((key,index)=>key!==nestedKeys[index]||storage[key]!==nestedStorage[key]))return false;
  }
  const summary=run.workload_summary[engine];
  if(!summary||Object.keys(summary).length!==WORKLOADS.length||!WORKLOADS.every(workload=>Object.hasOwn(summary,workload)))return false;
  for(const workload of WORKLOADS){
   const item=summary[workload],values=item?.repetitions_ms,mean=item?.mean_ms;
   if(item?.result_validation!==undefined&&(!Array.isArray(item.result_validation)||item.result_validation.length!==method.repetitions||!Number.isSafeInteger(method.write_rows)||method.write_rows<=0||item.result_validation.some((check,index)=>!validResultEvidence(check,workload,run.scale_rows,method.write_rows,index+1,method))))return false;
   if(!Array.isArray(values)||values.length!==method.repetitions||
      !values.every(value=>typeof value==="number"&&Number.isFinite(value)&&value>0)||
      typeof mean!=="number"||!Number.isFinite(mean)||mean<=0)return false;
   const round=(value,places)=>Math.round(value*Math.pow(10,places))/Math.pow(10,places);
   const rawMean=values.reduce((sum,value)=>sum+value,0)/values.length;
   const calculated=round(rawMean,3);
   if(Math.abs(calculated-mean)>0.0005)return false;
   const sorted=[...values].sort((a,b)=>a-b);
   const median=round(sorted.length%2?sorted[(sorted.length-1)/2]:(sorted[sorted.length/2-1]+sorted[sorted.length/2])/2,3);
   const variance=values.reduce((sum,value)=>sum+(value-rawMean)**2,0)/(values.length-1);
   const stdev=round(Math.sqrt(variance),3);
   const cv=round(Math.sqrt(variance)/rawMean*100,2);
   if(item.median_ms!==median||item.sample_stdev_ms!==stdev||
      item.min_ms!==Math.min(...values)||item.max_ms!==Math.max(...values)||
      item.coefficient_of_variation_pct!==cv)return false;
  }
 }
 return true;
}
function compatibleSessionCohort(runs){
 if(!Array.isArray(runs)||!runs.length||!validSession(runs[0]))return [];
 const latest=runs[0],scale=latest.scale_rows,schema=latest.method.schema,boundary=latest.method.timing_boundary;
 const repetitions=latest.method.repetitions,warmups=latest.method.warmups;
 const versions={mysql:latest.engines.mysql.version,postgresql:latest.engines.postgresql.version};
 const valid=runs.filter(validSession);
 if(new Set(valid.map(run=>run.workflow_run_id)).size!==valid.length)return [];
 return valid.filter(run=>run.scale_rows===scale&&run.method.schema===schema&&run.method.timing_boundary===boundary&&
   run.method.repetitions===repetitions&&run.method.warmups===warmups&&
   ENGINES.every(engine=>run.engines[engine].version===versions[engine]));
}
function csvCell(value){
 const raw=String(value??"");
 // CSV quoting alone does not stop spreadsheet applications evaluating formula cells.
 // Prefix untrusted text cells with an apostrophe; leave numeric measurements numeric.
 const safe=typeof value==="string"&&/^(?:[\t\r\n]|[ \u00a0]*[=+\-@])/.test(raw)?"'"+raw:raw;
 return /[",\r\n]/.test(safe)?'"'+safe.replace(/"/g,'""')+'"':safe;
}
function buildSessionCsv(runs){
 const cohort=compatibleSessionCohort(runs);
 if(cohort.length<2)throw new Error("At least two compatible sessions are required for export.");
 const lines=[["record_type","scale_rows","engine","workload","independent_sessions","mean_of_session_means_ms","median_session_mean_ms","between_session_sample_sd_ms","min_session_mean_ms","max_session_mean_ms","sessions_lower_mean","within_run_cv_limit_pct","sessions_within_run_cv_pass","sessions_within_run_cv_fail","session_workflow_run_ids","session_mean_ms_values","workflow_run_id","workflow_run_number","peak_batch_memory_bytes","peak_batch_memory_mib","memory_sample_count","memory_scope","host_disk_metric","host_disk_minimum_free_bytes","host_disk_minimum_free_gib","host_disk_sample_count","host_disk_scope"].map(csvCell).join(",")];
 const order=["select","join","count","sum","insert","update"];
 for(const workload of order){
  const mysql=cohort.map(run=>run.workload_summary.mysql[workload].mean_ms);
  const pg=cohort.map(run=>run.workload_summary.postgresql[workload].mean_ms);
  const pgWins=pg.filter((value,index)=>value<mysql[index]).length;
  const myWins=mysql.filter((value,index)=>value<pg[index]).length;
  const quality=cohort.map(run=>comparisonQuality(run,workload));
  const cvPass=quality.filter(item=>item.eligible).length,cvFail=quality.length-cvPass;
  for(const [engine,values,rawLower] of [["postgresql",pg,pgWins],["mysql",mysql,myWins]]){
   const lower=cvFail===0?rawLower:"";
   const avg=values.reduce((sum,value)=>sum+value,0)/values.length;
   const sorted=[...values].sort((a,b)=>a-b);
   const variance=values.reduce((sum,value)=>sum+(value-avg)**2,0)/(values.length-1);
   lines.push(["workload_summary",cohort[0].scale_rows,engine,workload,values.length,avg,sorted.length%2?sorted[(sorted.length-1)/2]:(sorted[sorted.length/2-1]+sorted[sorted.length/2])/2,Math.sqrt(variance),Math.min(...values),Math.max(...values),lower,WITHIN_RUN_CV_LIMIT_PCT,cvPass,cvFail,cohort.map(run=>run.workflow_run_id).join(";"),JSON.stringify(values)].map(csvCell).join(","));
  }
 }
 for(const run of cohort)for(const engine of ["postgresql","mysql"]){
  const memory=run.engines?.[engine]?.batch_memory||{};
  lines.push(["batch_memory",run.scale_rows,engine,"",cohort.length,"","","","","","","","","",cohort.map(item=>item.workflow_run_id).join(";"),"",run.workflow_run_id,run.workflow_run_number,memory.peak_usage_bytes,Number.isFinite(memory.peak_usage_bytes)?memory.peak_usage_bytes/1048576:"",memory.sample_count,memory.scope,"","","","",""].map(csvCell).join(","));
  const disk=run.engines?.[engine]?.host_disk_observation;
  if(disk)lines.push(["host_disk_headroom",run.scale_rows,engine,"",cohort.length,"","","","","","","","","",cohort.map(item=>item.workflow_run_id).join(";"),"",run.workflow_run_id,run.workflow_run_number,"","",disk.sample_count,disk.scope,disk.metric,disk.minimum_free_bytes_observed,disk.minimum_free_bytes_observed/1073741824,disk.sample_count,disk.scope].map(csvCell).join(","));
 }
 return lines.join("\r\n")+"\r\n";
}
function buildRawObservationCsv(runs){
 if(!Array.isArray(runs)||runs.length===0||!runs.every(validSession))
  throw new Error("Raw export requires a non-empty catalogue of validated empirical sessions.");
 const ids=runs.map(run=>run.workflow_run_id);
 if(new Set(ids).size!==ids.length)throw new Error("Raw export refuses duplicate workflow run IDs.");
 const columns=["record_type","result_type","workflow_run_id","workflow_run_number","run_url","source_revision","scale_rows","engine","engine_version","driver_version","workload","repetition","duration_ms","status","schema","warmups","repetitions","timing_boundary","metric","value_bytes","measurement_boundary","sampling_method","scope","data_directory","mount_type","validation_status","validation_passed","validation_evidence_json"];
 const lines=[columns.map(csvCell).join(",")];
 const emit=record=>lines.push(columns.map(key=>csvCell(record[key])).join(","));
 for(const run of runs)for(const engine of ENGINES){
  const details=run.engines[engine],base={workflow_run_id:run.workflow_run_id,workflow_run_number:run.workflow_run_number,run_url:run.run_url,source_revision:run.source_revision,scale_rows:run.scale_rows,engine,engine_version:details.version,driver_version:details.driver_version,schema:run.method.schema,warmups:run.method.warmups,repetitions:run.method.repetitions,timing_boundary:run.method.timing_boundary};
  for(const workload of WORKLOADS)run.workload_summary[engine][workload].repetitions_ms.forEach((duration,index)=>{const checks=run.workload_summary[engine][workload].result_validation;const evidence=Array.isArray(checks)?checks[index]:null;emit({...base,record_type:"measurement",result_type:"empirical_client_observation",workload,repetition:index+1,duration_ms:duration,status:"completed",validation_status:evidence?"result-shape-validated":"legacy-no-result-validation",validation_passed:evidence?.passed===true?"true":"",validation_evidence_json:evidence?JSON.stringify(evidence):""});});
  const memory=details.batch_memory;
  emit({...base,record_type:"batch_memory",result_type:"empirical_resource_observation",metric:memory.metric,value_bytes:memory.peak_usage_bytes,scope:memory.scope});
  const disk=details.host_disk_observation;
  if(disk)emit({...base,record_type:"host_disk_headroom",result_type:"empirical_resource_observation",metric:disk.metric,value_bytes:disk.minimum_free_bytes_observed,scope:disk.scope});
  const storage=details.database_storage_observation;
  if(storage)emit({...base,record_type:"database_storage_boundary",result_type:"empirical_resource_observation",metric:storage.metric,value_bytes:storage.volume_growth_bytes,measurement_boundary:storage.measurement_boundary,sampling_method:storage.sampling_method,scope:storage.scope,data_directory:storage.data_directory,mount_type:storage.mount_type});
 }
 return lines.join("\r\n")+"\r\n";
}
function bindRawExport(runs,doc){
 const button=doc.getElementById("recorded-raw-export");
 if(!button)return;
 const valid=Array.isArray(runs)&&runs.length>0&&runs.every(validSession)&&new Set(runs.map(run=>run.workflow_run_id)).size===runs.length;
 button.hidden=!valid;button.disabled=!valid;
 button.onclick=()=>{
  const csv=buildRawObservationCsv(runs);
  const blob=new Blob(["\uFEFF"+csv],{type:"text/csv;charset=utf-8"});
  const url=URL.createObjectURL(blob),anchor=doc.createElement("a");anchor.href=url;
  anchor.download="db-performance-raw-recorded-observations.csv";
  doc.body.appendChild(anchor);anchor.click();anchor.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
 };
}
function bindSessionExport(runs,doc){
 const button=doc.getElementById("recorded-session-export");
 if(!button)return;
 const cohort=compatibleSessionCohort(runs);
 button.hidden=cohort.length<2;
 button.disabled=cohort.length<2;
 button.onclick=()=>{
  const csv=buildSessionCsv(runs);
  const blob=new Blob([csv],{type:"text/csv;charset=utf-8"});
  const url=URL.createObjectURL(blob),anchor=doc.createElement("a");
  anchor.href=url;anchor.download="db-performance-independent-sessions.csv";
  doc.body.appendChild(anchor);anchor.click();anchor.remove();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
 };
}
function renderSessionComparison(runs,doc){
 const body=doc.getElementById("recorded-session-body"),meta=doc.getElementById("recorded-session-meta"),memory=doc.getElementById("recorded-memory-history");
 const cohort=compatibleSessionCohort(runs);
 bindSessionExport(runs,doc);
 if(cohort.length<2){
   body.innerHTML='<tr class="empty"><td colspan="4">At least two compatible independent sessions are needed for a cross-session comparison.</td></tr>';
   meta.textContent=cohort.length+" COMPATIBLE SESSION"+(cohort.length===1?"":"S")+" · INSUFFICIENT FOR COMPARISON";
   memory.textContent="No cross-session resource history available.";
   return null;
 }
 const labels={select:"SELECT",join:"JOIN",count:"COUNT",sum:"SUM",insert:"INSERT",update:"UPDATE"};
 const order=["select","join","count","sum","insert","update"];
 const mean=values=>values.reduce((sum,value)=>sum+value,0)/values.length;
 const sd=values=>{const avg=mean(values);return Math.sqrt(values.reduce((sum,value)=>sum+(value-avg)**2,0)/(values.length-1));};
 const fmt=value=>Number(value).toLocaleString("en-IN",{maximumFractionDigits:2})+" ms";
 const rows=order.map(workload=>{
   const pg=cohort.map(run=>run.workload_summary.postgresql[workload].mean_ms);
   const my=cohort.map(run=>run.workload_summary.mysql[workload].mean_ms);
   const pgWins=pg.filter((value,index)=>value<my[index]).length;
   const myWins=my.filter((value,index)=>value<pg[index]).length;
   const unstable=cohort.filter(run=>!comparisonQuality(run,workload).eligible);
   const direction=unstable.length?"Withheld · within-run variability in "+unstable.map(run=>"run #"+run.workflow_run_number).join(", "):
     pgWins===cohort.length?"PostgreSQL lower in "+pgWins+"/"+cohort.length:
     myWins===cohort.length?"MySQL lower in "+myWins+"/"+cohort.length:
     "Mixed / tied ("+pgWins+" PG, "+myWins+" MySQL)";
   return {workload,pgMean:mean(pg),pgSd:sd(pg),myMean:mean(my),mySd:sd(my),direction};
 });
 body.innerHTML=rows.map(row=>'<tr><td>'+labels[row.workload]+'</td><td class="num">'+fmt(row.pgMean)+' <span class="muted">· SD '+fmt(row.pgSd)+'</span></td><td class="num">'+fmt(row.myMean)+' <span class="muted">· SD '+fmt(row.mySd)+'</span></td><td>'+row.direction+'</td></tr>').join("");
 meta.textContent=cohort.length+" INDEPENDENT SESSIONS · "+Number(cohort[0].scale_rows).toLocaleString("en-IN")+" ROWS";
 memory.textContent=cohort.map(run=>{
   const label="Run #"+run.workflow_run_number;
   const pg=run.engines?.postgresql?.batch_memory?.peak_usage_bytes;
   const my=run.engines?.mysql?.batch_memory?.peak_usage_bytes;
   const pgDisk=run.engines?.postgresql?.host_disk_observation?.minimum_free_bytes_observed;
   const myDisk=run.engines?.mysql?.host_disk_observation?.minimum_free_bytes_observed;
   return label+": batch memory — PostgreSQL "+(Number.isFinite(pg)?(pg/1048576).toFixed(1)+" MiB":"n/a")+
     ", MySQL "+(Number.isFinite(my)?(my/1048576).toFixed(1)+" MiB":"n/a")+
     "; host root minimum free — PostgreSQL "+(Number.isFinite(pgDisk)?(pgDisk/1073741824).toFixed(1)+" GiB":"not recorded")+
     ", MySQL "+(Number.isFinite(myDisk)?(myDisk/1073741824).toFixed(1)+" GiB":"not recorded");
 }).join(" | ");
 return {sessions:cohort.length,rows};
}
function renderLatestProvenance(run,doc){
 const target=doc.getElementById("recorded-provenance");
 if(!target)return;
 const profile=run.runner_profile||{},method=run.method||{},engines=run.engines||{};
 const gib=bytes=>Number.isFinite(bytes)?(bytes/1073741824).toFixed(2)+" GiB":"not recorded";
 const mib=bytes=>Number.isFinite(bytes)?(bytes/1048576).toFixed(0)+" MiB":"not recorded";
 const text=value=>(typeof value==="string"&&value.trim())||typeof value==="number"&&Number.isFinite(value)?String(value):"not recorded";
 const items=[
  ["Workflow run","#"+text(run.workflow_run_number)+" · "+text(run.workflow_run_id)],
  ["Source revision",text(run.source_revision)],
  ["Dataset",Number.isSafeInteger(run.scale_rows)?run.scale_rows.toLocaleString("en-IN")+" sales_order rows":"not recorded"],
  ["Schema",text(method.schema)],
  ["Engines","PostgreSQL "+text(engines.postgresql?.version)+" (driver "+text(engines.postgresql?.driver_version)+"); MySQL "+text(engines.mysql?.version)+" (driver "+text(engines.mysql?.driver_version)+")"],
  ["Runner",text(profile.os)+" · "+text(profile.architecture)+" · "+text(profile.logical_cpu_count)+" logical CPUs · "+mib(profile.host_memory_mib*1048576)+" host memory"],
  ["Container limits",Number.isFinite(profile.container_limits?.cpu_limit_cores)?profile.container_limits.cpu_limit_cores+" vCPU and "+gib(profile.container_limits.memory_limit_bytes)+" per database container": "not recorded"],
  ["Protocol",Number.isInteger(method.warmups)?method.warmups+" untimed warm-up(s) · "+method.repetitions+" measured repetitions · "+(Number.isSafeInteger(method.write_rows)?method.write_rows.toLocaleString("en-IN"):"not recorded")+" write-probe rows":"not recorded"],
  ["Timing boundary",text(method.timing_boundary)],
  ["Cache policy",text(method.cache_policy)],
  ["Memory scope",text(method.memory_scope)]
 ];
 for(const engine of ["postgresql","mysql"]){
  const m=engines[engine]?.batch_memory||{},quality=m.sampling_quality||{};
  const cadence=Number.isFinite(quality.maximum_observed_gap_seconds)?"; max observed sample gap "+quality.maximum_observed_gap_seconds.toFixed(3)+" s":"";
  items.push([engine==="postgresql"?"PostgreSQL batch memory":"MySQL batch memory",
   Number.isFinite(m.peak_usage_bytes)?mib(m.peak_usage_bytes)+" peak observed · "+text(m.sample_count)+" samples"+cadence+" · "+text(m.scope):"not recorded"]);
 }
 const disk=engines.postgresql?.host_disk_observation;
 if(disk&&Number.isFinite(disk.minimum_free_bytes_observed))items.push(["Host disk headroom",gib(disk.minimum_free_bytes_observed)+" minimum free on shared runner root filesystem; not database memory"]);
 target.replaceChildren();
 for(const [label,value] of items){
  const row=doc.createElement("div"),dt=doc.createElement("dt"),dd=doc.createElement("dd");
  dt.textContent=label;dd.textContent=value;row.append(dt,dd);target.appendChild(row);
 }
}
function renderCatalogue(data,doc){
 const status=doc.getElementById("recorded-status"),body=doc.getElementById("recorded-body"),meta=doc.getElementById("recorded-meta"),memory=doc.getElementById("recorded-memory"),link=doc.getElementById("recorded-run-link");
 if(!data||data.result_type!=="empirical_client_observation_catalogue"||!Array.isArray(data.runs))throw new Error("The recorded-results catalogue has an unsupported format.");
 if(!data.runs.length){status.textContent="No validated runs have been published yet. Complete a controlled benchmark workflow to populate this section.";body.innerHTML='<tr class="empty"><td colspan="4">No recorded benchmark sessions yet.</td></tr>';meta.textContent="NO RECORDED SESSIONS";memory.textContent="Not available";const provenance=doc.getElementById("recorded-provenance");if(provenance)provenance.replaceChildren();link.hidden=true;bindRawExport([],doc);renderSessionComparison([],doc);return;}
 bindRawExport(data.runs,doc);
 renderSessionComparison(data.runs,doc);
 const run=data.runs[0],summary=run.workload_summary||{},labels={select:"SELECT",join:"JOIN",count:"COUNT",sum:"SUM",insert:"INSERT",update:"UPDATE"};
 const order=["select","join","count","sum","insert","update"];
 if(!validSession(run))throw new Error("The latest recorded run failed empirical provenance or measurement validation.");
 renderLatestProvenance(run,doc);
 const rows=order.map(workload=>({workload,mysql:summary.mysql?.[workload]?.mean_ms,postgresql:summary.postgresql?.[workload]?.mean_ms,quality:comparisonQuality(run,workload)}));
 if(rows.some(r=>![r.mysql,r.postgresql].every(v=>typeof v==="number"&&Number.isFinite(v)&&v>0)))throw new Error("The latest recorded run is missing valid workload means.");
 body.innerHTML=rows.map(r=>'<tr><td>'+labels[r.workload]+'</td><td class="num">'+formatMs(r.postgresql)+' <small>CV '+r.quality.cvs[1].toFixed(2)+'%</small></td><td class="num">'+formatMs(r.mysql)+' <small>CV '+r.quality.cvs[0].toFixed(2)+'%</small></td><td class="num">'+(r.quality.eligible?(r.postgresql<r.mysql?"PostgreSQL":r.mysql<r.postgresql?"MySQL":"Tie"):r.quality.label)+'</td></tr>').join("");
 meta.textContent="RUN #"+run.workflow_run_number+" · "+Number(run.scale_rows).toLocaleString("en-IN")+" ROWS · "+(data.runs.length)+" RECORDED SESSION(S)";
 status.textContent="Latest validated paired run. A lower mean is labelled comparable only when both engines have three repetitions and sample CV ≤ 10%; this is a conservative display rule, not a significance test.";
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
if(typeof module!=="undefined"&&module.exports)module.exports={renderCatalogue,renderSessionComparison,renderLatestProvenance,compatibleSessionCohort,buildSessionCsv,buildRawObservationCsv,validSession,load,withinRunCv,comparisonQuality,WITHIN_RUN_CV_LIMIT_PCT};
if(typeof document!=="undefined"){const node=document.getElementById("recorded-results");if(node){const url=node.dataset.catalogue||"data/recorded-results.json";load(url,document,window.fetch.bind(window)).catch(()=>{});}}
})(typeof window!=="undefined"?window:globalThis);
