"""Authenticated asynchronous API for the focused DB benchmark runner."""
from __future__ import annotations
import csv,hmac,importlib.util,json,os,re,sqlite3,subprocess,sys,uuid
from contextlib import contextmanager
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
from pathlib import Path
from typing import Literal
from fastapi import Depends,FastAPI,Header,HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel,ConfigDict,Field,field_validator

ENGINES=("postgresql","mysql")
WORKLOADS=("select","join","count","sum","insert","update")
SCALES=(1_000_000,3_000_000,5_000_000)
DEFAULT_MAX_SCALE_ROWS=1_000_000
MAX_ACTIVE_JOBS=1
MAX_SCALE_ROWS_ENV="DB_BENCHMARK_MAX_SCALE_ROWS"
def configured_max_scale_rows():
 raw=os.getenv(MAX_SCALE_ROWS_ENV,str(DEFAULT_MAX_SCALE_ROWS))
 try: value=int(raw)
 except (TypeError,ValueError): raise RuntimeError(f"{MAX_SCALE_ROWS_ENV} must be one of {SCALES}.") from None
 if value not in SCALES: raise RuntimeError(f"{MAX_SCALE_ROWS_ENV} must be one of {SCALES}.")
 return value
DATA_ENV={
 "postgresql":("DB_POSTGRESQL_HOST","DB_POSTGRESQL_PORT","DB_POSTGRESQL_NAME","DB_POSTGRESQL_USER","DB_POSTGRESQL_PASSWORD"),
 "mysql":("DB_MYSQL_HOST","DB_MYSQL_PORT","DB_MYSQL_NAME","DB_MYSQL_USER","DB_MYSQL_PASSWORD"),
}
class JobRequest(BaseModel):
 model_config=ConfigDict(extra="forbid")
 mode:Literal["live"]
 engines:list[Literal["postgresql","mysql"]]=Field(min_length=2,max_length=2)
 scale_rows:int
 workloads:list[Literal["select","join","count","sum","insert","update"]]=Field(min_length=1,max_length=6)
 repetitions:int=Field(default=3,ge=1,le=3)
 write_rows:int=Field(default=10000,ge=1,le=100000)
 @field_validator("engines")
 @classmethod
 def distinct_engines(cls,v):
  if len(set(v))!=len(v): raise ValueError("Select each database engine only once.")
  return v
 @field_validator("scale_rows")
 @classmethod
 def supported_scale(cls,v):
  if v not in SCALES: raise ValueError("scale_rows must be 1000000, 3000000 or 5000000.")
  maximum=configured_max_scale_rows()
  if v>maximum: raise ValueError(f"scale_rows exceeds this API's configured maximum of {maximum}; review capacity before raising DB_BENCHMARK_MAX_SCALE_ROWS.")
  return v
 @field_validator("workloads")
 @classmethod
 def distinct_workloads(cls,v):
  if len(set(v))!=len(v): raise ValueError("Select each workload only once.")
  return v

def utc_now(): return datetime.now(timezone.utc).isoformat()

@contextmanager
def connect_store(path):
 conn=sqlite3.connect(path,timeout=10);conn.row_factory=sqlite3.Row
 try:
  conn.execute("PRAGMA busy_timeout=10000")
  yield conn
  conn.commit()
 except Exception:
  conn.rollback();raise
 finally: conn.close()

def initialise_store(path):
 path.parent.mkdir(parents=True,exist_ok=True)
 with connect_store(path) as conn:
  conn.execute("PRAGMA journal_mode=WAL")
  conn.execute("""CREATE TABLE IF NOT EXISTS jobs(
   job_id TEXT PRIMARY KEY,status TEXT NOT NULL,payload_json TEXT NOT NULL,
   created_at TEXT NOT NULL,updated_at TEXT NOT NULL,progress_json TEXT NOT NULL,
   results_json TEXT,error TEXT)""")

def recover_interrupted_jobs(path):
 message="Service restarted before this in-process job completed. Verify database state before resubmitting."
 with connect_store(path) as conn:
  cursor=conn.execute("UPDATE jobs SET status='failed',error=?,updated_at=? WHERE status IN ('queued','running')",(message,utc_now()))
  return cursor.rowcount

def engine_status(engine):
 try: driver=importlib.util.find_spec("psycopg" if engine=="postgresql" else "mysql.connector") is not None
 except (ImportError,ModuleNotFoundError,ValueError): driver=False
 names=DATA_ENV[engine];configured=all(os.getenv(n) for n in names[2:])
 return {"engine":engine,"driver_available":driver,"credentials_configured":configured,
         "available_for_submission":driver and configured,
         "note":"Configuration probe only; database connectivity is checked when a job runs."}

