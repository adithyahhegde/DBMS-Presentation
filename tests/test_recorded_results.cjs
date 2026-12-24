const test=require("node:test");const assert=require("node:assert/strict");const {renderCatalogue,renderSessionComparison}=require("../benchmark/recorded-results.js");
function fakeDocument(){const ids=["recorded-status","recorded-body","recorded-meta","recorded-memory","recorded-run-link","recorded-session-body","recorded-session-meta","recorded-memory-history"];const values=Object.fromEntries(ids.map(id=>[id,{textContent:"",innerHTML:"",hidden:false,href:"",title:""}]));return {getElementById:id=>values[id],values};}
function sample(){const workload={};for(const w of ["select","join","count","sum","insert","update"]){workload[w]={mean_ms:w==="insert"?5:10};}return {result_type:"empirical_client_observation_catalogue",runs:[{workflow_run_id:"42",workflow_run_number:8,scale_rows:1000000,run_url:"https://github.com/a/b/actions/runs/42",engines:{postgresql:{batch_memory:{peak_usage_bytes:1048576,scope:"entire engine benchmark batch: preparation, warm-up and measured queries"}},mysql:{batch_memory:{peak_usage_bytes:2097152,scope:"entire engine benchmark batch: preparation, warm-up and measured queries"}}},workload_summary:{mysql:JSON.parse(JSON.stringify(workload)),postgresql:JSON.parse(JSON.stringify(workload))}}]};}
test("renders validated six-operation recorded comparison and batch memory",()=>{const doc=fakeDocument();renderCatalogue(sample(),doc);assert.equal((doc.values["recorded-body"].innerHTML.match(/<tr>/g)||[]).length,6);assert.match(doc.values["recorded-meta"].textContent,/RUN #8/);assert.match(doc.values["recorded-memory"].textContent,/1.0 MiB/);assert.equal(doc.values["recorded-run-link"].hidden,false);});
test("empty catalogue is explicit and does not invent results",()=>{const doc=fakeDocument();renderCatalogue({result_type:"empirical_client_observation_catalogue",runs:[]},doc);assert.match(doc.values["recorded-status"].textContent,/No validated runs/);assert.match(doc.values["recorded-body"].innerHTML,/No recorded/);});
test("rejects illustrative data",()=>{assert.throws(()=>renderCatalogue({result_type:"illustrative_simulation",runs:[]},fakeDocument()),/unsupported format/);});
test("rejects missing workload means",()=>{const d=sample();delete d.runs[0].workload_summary.mysql.sum;assert.throws(()=>renderCatalogue(d,fakeDocument()),/missing valid workload means/);});

function secondSession(){const run=JSON.parse(JSON.stringify(sample().runs[0]));run.workflow_run_id="43";run.workflow_run_number=9;run.workload_summary.postgresql.select.mean_ms=8;run.workload_summary.mysql.select.mean_ms=12;run.engines.postgresql.batch_memory.peak_usage_bytes=3145728;run.engines.mysql.batch_memory.peak_usage_bytes=4194304;return run;}
test("aggregates session means, between-session SD and direction without pooling repetitions",()=>{const d=fakeDocument(),runs=[sample().runs[0],secondSession()];runs[0].workload_summary.postgresql.select.mean_ms=9;runs[0].workload_summary.mysql.select.mean_ms=11;const result=renderSessionComparison(runs,d);assert.equal(result.sessions,2);assert.equal(result.rows.length,6);assert.match(d.values["recorded-session-meta"].textContent,/2 INDEPENDENT SESSIONS/);assert.match(d.values["recorded-session-body"].innerHTML,/PostgreSQL lower in 2\/2/);assert.match(d.values["recorded-memory-history"].textContent,/Run #8/);assert.match(d.values["recorded-memory-history"].textContent,/Run #9/);});
test("does not combine incompatible scales",()=>{const d=fakeDocument(),a=sample().runs[0],b=secondSession();b.scale_rows=3000000;assert.equal(renderSessionComparison([a,b],d),null);assert.match(d.values["recorded-session-body"].innerHTML,/At least two compatible/);});

test("does not combine sessions with different database versions",()=>{const d=fakeDocument(),a=sample().runs[0],b=secondSession();a.engines.postgresql.version="17.12";b.engines.postgresql.version="18.0";assert.equal(renderSessionComparison([a,b],d),null);assert.match(d.values["recorded-session-body"].innerHTML,/At least two compatible/);});

test("exports descriptive session means and separately scoped batch memory",()=>{
 const runs=[sample().runs[0],secondSession()];
 runs[0].workflow_run_id="run,42";
 runs[0].workload_summary.postgresql.select.mean_ms=9;
 runs[0].workload_summary.mysql.select.mean_ms=11;
 const csv=require("../benchmark/recorded-results.js").buildSessionCsv(runs);
 assert.match(csv,/workload_summary,1000000,postgresql,select,2/);
 assert.match(csv,/"run,42;43"/);
 assert.match(csv,/batch_memory,1000000,postgresql/);
 assert.match(csv,/entire engine benchmark batch/);
 assert.match(csv,/peak_batch_memory_mib/);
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
