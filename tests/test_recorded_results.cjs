const test=require("node:test");const assert=require("node:assert/strict");const {renderCatalogue,renderSessionComparison}=require("../benchmark/recorded-results.js");
function evidenceFor(workload,repetition,scale=1000000,writeRows=10000){
 const base={repetition,passed:true};
 if(workload==="select"||workload==="join")return {...base,rows_fetched:scale,expected_rows_match:true};
 if(workload==="count")return {...base,count_result:scale,expected_rows_match:true};
 if(workload==="sum")return {...base,sum_non_null:true,sum_cents:12345,expected_sum_match:true};
 return {...base,verified_write_rows:writeRows};
}
function fakeDocument(){const ids=["recorded-status","recorded-body","recorded-meta","recorded-memory","recorded-run-link","recorded-session-body","recorded-session-meta","recorded-memory-history","recorded-raw-export"];const values=Object.fromEntries(ids.map(id=>[id,{textContent:"",innerHTML:"",hidden:false,href:"",title:"",disabled:false,onclick:null}]));return {getElementById:id=>values[id],values};}
function setMeasurements(item,values){
 const mean=values.reduce((a,b)=>a+b,0)/values.length,sorted=[...values].sort((a,b)=>a-b);
 const variance=values.reduce((sum,value)=>sum+(value-mean)**2,0)/(values.length-1),stdev=Math.sqrt(variance);
 item.repetitions_ms=values;item.mean_ms=Math.round(mean*1000)/1000;
 item.median_ms=Math.round((sorted.length%2?sorted[(sorted.length-1)/2]:(sorted[sorted.length/2-1]+sorted[sorted.length/2])/2)*1000)/1000;
 item.sample_stdev_ms=Math.round(stdev*1000)/1000;item.min_ms=Math.min(...values);item.max_ms=Math.max(...values);
 item.coefficient_of_variation_pct=Math.round(stdev/mean*100*100)/100;
}
function sample(){
 const workloads={};
 for(const w of ["select","join","count","sum","insert","update"]){
  const values=w==="insert"?[4,5,6]:[9,10,11];
  const mean=values.reduce((a,b)=>a+b,0)/3,sorted=[...values].sort((a,b)=>a-b);
  const variance=values.reduce((sum,value)=>sum+(value-mean)**2,0)/2,stdev=Math.sqrt(variance);
  workloads[w]={mean_ms:Math.round(mean*1000)/1000,median_ms:Math.round(sorted[1]*1000)/1000,
   sample_stdev_ms:Math.round(stdev*1000)/1000,min_ms:Math.min(...values),max_ms:Math.max(...values),
   coefficient_of_variation_pct:Math.round(stdev/mean*100*100)/100,repetitions_ms:values};
 }
 const engines={};
 for(const [engine,peak] of [["postgresql",1048576],["mysql",2097152]]){
  engines[engine]={version:engine==="postgresql"?"17.12":"8.4.13",batch_memory:{
   engine,scale_rows:1000000,metric:"peak_database_container_memory_bytes",peak_usage_bytes:peak,
   container_memory_limit_bytes:8589934592,sample_count:10,sample_interval_seconds:1,
   source:"docker stats .MemUsage on Linux",scope:"entire engine benchmark batch: preparation, warm-up and measured queries"
  },host_disk_observation:{metric:"host_root_filesystem_free_bytes",scope:"runner root filesystem; shared host capacity",total_bytes_at_start:10000000000,free_bytes_at_start:8000000000,minimum_free_bytes_observed:7000000000,free_bytes_at_end:7500000000,sample_count:10,sample_interval_seconds:1}};
 }
 return {result_type:"empirical_client_observation_catalogue",runs:[{
  workflow_run_id:"42",workflow_run_number:8,source_revision:"abc123",scale_rows:1000000,
  run_url:"https://github.com/a/b/actions/runs/42",
  method:{schema:"simplified customer/sales_order/write_probe",timing_boundary:"client fetch and commit",repetitions:3,warmups:1,write_rows:10000,sum_validation_mode:"prepared_dataset_oracle",expected_sum_cents:12345},
  engines,workload_summary:{mysql:JSON.parse(JSON.stringify(workloads)),postgresql:JSON.parse(JSON.stringify(workloads))}
 }]};
}
test("renders validated six-operation recorded comparison and batch memory",()=>{const doc=fakeDocument();renderCatalogue(sample(),doc);assert.equal((doc.values["recorded-body"].innerHTML.match(/<tr>/g)||[]).length,6);assert.match(doc.values["recorded-meta"].textContent,/RUN #8/);assert.match(doc.values["recorded-memory"].textContent,/1.0 MiB/);assert.equal(doc.values["recorded-run-link"].hidden,false);});
test("empty catalogue is explicit and does not invent results",()=>{const doc=fakeDocument();renderCatalogue({result_type:"empirical_client_observation_catalogue",runs:[]},doc);assert.match(doc.values["recorded-status"].textContent,/No validated runs/);assert.match(doc.values["recorded-body"].innerHTML,/No recorded/);});
test("rejects illustrative data",()=>{assert.throws(()=>renderCatalogue({result_type:"illustrative_simulation",runs:[]},fakeDocument()),/unsupported format/);});
test("rejects missing workload means",()=>{const d=sample();delete d.runs[0].workload_summary.mysql.sum;assert.throws(()=>renderCatalogue(d,fakeDocument()),/failed empirical provenance/);});

function secondSession(){const run=JSON.parse(JSON.stringify(sample().runs[0]));run.workflow_run_id="43";run.workflow_run_number=9;setMeasurements(run.workload_summary.postgresql.select,[7.5,8,8.5]);setMeasurements(run.workload_summary.mysql.select,[11,12,13]);run.engines.postgresql.batch_memory.peak_usage_bytes=3145728;run.engines.mysql.batch_memory.peak_usage_bytes=4194304;return run;}
test("aggregates session means, between-session SD and direction without pooling repetitions",()=>{const d=fakeDocument(),runs=[sample().runs[0],secondSession()];setMeasurements(runs[0].workload_summary.postgresql.select,[8.5,9,9.5]);setMeasurements(runs[0].workload_summary.mysql.select,[10.5,11,11.5]);const result=renderSessionComparison(runs,d);assert.equal(result.sessions,2);assert.equal(result.rows.length,6);assert.match(d.values["recorded-session-meta"].textContent,/2 INDEPENDENT SESSIONS/);assert.match(d.values["recorded-session-body"].innerHTML,/PostgreSQL lower in 2\/2/);assert.match(d.values["recorded-memory-history"].textContent,/Run #8/);assert.match(d.values["recorded-memory-history"].textContent,/Run #9/);});
test("does not combine incompatible scales",()=>{const d=fakeDocument(),a=sample().runs[0],b=secondSession();b.scale_rows=3000000;assert.equal(renderSessionComparison([a,b],d),null);assert.match(d.values["recorded-session-body"].innerHTML,/At least two compatible/);});

test("does not combine sessions with different database versions",()=>{const d=fakeDocument(),a=sample().runs[0],b=secondSession();a.engines.postgresql.version="17.12";b.engines.postgresql.version="18.0";assert.equal(renderSessionComparison([a,b],d),null);assert.match(d.values["recorded-session-body"].innerHTML,/At least two compatible/);});

test("exports descriptive session means and separately scoped batch memory",()=>{
 const runs=[sample().runs[0],secondSession()];
 runs[0].workflow_run_id="run,42";
 setMeasurements(runs[0].workload_summary.postgresql.select,[8,9,10]);
 setMeasurements(runs[0].workload_summary.mysql.select,[10,11,12]);
 const csv=require("../benchmark/recorded-results.js").buildSessionCsv(runs);
 assert.match(csv,/workload_summary,1000000,postgresql,select,2/);
 assert.match(csv,/"run,42;43"/);
 assert.match(csv,/batch_memory,1000000,postgresql/);
 assert.match(csv,/entire engine benchmark batch/);
 assert.match(csv,/peak_batch_memory_mib/);
 assert.match(csv,/host_disk_headroom/);
 assert.match(csv,/host_disk_minimum_free_gib/);assert.match(csv,/within_run_cv_limit_pct,sessions_within_run_cv_pass,sessions_within_run_cv_fail/);
});
test("refuses cross-session CSV when fewer than two compatible runs exist",()=>{
 const {buildSessionCsv}=require("../benchmark/recorded-results.js");
 assert.throws(()=>buildSessionCsv(sample().runs),/At least two compatible sessions/);
});
test("CSV quotes embedded commas, quotes and newlines",()=>{
 const {buildSessionCsv}=require("../benchmark/recorded-results.js");
 const runs=[sample().runs[0],secondSession()];
 runs[0].workflow_run_id='run,"42"'+String.fromCharCode(10)+'line';
 const csv=buildSessionCsv(runs);
 assert.ok(csv.includes('"run,""42""'+String.fromCharCode(10)+'line;43"'));
});

test("rejects a repetition list that does not match declared method",()=>{
 const data=sample();data.runs[0].workload_summary.mysql.select.repetitions_ms=[9,10];
 assert.equal(require("../benchmark/recorded-results.js").validSession(data.runs[0]),false);
 assert.equal(renderSessionComparison(data.runs,fakeDocument()),null);
});
test("rejects a stored mean that disagrees with repetition values",()=>{
 const data=sample();data.runs[0].workload_summary.mysql.select.mean_ms=999;
 assert.equal(require("../benchmark/recorded-results.js").validSession(data.runs[0]),false);
});
test("rejects batch-memory observations above the declared container limit",()=>{
 const data=sample();data.runs[0].engines.mysql.batch_memory.peak_usage_bytes=9000000000;
 assert.equal(require("../benchmark/recorded-results.js").validSession(data.runs[0]),false);
});
test("rejects invalid host disk data while allowing legacy sessions without it",()=>{const data=sample();data.runs[0].engines.mysql.host_disk_observation.minimum_free_bytes_observed=9000000000;assert.equal(require("../benchmark/recorded-results.js").validSession(data.runs[0]),false);const legacy=sample().runs[0];delete legacy.engines.mysql.host_disk_observation;assert.equal(require("../benchmark/recorded-results.js").validSession(legacy),true);});
test("rejects duplicate workflow IDs in a cohort",()=>{
 const data=sample(),copy=JSON.parse(JSON.stringify(data.runs[0]));
 assert.equal(renderSessionComparison([data.runs[0],copy],fakeDocument()),null);
});
test("exports every validated per-repetition observation with provenance and separate resource records",()=>{
 const {buildRawObservationCsv}=require("../benchmark/recorded-results.js");
 const csv=buildRawObservationCsv([sample().runs[0]]);
 const lines=csv.trim().split("\r\n");
 assert.equal(lines.length,41);
 assert.match(lines[0],/record_type,result_type,workflow_run_id/);
 assert.match(csv,/measurement,empirical_client_observation,42,8/);
 assert.match(csv,/select,1,9,completed/);
 assert.match(csv,/batch_memory,empirical_resource_observation/);
 assert.match(csv,/host_disk_headroom,empirical_resource_observation/);
 assert.match(csv,/entire engine benchmark batch/);
});
test("raw export refuses malformed or duplicate sessions rather than silently dropping evidence",()=>{
 const {buildRawObservationCsv}=require("../benchmark/recorded-results.js");
 const bad=secondSession();bad.workload_summary.mysql.select.repetitions_ms=[1];
 assert.throws(()=>buildRawObservationCsv([sample().runs[0],bad]),/validated empirical sessions/);
 assert.throws(()=>buildRawObservationCsv([sample().runs[0],sample().runs[0]]),/duplicate workflow run IDs/);
});
test("recorded catalogue exposes raw export only when every session validates",()=>{
 const d=fakeDocument(),data=sample();renderCatalogue(data,d);
 assert.equal(d.values["recorded-raw-export"].hidden,false);
});
test("rejects a malformed latest catalogue entry instead of rendering its means",()=>{
 const data=sample();delete data.runs[0].method;
 assert.throws(()=>renderCatalogue(data,fakeDocument()),/failed empirical provenance/);
});

test("prefixes spreadsheet formula-leading provenance text in raw CSV exports",()=>{
 const {buildRawObservationCsv}=require("../benchmark/recorded-results.js");
 const run=sample().runs[0];
 run.workflow_run_id="=HYPERLINK(\"https://attacker.invalid\",\"open\")";
 run.run_url="+SUM(1,1)";
 run.source_revision="@cmd";
 run.method.schema="-1+2";
 const csv=buildRawObservationCsv([run]);
 assert.match(csv,/'=HYPERLINK/);
 assert.match(csv,/'\+SUM\(1,1\)/);
 assert.match(csv,/'@cmd/);
 assert.match(csv,/'-1\+2/);
});
test("prefixes leading control characters and formula-like IDs in session CSV",()=>{
 const {buildSessionCsv}=require("../benchmark/recorded-results.js");
 const a=sample().runs[0],b=secondSession();
 a.workflow_run_id="\t=1+1";
 b.workflow_run_id="43";
 const csv=buildSessionCsv([a,b]);
 assert.match(csv,/'\t=1\+1/);
});

test("latest catalogue withholds lower-mean labels for unstable SUM and INSERT pairs",()=>{
 const fs=require("node:fs"),path=require("node:path");
 const data=JSON.parse(fs.readFileSync(path.join(__dirname,"..","data","recorded-results.json"),"utf8"));
 const latest=data.runs[0];
 assert.equal(latest.workflow_run_number,"37");
 assert.ok(latest.workload_summary.postgresql.sum.coefficient_of_variation_pct>10);
 assert.ok(latest.workload_summary.mysql.insert.coefficient_of_variation_pct>10);
 assert.ok(latest.workload_summary.postgresql.update.coefficient_of_variation_pct<=10);
 assert.ok(latest.workload_summary.mysql.update.coefficient_of_variation_pct<=10);
 const doc=fakeDocument();renderCatalogue(data,doc);
 const html=doc.values["recorded-body"].innerHTML;
 assert.equal((html.match(/Withheld · CV > 10%/g)||[]).length,2);
 assert.match(html,new RegExp(`CV ${latest.workload_summary.postgresql.sum.coefficient_of_variation_pct.toFixed(2)}%`));
 assert.match(html,new RegExp(`CV ${latest.workload_summary.mysql.insert.coefficient_of_variation_pct.toFixed(2)}%`));
});
test("cross-session direction is withheld when any included session is unstable within-run",()=>{
 const d=fakeDocument(),a=sample().runs[0],b=secondSession();
 setMeasurements(a.workload_summary.postgresql.select,[1,1,100]);
 const result=renderSessionComparison([a,b],d);
 assert.equal(result.rows.find(row=>row.workload==="select").direction,"Withheld · within-run variability in run #8");
});

test("rejects stored median, spread, range or CV that disagrees with raw repetitions",()=>{
 const {validSession}=require("../benchmark/recorded-results.js");
 for(const field of ["median_ms","sample_stdev_ms","min_ms","max_ms","coefficient_of_variation_pct"]){
  const data=sample();data.runs[0].workload_summary.mysql.select[field]+=1;
  assert.equal(validSession(data.runs[0]),false,field+" must be derived from raw repetitions");
 }
});
test("accepts summary statistics recomputed from the published repetition precision",()=>{
 const data=sample();
 assert.equal(require("../benchmark/recorded-results.js").validSession(data.runs[0]),true);
});

test("validates optional database storage boundary arithmetic, engine identity and provenance",()=>{
 const {validSession}=require("../benchmark/recorded-results.js");
 const run=sample().runs[0];
 for(const engine of ["mysql","postgresql"]){
  const start=1000,end=1600,layerStart=20,layerEnd=30;
  const storage={
   metric:"database_data_volume_bytes",scope:"database data mount size measured at engine-batch boundaries",
   source:"sudo du -sb of the exact Docker mount source",engine,
   data_directory:engine==="mysql"?"/var/lib/mysql":"/var/lib/postgresql/data",
   mount_type:"volume",measurement_boundary:"immediately before and after the engine batch",
   sampling_method:"two boundary snapshots only",volume_bytes_at_start:start,volume_bytes_at_end:end,
   volume_growth_bytes:end-start,container_writable_layer_bytes_at_start:layerStart,
   container_writable_layer_bytes_at_end:layerEnd,container_writable_layer_growth_bytes:layerEnd-layerStart
  };
  run.engines[engine].database_storage_observation=JSON.parse(JSON.stringify(storage));
  run.engines[engine].batch_memory.database_storage_observation=JSON.parse(JSON.stringify(storage));
 }
 assert.equal(validSession(run),true,"valid boundary measurements should pass");
 const cases=[
  r=>{r.engines.mysql.database_storage_observation.volume_growth_bytes+=1;},
  r=>{r.engines.postgresql.database_storage_observation.engine="mysql";},
  r=>{r.engines.mysql.database_storage_observation.volume_bytes_at_start=-1;},
  r=>{r.engines.postgresql.database_storage_observation.source="";},
  r=>{r.engines.mysql.database_storage_observation.container_writable_layer_growth_bytes=0;},
  r=>{r.engines.mysql.batch_memory.database_storage_observation.volume_growth_bytes+=1;}
 ];
 for(const corrupt of cases){
  const copy=JSON.parse(JSON.stringify(run));corrupt(copy);
  assert.equal(validSession(copy),false,"corrupt storage evidence must be rejected");
 }
 const legacy=sample().runs[0];
 assert.equal(validSession(legacy),true,"older sessions without storage evidence remain valid");
});

test("requires exact parity for every duplicated database storage provenance field",()=>{
 const {validSession}=require("../benchmark/recorded-results.js");
 const run=sample().runs[0];
 for(const engine of ["mysql","postgresql"]){
  const storage={
   metric:"database_data_volume_bytes",scope:"database data mount size measured at engine-batch boundaries",
   source:"sudo du -sb exact Docker mount",engine,
   data_directory:engine==="mysql"?"/var/lib/mysql":"/var/lib/postgresql/data",
   mount_type:"volume",measurement_boundary:"before and after engine batch",
   sampling_method:"two boundary snapshots only",
   volume_bytes_at_start:100,volume_bytes_at_end:200,volume_growth_bytes:100,
   container_writable_layer_bytes_at_start:10,container_writable_layer_bytes_at_end:15,
   container_writable_layer_growth_bytes:5
  };
  run.engines[engine].database_storage_observation=JSON.parse(JSON.stringify(storage));
  run.engines[engine].batch_memory.database_storage_observation=JSON.parse(JSON.stringify(storage));
 }
 assert.equal(validSession(run),true);
 for(const [field,value] of [
  ["source","different measurement source"],
  ["data_directory","/different/path"],
  ["measurement_boundary","continuous sampling"],
  ["sampling_method","one snapshot"],
  ["scope","different scope"],
  ["mount_type","bind"]
 ]){
  const copy=JSON.parse(JSON.stringify(run));
  copy.engines.mysql.batch_memory.database_storage_observation[field]=value;
  assert.equal(validSession(copy),false,"must reject nested mismatch for "+field);
 }
 const extraKey=JSON.parse(JSON.stringify(run));
 extraKey.engines.postgresql.batch_memory.database_storage_observation.unexpected="extra";
 assert.equal(validSession(extraKey),false,"must reject additional duplicated metadata");
});

test("raw CSV preserves per-repetition validation evidence when present",()=>{
 const {buildRawObservationCsv}=require("../benchmark/recorded-results.js");
 const run=sample().runs[0];
 for(const engine of ["mysql","postgresql"])for(const workload of ["select","join","count","sum","insert","update"])run.workload_summary[engine][workload].result_validation=[1,2,3].map(repetition=>evidenceFor(workload,repetition));
 const csv=buildRawObservationCsv([run]);
 assert.match(csv,/validation_status,validation_passed,validation_evidence_json/);
 assert.match(csv,/result-shape-validated,true/);
 assert.match(csv,/rows_fetched/);
});
test("rejects a new-format session with a failed repetition validation",()=>{
 const run=sample().runs[0];
 run.workload_summary.mysql.select.result_validation=[{repetition:1,passed:true},{repetition:2,passed:false},{repetition:3,passed:true}];
 assert.equal(require("../benchmark/recorded-results.js").validSession(run),false);
});
test("validates workload-specific result evidence rather than trusting a passed flag",()=>{
 const {validSession}=require("../benchmark/recorded-results.js");
 const run=sample().runs[0];
 for(const engine of ["mysql","postgresql"])for(const workload of ["select","join","count","sum","insert","update"])
  run.workload_summary[engine][workload].result_validation=[1,2,3].map(repetition=>evidenceFor(workload,repetition));
 assert.equal(validSession(run),true);
 const bad=JSON.parse(JSON.stringify(run));bad.workload_summary.mysql.join.result_validation[1].rows_fetched=999999;assert.equal(validSession(bad),false);
 const badWrite=JSON.parse(JSON.stringify(run));badWrite.workload_summary.postgresql.insert.result_validation[0].verified_write_rows=9999;assert.equal(validSession(badWrite),false);
 const badCount=JSON.parse(JSON.stringify(run));badCount.workload_summary.mysql.count.result_validation[2].expected_rows_match=false;assert.equal(validSession(badCount),false);
});
test("browser validates prepared SUM oracle cents instead of only non-null status",()=>{
 const {validSession}=require("../benchmark/recorded-results.js");const run=sample().runs[0];
 for(const engine of ["mysql","postgresql"])run.workload_summary[engine].sum.result_validation=[1,2,3].map(repetition=>evidenceFor("sum",repetition));
 assert.equal(validSession(run),true);
 const mismatch=JSON.parse(JSON.stringify(run));mismatch.workload_summary.mysql.sum.result_validation[1].sum_cents=12344;assert.equal(validSession(mismatch),false);
 const missing=JSON.parse(JSON.stringify(run));delete missing.workload_summary.postgresql.sum.result_validation[0].expected_sum_match;assert.equal(validSession(missing),false);
});
test("browser accepts external SUM non-null evidence without inventing an oracle",()=>{
 const {validSession}=require("../benchmark/recorded-results.js");const run=sample().runs[0];
 run.method.sum_validation_mode="external_dataset_non_null_only";run.method.expected_sum_cents=null;
 for(const engine of ["mysql","postgresql"])run.workload_summary[engine].sum.result_validation=[1,2,3].map(repetition=>({repetition,passed:true,sum_non_null:true}));
 assert.equal(validSession(run),true);
 const overstated=JSON.parse(JSON.stringify(run));overstated.workload_summary.mysql.sum.result_validation[0].sum_cents=12345;assert.equal(validSession(overstated),false);
});
test("raw CSV explicitly distinguishes legacy measurements without result validation",()=>{
 const {buildRawObservationCsv}=require("../benchmark/recorded-results.js");
 const csv=buildRawObservationCsv([sample().runs[0]]);
 assert.match(csv,/legacy-no-result-validation,,/);
});