def prefixed_environment(engine):
 result=os.environ.copy()
 for names in DATA_ENV.values():
  for name in names: result.pop(name,None)
 for name in ("DB_HOST","DB_PORT","DB_NAME","DB_USER","DB_PASSWORD","DB_BENCHMARK_API_TOKEN","DASHBOARD_ORIGINS"):
  result.pop(name,None)
 host,port,name,user,password=DATA_ENV[engine]
 values={"DB_HOST":os.getenv(host) or "127.0.0.1","DB_PORT":os.getenv(port) or ("5432" if engine=="postgresql" else "3306"),
         "DB_NAME":os.environ[name],"DB_USER":os.environ[user],"DB_PASSWORD":os.environ[password]}
 result.update(values)
 return result

def safe_error(message):
 cleaned=str(message)
 for names in DATA_ENV.values():
  for name in names:
   secret=os.getenv(name)
   if secret: cleaned=cleaned.replace(secret,"[REDACTED]")
 cleaned=re.sub(r"(?i)(password|passwd|token|secret)(\s*[=:]\s*)[^\s,;]+",r"\1\2[REDACTED]",cleaned)
 return cleaned[-1000:]

def run_engine(engine,payload,job_dir,timeout_seconds):
 output=job_dir/(engine+".csv")
 command=[sys.executable,"-m","benchmark.runner","--engine",engine,"--scale",str(payload["scale_rows"]),
          "--workloads",*payload["workloads"],"--repetitions",str(payload["repetitions"]),
          "--write-rows",str(payload["write_rows"]),"--output",str(output)]
 try:
  child_env=prefixed_environment(engine)
  child_env["BENCHMARK_PROGRESS_FILE"]=str(job_dir/(engine+".progress.json"))
  completed=subprocess.run(command,cwd=Path(__file__).resolve().parents[1],env=child_env,
                            capture_output=True,text=True,timeout=timeout_seconds,check=False)
 except subprocess.TimeoutExpired:
  raise RuntimeError(f"{engine} benchmark exceeded the configured {timeout_seconds}-second timeout.") from None
 if completed.returncode:
  detail=completed.stderr or completed.stdout or "Benchmark process failed."
  raise RuntimeError(safe_error(f"{engine} benchmark failed (exit {completed.returncode}): {detail}"))
 metadata_path=output.with_suffix(".metadata.json")
 if not output.is_file() or not metadata_path.is_file(): raise RuntimeError(f"{engine} completed without producing both result files.")
 with output.open(newline="",encoding="utf-8") as handle: measurements=list(csv.DictReader(handle))
 return measurements,json.loads(metadata_path.read_text(encoding="utf-8"))

def execute_job(job_id,payload,db_path,data_dir,timeout_seconds):
 combined={"result_type":"empirical_client_observation","job_id":job_id,"engines":[],"measurements":[]}
 failures=[];progress={"completed_engines":0,"engine_count":len(payload["engines"]),"engine":None}
 try:
  job_dir=data_dir/"jobs"/job_id;job_dir.mkdir(parents=True,exist_ok=True)
  for index,engine in enumerate(payload["engines"],start=1):
   progress={"engine":engine,"engine_index":index,"engine_count":len(payload["engines"]),"completed_engines":index-1}
   with connect_store(db_path) as conn:
    conn.execute("UPDATE jobs SET status='running',progress_json=?,updated_at=? WHERE job_id=?",(json.dumps(progress),utc_now(),job_id))
   try:
    measurements,metadata=run_engine(engine,payload,job_dir,timeout_seconds)
    combined["engines"].append(metadata);combined["measurements"].extend(measurements)
   except Exception as exc: failures.append(safe_error(f"{engine}: {exc}"))
 except Exception as exc: failures.append(safe_error(f"Benchmark worker failed before completion: {exc}"))
 status="completed" if not failures else ("partial" if combined["measurements"] else "failed")
 progress={"completed_engines":len(combined["engines"]),"engine_count":len(payload["engines"]),"engine":None}
 with connect_store(db_path) as conn:
  conn.execute("UPDATE jobs SET status=?,progress_json=?,results_json=?,error=?,updated_at=? WHERE job_id=?",
   (status,json.dumps(progress),json.dumps(combined),"\n".join(failures) or None,utc_now(),job_id))

