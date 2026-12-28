import "./styles.css";
import { api, auth } from "@appdeploy/client";

type Status = {
  run_id?: string; request_id?: string; status: string; run_url?: string; message?: string;
  progress?: {completed_steps?:number;total_steps?:number;active_step?:string};
};
type Workload = {
  engine:string; workload:string; repetitions_ms:number[]; mean_ms:number; median_ms:number;
  sample_stdev_ms:number; coefficient_of_variation_pct:number;
  result_validation:Array<{passed:boolean;repetition:number}>;
};
type EmpiricalRun = {
  workflow_run_id:string; workflow_run_number:string; source_revision:string; run_url:string;
  scale_rows:number; claim_boundary:string;
  method:{repetitions:number;warmups:number;timing_boundary:string;schema:string;memory_scope:string};
  engines:Record<string,{version:string;batch_memory:{peak_usage_bytes:number;scope:string}}>;
  workload_summary:Record<string,Record<string,Workload>>;
};
type ResultResponse = {result_type:string;run_id:string;run_url:string;result:EmpiricalRun};

const WORKLOADS = ["select","join","count","sum","insert","update"];
const ENGINE_NAMES:Record<string,string> = {postgresql:"PostgreSQL",mysql:"MySQL"};
const WORKLOAD_NAMES:Record<string,string> = {select:"Simple SELECT",join:"SELECT + JOIN",count:"COUNT",sum:"SUM",insert:"INSERT",update:"UPDATE"};
const app = document.querySelector<HTMLDivElement>("#app");
if (!app) throw new Error("Application root not found.");

