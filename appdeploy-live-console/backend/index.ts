import { router, json, error, secrets, db } from "@appdeploy/sdk";

const REPOSITORY = "adithyahhegde/DBMS-Presentation";
const WORKFLOW = "benchmark-integration.yml";
const WORKFLOW_ID = 466785241;
const CATALOGUE_URL = "https://raw.githubusercontent.com/adithyahhegde/DBMS-Presentation/main/data/recorded-results.json";
const CONTROL_TABLE = "benchmark_control";
const CONTROL_ID = "global";
const FIXED_SCALE = 1000000;
const GLOBAL_COOLDOWN_MS = 5 * 60 * 1000;

type Control = {
  status: string;
  request_id: string | null;
  run_id: string | null;
  run_url: string | null;
  requested_at: string | null;
  error: string | null;
  updated_at: string | null;
};
type Run = {
  id: number;
  workflow_id: number;
  display_title?: string;
  status: string;
  conclusion: string | null;
  head_branch: string;
  html_url: string;
  created_at: string;
  updated_at: string;
};
type RunList = { workflow_runs: Run[] };
type Job = { name: string; status: string; conclusion: string | null; steps: Array<{name:string;status:string}> };
type JobList = { jobs: Job[] };
type Catalogue = { runs: Array<Record<string, unknown> & {workflow_run_id?:string}> };

function normalStatus(run: Run): string {
  if (run.status !== "completed") return run.status;
  return run.conclusion === "success" ? "completed" : "failed";
}
const ACTIVE_RUN_STATUSES = new Set(["dispatching","requested","waiting","pending","queued","in_progress"]);

