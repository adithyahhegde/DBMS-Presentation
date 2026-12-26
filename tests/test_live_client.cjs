const test=require("node:test"),assert=require("node:assert/strict");
const {buildRequest,aggregateMeasurements,csvForResults}=require("../benchmark/live-client.js");
test("four UI categories map to six separately measured SQL operations",()=>{
 const base={engines:["PostgreSQL","MySQL"],scale_rows:1000000};
 assert.deepEqual(buildRequest({...base,operation:"select"}).workloads,["select"]);
 assert.deepEqual(buildRequest({...base,operation:"join"}).workloads,["join"]);
 assert.deepEqual(buildRequest({...base,operation:"aggregate"}).workloads,["count","sum"]);
 assert.deepEqual(buildRequest({...base,operation:"insert"}).workloads,["insert"]);
 assert.deepEqual(buildRequest({...base,operation:"update"}).workloads,["update"]);
 assert.deepEqual(buildRequest({...base,operation:"write",write_operation:"insert"}).workloads,["insert"]);
 assert.deepEqual(buildRequest({...base,operation:"write",write_operation:"update"}).workloads,["update"]);
 assert.throws(()=>buildRequest({...base,operation:"write",write_operation:"truncate"}),/Unsupported workload/);
});
test("live request rejects one engine and unsupported scale",()=>{
 assert.throws(()=>buildRequest({engines:["PostgreSQL"],scale_rows:1000000,operation:"select"}),/require PostgreSQL and MySQL/);
 assert.throws(()=>buildRequest({engines:["PostgreSQL","MySQL"],scale_rows:2000000,operation:"select"}),/1M, 3M or 5M/);
});
test("stable comparisons require three repetitions and sample CV at or below 10%",()=>{
 const rows=aggregateMeasurements([
  ...[10,11,9].map(duration_ms=>({engine:"postgresql",workload:"count",duration_ms,status:"completed"})),
  ...[12,11,13].map(duration_ms=>({engine:"mysql",workload:"count",duration_ms,status:"completed"})),
  ...[50,55,60].map(duration_ms=>({engine:"postgresql",workload:"sum",duration_ms,status:"completed"})),
  ...[25,26,900].map(duration_ms=>({engine:"mysql",workload:"sum",duration_ms,status:"completed"})),
  {engine:"mysql",workload:"sum",duration_ms:"9000",status:"failed"}]);
 const count=rows.filter(x=>x.workload==="count"),sum=rows.filter(x=>x.workload==="sum");
 assert.equal(count.find(x=>x.engine==="postgresql").mean_ms,10);
 assert.equal(count.find(x=>x.engine==="postgresql").rank,1);
 assert.equal(count.find(x=>x.engine==="postgresql").median_ms,10);
 assert.ok(count.find(x=>x.engine==="postgresql").cv_pct<=10);
 assert.equal(sum.find(x=>x.engine==="mysql").rank,null);
 assert.equal(sum.find(x=>x.engine==="mysql").relative_to_fastest,null);
 assert.equal(sum.find(x=>x.engine==="mysql").comparison_status,"Withheld: CV > 10%");
 assert.equal(sum.find(x=>x.engine==="mysql").repetitions,3);
});
test("single successful engine is not presented as a comparative winner",()=>{
 const rows=aggregateMeasurements([{engine:"postgresql",workload:"join",duration_ms:"20",status:"completed"},{engine:"mysql",workload:"join",duration_ms:"0",status:"completed"}]);
 assert.equal(rows.length,1);assert.equal(rows[0].rank,null);assert.equal(rows[0].relative_to_fastest,null);assert.equal(rows[0].comparison_status,"Withheld: incomplete engine pair");
});
test("CSV escapes embedded quotes and preserves empirical provenance",()=>{
 const csv=csvForResults({result_type:"empirical_client_observation",job_id:"job-1",measurements:[{engine:"postgresql",workload:"select",note:'quoted "value"',duration_ms:"1.2"}]});
 assert.match(csv,/empirical_client_observation/);assert.match(csv,/"quoted ""value"""/);assert.match(csv,/job-1/);
});