app.innerHTML = `
<div class="shell">
  <header class="topbar">
    <a class="brand" href="https://github.com/adithyahhegde/DBMS-Presentation" target="_blank" rel="noreferrer"><span class="brand-mark">DB</span>DB Performance Lab</a>
    <div class="account"><span id="account-state">Restoring sign-in…</span><button id="sign-out" class="text-button" hidden>Sign out</button></div>
  </header>
  <section class="hero">
    <p class="eyebrow">Research companion · Real database execution</p>
    <h1>Run the benchmark.<br><em>Inspect real measurements.</em></h1>
    <p class="intro">Start a controlled PostgreSQL/MySQL benchmark on GitHub-hosted infrastructure. Real database servers are provisioned for every run; no local installation or database credentials are required.</p>
    <div class="links"><a href="https://adithyahhegde.github.io/DBMS-Presentation/" target="_blank" rel="noreferrer">Open research dashboard ↗</a><a href="https://github.com/adithyahhegde/DBMS-Presentation/actions" target="_blank" rel="noreferrer">View GitHub Actions ↗</a></div>
  </section>
  <section id="signed-out" class="panel sign-in" hidden>
    <div><p class="section-label">Access required</p><h2>Sign in to start a real run</h2><p class="muted">Signing in protects the benchmark trigger. The research dashboard remains public.</p></div>
    <button id="sign-in" class="primary">Sign in to continue <span>↗</span></button>
  </section>
  <main id="console" hidden>
    <section class="panel">
      <div class="heading"><div><p class="section-label">01 / Controlled benchmark</p><h2>Paired database execution</h2><p class="muted">A complete paired run executes all six SQL statements against actual database servers.</p></div><span class="tag">1M rows · Fixed protocol</span></div>
      <div class="protocol">
        <div><span>Database engines</span><strong>PostgreSQL 17 + MySQL 8.4</strong></div>
        <div><span>Dataset</span><strong>1,000,000 sales_order rows</strong></div>
        <div><span>Workloads</span><strong>SELECT · JOIN · COUNT · SUM · INSERT · UPDATE</strong></div>
        <div><span>Repetitions</span><strong>1 warm-up + 3 measured / statement</strong></div>
      </div>
      <div class="actions"><button id="start-run" class="primary">Start real benchmark <span>↗</span></button><p class="muted">Only predefined SQL is executed. 3M remains separately gated; 5M is disabled.</p></div>
      <div id="error-message" class="error" role="alert" hidden></div>
    </section>
    <section class="panel" aria-live="polite">
      <div class="heading"><div><p class="section-label">02 / Run status</p><h2 id="status-title">No active benchmark</h2><p id="status-description" class="muted">Start a run to see its execution state and current workflow step.</p></div><span id="status-pill" class="pill">IDLE</span></div>
      <div class="track"><div id="progress-fill"></div></div>
      <div class="progress-meta"><span id="progress-step">Waiting for a benchmark request</span><span id="progress-count">—</span></div>
      <div class="run-footer"><a id="workflow-link" href="https://github.com/adithyahhegde/DBMS-Presentation/actions" target="_blank" rel="noreferrer">Open workflow run ↗</a><span id="run-id">No run ID</span></div>
    </section>
    <section id="results-panel" class="panel" hidden>
      <div class="heading results-head"><div><p class="section-label">03 / Validated empirical results</p><h2>Observed SQL timings</h2><p class="muted">Raw repetitions, summary statistics and validation evidence from this run.</p></div><button id="export-results" class="secondary">Export raw timings CSV ↓</button></div>
      <p id="result-note" class="muted"></p>
      <div class="table-scroll"><table><thead><tr><th>SQL statement</th><th>Engine</th><th>Mean ± SD</th><th>Median</th><th>CV</th><th>Comparison</th><th>Validation</th></tr></thead><tbody id="result-rows"></tbody></table></div>
      <div id="resource-cards" class="resources"></div>
      <div class="provenance"><div><span>PostgreSQL</span><strong id="pg-version">—</strong></div><div><span>MySQL</span><strong id="mysql-version">—</strong></div><div><span>Validation</span><strong id="validation-count">—</strong></div><div><span>Source revision</span><strong id="source-revision">—</strong></div></div>
      <p id="claim-boundary" class="claim"></p>
    </section>
  </main>
  <section class="method">
    <div><p class="section-label">Measurement boundary</p><h3>Client-observed timing</h3><p>SELECT/JOIN include full result fetching; COUNT/SUM include scalar fetch; INSERT/UPDATE include commit. These are not pure server execution times.</p></div>
    <div><p class="section-label">Resource scope</p><h3>Memory is batch-level</h3><p>Peak container memory covers the entire engine batch, including preparation and warm-ups. It is not attributed to individual SQL statements.</p></div>
  </section>
  <section class="continue"><div><p class="section-label">Continue the study</p><h2>Research dashboard &amp; recorded sessions</h2><p class="muted">The original dashboard retains the illustrative model and validated multi-session catalogue. Successful 1M runs publish there automatically.</p></div><a class="secondary" href="https://adithyahhegde.github.io/DBMS-Presentation/" target="_blank" rel="noreferrer">Open research dashboard ↗</a></section>
  <footer>DB PERFORMANCE LAB · FOCUSED PARTIAL REPLICATION · GITHUB-HOSTED POSTGRESQL 17 / MYSQL 8.4</footer>
</div>`;

function el<T extends HTMLElement>(id:string):T {
  const node = document.getElementById(id);
  if (!node) throw new Error("Missing UI element: " + id);
  return node as T;
}
const account = el<HTMLSpanElement>("account-state");
const signInPanel = el<HTMLElement>("signed-out");
const consolePanel = el<HTMLElement>("console");
const signInButton = el<HTMLButtonElement>("sign-in");
const signOutButton = el<HTMLButtonElement>("sign-out");
const startButton = el<HTMLButtonElement>("start-run");
const errorBox = el<HTMLDivElement>("error-message");
const resultsPanel = el<HTMLElement>("results-panel");
const exportButton = el<HTMLButtonElement>("export-results");
let authenticated = false;
let watching = false;
let lastResult:ResultResponse|null = null;
let generation = 0;
const pause = (ms:number) => new Promise(resolve => setTimeout(resolve,ms));