function active(status: string): boolean {
  return ACTIVE_RUN_STATUSES.has(status);
}
async function token(): Promise<string> {
  try {
    const value = (await secrets.readSecret("GITHUB_ACTIONS_TOKEN")).trim();
    if (value.length < 20) throw new Error("invalid");
    return value;
  } catch {
    throw new Error("GitHub is not connected. Store a repository-scoped GITHUB_ACTIONS_TOKEN in AppDeploy secrets.");
  }
}
async function gh<T>(value: string, path: string, init: RequestInit = {}): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 8000);
  try {
    const response = await fetch("https://api.github.com" + path, {
      ...init,
      headers: {
        Accept: "application/vnd.github+json",
        Authorization: "Bearer " + value,
        "X-GitHub-Api-Version": "2022-11-28",
        ...(init.headers || {})
      },
      signal: controller.signal
    });
    if (!response.ok) {
      if (response.status === 401 || response.status === 403) {
        throw new Error("GitHub rejected the token. Grant Actions read and write access to this repository.");
      }
      if (response.status === 404) throw new Error("GitHub could not find the benchmark workflow or run.");
      throw new Error("GitHub API returned HTTP " + response.status + ".");
    }
    if (response.status === 204) return undefined as T;
    return await response.json() as T;
  } finally {
    clearTimeout(timer);
  }
}
async function control(): Promise<Control> {
  // Chosen-ID add is non-destructive; concurrent first calls cannot overwrite this singleton.
  await db.tx.add(CONTROL_TABLE, [{
    id: CONTROL_ID, status: "idle", request_id: null, run_id: null, run_url: null,
    requested_at: null, error: null, updated_at: new Date().toISOString()
  }]);
  const [saved] = await db.get<Control>(CONTROL_TABLE, [CONTROL_ID], {consistent:true});
  if (!saved) throw new Error("Benchmark control state could not be initialized.");
  return saved;
}
async function updateControl(match: Record<string, unknown>, record: Record<string, unknown>): Promise<boolean> {
  const [updated] = await db.tx.update(
    CONTROL_TABLE, [{id:CONTROL_ID, if:match, record}], {patch:true}
  );
  return updated;
}
async function runs(value: string): Promise<Run[]> {
  const result = await gh<RunList>(
    value,
    "/repos/" + REPOSITORY + "/actions/workflows/" + WORKFLOW + "/runs?branch=main&per_page=20"
  );
  return (result.workflow_runs || []).filter(
    run => run.workflow_id === WORKFLOW_ID && run.head_branch === "main"
  );
}
async function matchRequest(value: string, requestId: string): Promise<Run | null> {
  return (await runs(value)).find(
    run => String(run.display_title || "").includes(requestId)
  ) || null;
}
async function progress(value: string, run: Run) {
  const result = await gh<JobList>(
    value,
    "/repos/" + REPOSITORY + "/actions/runs/" + run.id + "/jobs?per_page=20"
  );
  const job = (result.jobs || []).find(item => item.name === "paired-engine-run");
  if (!job) return {completed_steps:0,total_steps:0,active_step:"Waiting for benchmark runner"};
  const steps = job.steps || [];
  const current = steps.find(step => step.status === "in_progress");
  return {
    completed_steps: steps.filter(step => step.status === "completed").length,
    total_steps: steps.length,
    active_step: current?.name || (job.status === "completed" ? "Benchmark job finished" : "Preparing benchmark runner")
  };
}
async function responseForRun(value: string, run: Run) {
  return {
    run_id:String(run.id), request_id:run.display_title || "", status:normalStatus(run),
    conclusion:run.conclusion, run_url:run.html_url, created_at:run.created_at,
    updated_at:run.updated_at, progress:await progress(value,run)
  };
}
async function saveRun(current: Control, run: Run) {
  await updateControl(
    {status:current.status,request_id:current.request_id},
    {
      status:normalStatus(run),run_id:String(run.id),run_url:run.html_url,
      updated_at:new Date().toISOString(),
      error:run.conclusion && run.conclusion !== "success" ? "GitHub Actions concluded: " + run.conclusion : null
    }
  );
}
async function currentResponse(current: Control) {
  if (!current.run_id) return {status:current.status,request_id:current.request_id,message:current.error};
  const value = await token();
  const run = await gh<Run>(value,"/repos/" + REPOSITORY + "/actions/runs/" + encodeURIComponent(current.run_id));
  if (run.workflow_id !== WORKFLOW_ID || run.head_branch !== "main") throw new Error("Stored run is not part of the approved benchmark workflow.");
  const status = normalStatus(run);
  if (status !== current.status) {
    await updateControl({run_id:current.run_id},{
      status,run_url:run.html_url,updated_at:new Date().toISOString(),
      error:status === "failed" ? "GitHub Actions concluded: " + run.conclusion : null
    });
  }
  return await responseForRun(value,run);
}
async function dispatch() {
  const value = await token();
  let saved = await control();

  if (active(saved.status)) {
    if (saved.run_id) {
      const existing = await gh<Run>(value,"/repos/" + REPOSITORY + "/actions/runs/" + encodeURIComponent(saved.run_id));
      if (active(existing.status)) return {...await responseForRun(value,existing),already_running:true};
      const settled = normalStatus(existing);
      await updateControl({run_id:saved.run_id},{
        status:settled,updated_at:new Date().toISOString(),
        error:settled === "completed" ? null : "GitHub Actions concluded: " + existing.conclusion
      });
      saved = {...saved,status:settled};
    } else if (saved.request_id) {
      const resolved = await matchRequest(value,saved.request_id);
      if (resolved) {
        await saveRun(saved,resolved);
        return {...await responseForRun(value,resolved),already_running:true};
      }
      const age = saved.requested_at ? Date.now() - Date.parse(saved.requested_at) : 0;
      if (age < 180000) return {status:"dispatching",request_id:saved.request_id,already_running:true};
      await updateControl({status:"dispatching",request_id:saved.request_id},{
        status:"failed",error:"GitHub run could not be resolved. Check Actions before retrying.",updated_at:new Date().toISOString()
      });
      saved = {...saved,status:"failed"};
    }
  }

  const other = (await runs(value)).find(run => active(run.status));
  if (other) {
    const requestId = "existing-" + other.id;
    const claimed = await updateControl(
      {status:saved.status,request_id:saved.request_id},
      {status:other.status,request_id:requestId,run_id:String(other.id),run_url:other.html_url,
       requested_at:other.created_at,error:null,updated_at:new Date().toISOString()}
    );
    if (!claimed) throw new Error("Another benchmark request was accepted. Refresh the active run status.");
    return {...await responseForRun(value,other),adopted_existing_run:true};
  }

  if (saved.requested_at) {
    const age = Date.now() - Date.parse(saved.requested_at);
    if (Number.isFinite(age) && age >= 0 && age < GLOBAL_COOLDOWN_MS) {
      const remaining = Math.ceil((GLOBAL_COOLDOWN_MS - age) / 1000);
      return {
        status:"cooldown",
        cooldown_remaining_seconds:remaining,
        message:"A benchmark was started recently. Please wait " + remaining + " seconds before starting another run."
      };
    }
  }

  const requestId = "dpl-" + crypto.randomUUID();
  const requestedAt = new Date().toISOString();
  const claimed = await updateControl(
    {status:saved.status,request_id:saved.request_id},
    {status:"dispatching",request_id:requestId,run_id:null,run_url:null,requested_at:requestedAt,
     error:null,updated_at:requestedAt}
  );
  if (!claimed) throw new Error("Another user started a benchmark at the same time. Refresh before retrying.");

  try {
    await gh<void>(
      value,
      "/repos/" + REPOSITORY + "/actions/workflows/" + WORKFLOW + "/dispatches",
      {
        method:"POST",
        body:JSON.stringify({
          ref:"main",
          inputs:{scale:"1000000",confirm_3m:"false",request_id:requestId}
        })
      }
    );
    return {status:"dispatching",request_id:requestId,scale_rows:FIXED_SCALE};
  } catch (failure) {
    const message = failure instanceof Error ? failure.message : "GitHub failed to dispatch the benchmark.";
    await updateControl({status:"dispatching",request_id:requestId},{
      status:"failed",error:message,updated_at:new Date().toISOString()
    });
    throw failure;
  }
}