def create_app(data_dir=None,token=None,executor=None):
 root=Path(data_dir or os.getenv("DB_BENCHMARK_DATA_DIR","./benchmark-data")).resolve()
 store=root/"jobs.sqlite3";initialise_store(store);recovered=recover_interrupted_jobs(store)
 api_token=token if token is not None else os.getenv("DB_BENCHMARK_API_TOKEN","")
 pool=executor or ThreadPoolExecutor(max_workers=1,thread_name_prefix="db-benchmark")
 timeout=int(os.getenv("DB_BENCHMARK_JOB_TIMEOUT_SECONDS","7200"))
 max_scale_rows=configured_max_scale_rows()
 app=FastAPI(title="DB Performance Lab API",version="0.2.0")
 origins=[x.strip() for x in os.getenv("DASHBOARD_ORIGINS","").split(",") if x.strip()]
 if origins: app.add_middleware(CORSMiddleware,allow_origins=origins,allow_methods=["GET","POST"],allow_headers=["Authorization","Content-Type"])
 def require_token(authorization:str|None=Header(default=None)):
  if not api_token: raise HTTPException(status_code=503,detail="Live benchmark submissions are disabled: API token is not configured.")
  supplied=authorization.removeprefix("Bearer ").strip() if authorization else ""
  if not hmac.compare_digest(supplied,api_token): raise HTTPException(status_code=401,detail="Valid bearer token required.")
  return True
 @app.get("/api/v1/health")
 def health(): return {"status":"ok","service":"db-performance-lab-api","version":app.version,
                       "max_scale_rows":app.state.max_scale_rows,"max_active_jobs":MAX_ACTIVE_JOBS,"scale_limit_source":MAX_SCALE_ROWS_ENV}
 @app.get("/api/v1/engines")
 def engines(): return {"engines":[engine_status(e) for e in ENGINES]}
 @app.post("/api/v1/benchmark-jobs",status_code=202)
 def submit_job(request:JobRequest,_auth:bool=Depends(require_token)):
  states={x["engine"]:x for x in (engine_status(e) for e in request.engines)}
  unavailable=[n for n,s in states.items() if not s["available_for_submission"]]
  if unavailable: raise HTTPException(status_code=409,detail={"message":"Selected engine is not configured on this service.","unavailable_engines":unavailable,"engine_status":list(states.values())})
  job_id=str(uuid.uuid4());payload=request.model_dump();now=utc_now()
  with connect_store(store) as conn:
   # Serialize admission checks so concurrent requests cannot both pass the
   # single-worker limit before either queued job is committed.
   conn.execute("BEGIN IMMEDIATE")
   active=conn.execute("SELECT COUNT(*) FROM jobs WHERE status IN ('queued','running')").fetchone()[0]
   if active>=MAX_ACTIVE_JOBS:
    raise HTTPException(status_code=429,detail="A benchmark job is already queued or running. Wait for it to finish before submitting another.")
   conn.execute("INSERT INTO jobs(job_id,status,payload_json,created_at,updated_at,progress_json) VALUES(?,?,?,?,?,?)",
    (job_id,"queued",json.dumps(payload),now,now,json.dumps({"completed_engines":0,"engine_count":len(request.engines)})))
  try: pool.submit(execute_job,job_id,payload,store,root,timeout)
  except Exception as exc:
   with connect_store(store) as conn: conn.execute("UPDATE jobs SET status='failed',error=?,updated_at=? WHERE job_id=?",(safe_error(f"Could not queue benchmark job: {exc}"),utc_now(),job_id))
   raise HTTPException(status_code=503,detail="Benchmark worker is unavailable; the job was marked failed.") from None
  return {"job_id":job_id,"status":"queued","created_at":now,"status_url":f"/api/v1/benchmark-jobs/{job_id}"}
 @app.get("/api/v1/benchmark-jobs/{job_id}")
 def job_status(job_id:str,_auth:bool=Depends(require_token)):
  with connect_store(store) as conn: row=conn.execute("SELECT * FROM jobs WHERE job_id=?",(job_id,)).fetchone()
  if row is None: raise HTTPException(status_code=404,detail="Benchmark job not found.")
  progress=json.loads(row["progress_json"])
  if row["status"]=="running" and progress.get("engine"):
   progress_file=root/"jobs"/job_id/(progress["engine"]+".progress.json")
   try:
    live=json.loads(progress_file.read_text(encoding="utf-8"))
    if live.get("engine")==progress.get("engine"):
     progress.update(live)
   except (OSError,ValueError,TypeError):
    pass
  return {"job_id":row["job_id"],"status":row["status"],"created_at":row["created_at"],"updated_at":row["updated_at"],"progress":progress,"error":row["error"]}
 @app.get("/api/v1/benchmark-jobs/{job_id}/results")
 def job_results(job_id:str,_auth:bool=Depends(require_token)):
  with connect_store(store) as conn: row=conn.execute("SELECT status,results_json,error FROM jobs WHERE job_id=?",(job_id,)).fetchone()
  if row is None: raise HTTPException(status_code=404,detail="Benchmark job not found.")
  if row["status"] not in ("completed","partial","failed"): raise HTTPException(status_code=409,detail="Benchmark results are not ready.")
  result=json.loads(row["results_json"] or "{}");result["status"]=row["status"];result["error"]=row["error"];return result
 app.state.store_path=store;app.state.executor=pool;app.state.recovered_jobs=recovered
 app.state.max_scale_rows=max_scale_rows
 return app
app=create_app()