function showError(message:string) { errorBox.textContent = message; errorBox.hidden = false; }
function clearError() { errorBox.textContent = ""; errorBox.hidden = true; }
function setStatus(status:string,title:string,description:string,step:string,done=0,total=0,runId?:string,runUrl?:string) {
  el<HTMLHeadingElement>("status-title").textContent = title;
  el<HTMLParagraphElement>("status-description").textContent = description;
  const pill = el<HTMLSpanElement>("status-pill");
  pill.textContent = status.replaceAll("_"," ").toUpperCase();
  pill.className = "pill " + (status==="completed"?"success":status==="failed"||status==="cancelled"?"failed":status==="in_progress"?"running":status==="queued"||status==="dispatching"?"queued":"");
  const count = Math.max(0,total);
  el<HTMLDivElement>("progress-fill").style.width = count ? (Math.min(Math.max(0,done),count)/count*100).toFixed(1)+"%" : status==="completed"?"100%":"0%";
  el<HTMLSpanElement>("progress-step").textContent = step;
  el<HTMLSpanElement>("progress-count").textContent = count ? Math.min(done,count)+" / "+count+" workflow steps complete" : "Step progress not available";
  el<HTMLAnchorElement>("workflow-link").href = runUrl || "https://github.com/adithyahhegde/DBMS-Presentation/actions";
  el<HTMLSpanElement>("run-id").textContent = runId ? "Run #"+runId : "No run ID resolved yet";
}
function escapeHtml(value:unknown):string {
  const map:Record<string,string> = {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"};
  return String(value??"").replace(/[&<>"']/g,char=>map[char]||char);
}
function renderResults(response:ResultResponse) {
  const run = response.result;
  const records:Array<{workload:string;engine:string;mean:number;median:number;sd:number;cv:number;reps:number[];valid:boolean;comparison:string}> = [];
  let checks=0,passed=0;
  for (const workload of WORKLOADS) {
    const pg = run.workload_summary.postgresql?.[workload];
    const my = run.workload_summary.mysql?.[workload];
    const pair = [pg,my].filter((item):item is Workload => !!item);
    const comparable = pair.length===2 && pair.every(item=>item.repetitions_ms.length===3 && item.coefficient_of_variation_pct<=10);
    const winner = comparable && pg && my ? (pg.mean_ms<=my.mean_ms?"postgresql":"mysql") : null;
    for (const item of pair) {
      const validation = item.result_validation || [];
      const valid = validation.length===3 && validation.every(item=>item.passed===true);
      checks += validation.length;
      passed += validation.filter(item=>item.passed===true).length;
      records.push({
        workload,engine:item.engine,mean:item.mean_ms,median:item.median_ms,sd:item.sample_stdev_ms,
        cv:item.coefficient_of_variation_pct,reps:item.repetitions_ms,valid,
        comparison:!comparable?"Withheld · CV / repetitions":item.engine===winner?"Lower observed mean":"Higher observed mean"
      });
    }
  }
  el<HTMLParagraphElement>("result-note").textContent = "Run #"+run.workflow_run_number+" · "+(run.scale_rows/1000000)+"M rows · three measured repetitions after one untimed warm-up. Engine pairs are compared only when each has three repetitions and CV ≤10%.";
  el<HTMLTableSectionElement>("result-rows").innerHTML = records.map(row=>`
    <tr><td>${escapeHtml(WORKLOAD_NAMES[row.workload])}</td><td>${escapeHtml(ENGINE_NAMES[row.engine])}</td>
      <td class="num">${row.mean.toFixed(3)} ± ${row.sd.toFixed(3)} ms</td><td class="num">${row.median.toFixed(3)} ms</td>
      <td class="num">${row.cv.toFixed(2)}%</td><td>${escapeHtml(row.comparison)}</td>
      <td><span class="validation ${row.valid?"pass":"fail"}">${row.valid?"Passed":"Review"}</span><small> ${row.reps.length}/3 reps</small></td></tr>
    <tr class="raw"><td></td><td colspan="6">Raw timings: ${row.reps.map(value=>value.toFixed(3)+" ms").join(" · ")}</td></tr>
  `).join("");
  el<HTMLDivElement>("resource-cards").innerHTML = ["postgresql","mysql"].map(engine=>{
    const memory = run.engines[engine]?.batch_memory;
    const value = memory ? (memory.peak_usage_bytes/1048576).toFixed(1)+" MiB" : "Not measured";
    return `<div class="resource-card"><span>${ENGINE_NAMES[engine]} · peak batch memory</span><strong>${value}</strong><small>Entire engine batch, including preparation and warm-ups; not per-query memory.</small></div>`;
  }).join("");
  el<HTMLSpanElement>("pg-version").textContent = run.engines.postgresql?.version || "—";
  el<HTMLSpanElement>("mysql-version").textContent = run.engines.mysql?.version || "—";
  el<HTMLSpanElement>("validation-count").textContent = passed+" / "+checks+" checks passed";
  el<HTMLSpanElement>("source-revision").textContent = run.source_revision.slice(0,12);
  el<HTMLParagraphElement>("claim-boundary").textContent = run.claim_boundary+" Schema: "+run.method.schema+". Timing: "+run.method.timing_boundary+".";
  resultsPanel.hidden = false;
  lastResult = response;
}
function exportCsv() {
  if (!lastResult) return;
  const run=lastResult.result;
  const columns=["result_type","workflow_run_id","scale_rows","engine","engine_version","workload","repetition","duration_ms","validation_passed"];
  const rows:string[][]=[];
  for(const engine of ["postgresql","mysql"]) for(const workload of WORKLOADS) {
    const item=run.workload_summary[engine]?.[workload];
    if(!item) continue;
    item.repetitions_ms.forEach((duration,index)=>rows.push([
      "empirical_client_observation",run.workflow_run_id,String(run.scale_rows),engine,
      run.engines[engine]?.version||"",workload,String(index+1),String(duration),
      String(item.result_validation?.[index]?.passed===true)
    ]));
  }
  const quote=(value:string)=>'"'+value.replaceAll('"','""')+'"';
  const csv=[columns,...rows].map(row=>row.map(quote).join(",")).join("\r\n");
  const blob=new Blob(["\uFEFF"+csv],{type:"text/csv;charset=utf-8"});
  const url=URL.createObjectURL(blob);
  const anchor=document.createElement("a");
  anchor.href=url;anchor.download="db-performance-lab-run-"+run.workflow_run_id+"-raw.csv";
  document.body.append(anchor);anchor.click();anchor.remove();URL.revokeObjectURL(url);
}
async function loadResult(runId:string) {
  let failure:unknown=null;
  for(let attempt=0;attempt<5;attempt++) {
    try {
      const {data}=await api.get("/api/benchmarks/"+encodeURIComponent(runId)+"/results");
      renderResults(data as ResultResponse);return;
    } catch(error) {
      failure=error;
      if(attempt<4) await pause(2500);
    }
  }
  throw failure instanceof Error ? failure : new Error("Validated results are not available yet. Refresh to retry.");
}
async function monitor(requestGeneration:number,initialRunId?:string) {
  if(watching) return;
  watching=true;
  try {
    let runId=initialRunId||"";
    for(let attempt=0;attempt<600 && requestGeneration===generation;attempt++) {
      if(!runId) {
        const {data}=await api.get("/api/benchmarks/active");
        const latest=data as Status;
        if(latest.run_id) runId=latest.run_id;
        else {
          setStatus(latest.status,latest.status==="failed"?"Benchmark dispatch failed":"Request sent to GitHub Actions",
            latest.message||"Resolving the workflow run ID.","Waiting for GitHub Actions to register this request.");
          await pause(3500);continue;
        }
      }
      const {data}=await api.get("/api/benchmarks/"+encodeURIComponent(runId));
      const state=data as Status;
      const p=state.progress||{};
      const title=state.status==="queued"?"Benchmark queued":state.status==="in_progress"?"Real database benchmark running":state.status==="completed"?"Benchmark completed successfully":"Benchmark did not complete successfully";
      const detail=state.status==="queued"?"The hosted runner is waiting to start the paired database job.":state.status==="in_progress"?"Database containers and SQL statements are executing on the hosted runner.":state.status==="completed"?"The validated result has been published to the recorded-results catalogue.":"Open the workflow log to inspect the failure. No unvalidated results are shown.";
      setStatus(state.status,title,detail,p.active_step||"Waiting for the next workflow step.",p.completed_steps||0,p.total_steps||0,runId,state.run_url);
      if(state.status==="completed") {
        try { await loadResult(runId);el<HTMLHeadingElement>("status-title").textContent="Results are ready"; }
        catch(error) { showError(error instanceof Error?error.message:"Published results could not be loaded."); }
        break;
      }
      if(state.status==="failed"||state.status==="cancelled") break;
      await pause(5000);
    }
  } catch(error) {
    showError(error instanceof Error?error.message:"Benchmark status could not be refreshed.");
  } finally {
    watching=false;startButton.disabled=false;startButton.innerHTML='Start real benchmark <span>↗</span>';
  }
}
async function restoreRun() {
  try {
    const {data}=await api.get("/api/benchmarks/active");
    const latest=data as Status;
    if(!latest.status||latest.status==="idle") return;
    if(latest.status==="completed"&&latest.run_id) {
      setStatus("completed","Latest benchmark completed","The latest successful run is available below.","Validated empirical result loaded.",1,1,latest.run_id,latest.run_url);
      try { await loadResult(latest.run_id); } catch(error) { showError(error instanceof Error?error.message:"The published result could not be loaded."); }
      return;
    }
    if(latest.status==="failed") {
      setStatus("failed","Latest benchmark failed",latest.message||"Open Actions to inspect the workflow.","No validated result was published.",0,0,latest.run_id,latest.run_url);
      return;
    }
    generation++;startButton.disabled=true;startButton.textContent="Resume active benchmark…";
    setStatus(latest.status,"Resuming active benchmark","Reconnected to the latest workflow run.","Checking GitHub Actions status.",0,0,latest.run_id,latest.run_url);
    void monitor(generation,latest.run_id);
  } catch(error) {
    showError(error instanceof Error?error.message:"Could not restore the active benchmark.");
  }
}
async function startBenchmark() {
  clearError();
  if(!authenticated) { showError("Sign in before starting a real database benchmark.");return; }
  startButton.disabled=true;startButton.textContent="Submitting benchmark…";
  resultsPanel.hidden=true;lastResult=null;generation++;
  const mine=generation;
  setStatus("dispatching","Submitting paired benchmark","Requesting a new GitHub-hosted database run.","Waiting for GitHub Actions to accept the request.");
  try {
    const {data}=await api.post("/api/benchmarks",{scale_rows:1000000});
    void monitor(mine,(data as Status).run_id);
  } catch(error) {
    showError(error instanceof Error?error.message:"The benchmark request was rejected.");
    startButton.disabled=false;startButton.innerHTML='Start real benchmark <span>↗</span>';
    const current=await api.get("/api/benchmarks/active").catch(()=>null);
    if(current?.data?.run_id) { generation++;startButton.disabled=true;void monitor(generation,String(current.data.run_id)); }
  }
}
async function boot() {
  try {
    const user=await auth.getUser();
    authenticated=!!user;
    account.textContent=user?"Signed in":"Sign in required";
    signInPanel.hidden=authenticated;consolePanel.hidden=!authenticated;signOutButton.hidden=!authenticated;
    if(authenticated) await restoreRun();
  } catch(error) {
    account.textContent="Sign-in unavailable";
    showError(error instanceof Error?error.message:"Could not restore sign-in. Refresh and try again.");
  }
}
signInButton.addEventListener("click",async()=>{
  signInButton.disabled=true;
  try { await auth.signInWithRedirect(); }
  catch(error) { showError(error instanceof Error?error.message:"Sign-in could not start. Try again.");signInButton.disabled=false; }
});
signOutButton.addEventListener("click",async()=>{await auth.signOut();window.location.reload();});
startButton.addEventListener("click",()=>void startBenchmark());
exportButton.addEventListener("click",exportCsv);
void boot();