export const handler = router({
  "GET /api/_healthcheck": [async () => json({service:"db-performance-lab-live-console",status:"ok"})],
  "POST /api/benchmarks": [
    async ({body}) => {
      const payload = (body || {}) as {scale_rows?:unknown};
      if (payload.scale_rows !== FIXED_SCALE) return error("Only the validated 1M-row benchmark is enabled.",400);
      try {
        const result = await dispatch();
        if (result.status === "cooldown") return json(result,429);
        return json(result,202);
      } catch (failure) {
        return error(failure instanceof Error ? failure.message : "The benchmark could not be started.",409);
      }
    }
  ],
  "GET /api/benchmarks/active": [
    async () => {
      try {
        const saved = await control();
        if (saved.status === "dispatching" && saved.request_id && !saved.run_id) {
          const value = await token();
          const run = await matchRequest(value,saved.request_id);
          if (run) {
            await saveRun(saved,run);
            return json(await responseForRun(value,run));
          }
          const age = saved.requested_at ? Date.now() - Date.parse(saved.requested_at) : 0;
          if (age > 180000) {
            await updateControl({status:"dispatching",request_id:saved.request_id},{
              status:"failed",error:"No matching GitHub Actions run appeared. Check token permissions and the workflow.",updated_at:new Date().toISOString()
            });
            return json({status:"failed",request_id:saved.request_id,message:"The run could not be resolved."});
          }
          return json({status:"dispatching",request_id:saved.request_id});
        }
        if (!saved.run_id) return json({status:saved.status,message:saved.error});
        return json(await currentResponse(saved));
      } catch (failure) {
        return error(failure instanceof Error ? failure.message : "Could not read the active benchmark.",502);
      }
    }
  ],
  "GET /api/benchmarks/:runId": [
    async ({params}) => {
      if (!/^[0-9]{6,}$/.test(params.runId)) return error("Invalid benchmark run ID.",400);
      try {
        const value = await token();
        const run = await gh<Run>(value,"/repos/" + REPOSITORY + "/actions/runs/" + encodeURIComponent(params.runId));
        if (run.workflow_id !== WORKFLOW_ID || run.head_branch !== "main") return error("Run not found in the approved benchmark workflow.",404);
        return json(await responseForRun(value,run));
      } catch (failure) {
        return error(failure instanceof Error ? failure.message : "Could not read the benchmark run.",502);
      }
    }
  ],
  "GET /api/benchmarks/:runId/results": [
    async ({params}) => {
      if (!/^[0-9]{6,}$/.test(params.runId)) return error("Invalid benchmark run ID.",400);
      try {
        const value = await token();
        const run = await gh<Run>(value,"/repos/" + REPOSITORY + "/actions/runs/" + encodeURIComponent(params.runId));
        if (run.workflow_id !== WORKFLOW_ID || run.head_branch !== "main") return error("Run not found in the approved benchmark workflow.",404);
        if (run.status !== "completed" || run.conclusion !== "success") {
          return error("Validated results are available only after the workflow completes successfully.",409);
        }
        const response = await fetch(CATALOGUE_URL);
        if (!response.ok) return error("The published results catalogue is temporarily unavailable.",502);
        const catalogue = await response.json() as Catalogue;
        const result = (catalogue.runs || []).find(item => item.workflow_run_id === String(run.id));
        if (!result) return error("The workflow succeeded, but its validated result has not reached the catalogue yet. Retry shortly.",409);
        return json({result_type:"empirical_client_observation",run_id:String(run.id),run_url:run.html_url,result});
      } catch (failure) {
        return error(failure instanceof Error ? failure.message : "Could not retrieve validated results.",502);
      }
    }
  ]
});
