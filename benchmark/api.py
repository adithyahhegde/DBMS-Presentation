"""Authenticated asynchronous API for the focused DB benchmark runner."""
from __future__ import annotations
import csv, hmac, importlib.util, json, os, sqlite3, subprocess, sys, uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field, field_validator

ENGINES=("postgresql","mysql")
WORKLOADS=("select","join","count","sum","insert","update")
SCALES=(1_000_000,3_000_000,5_000_000)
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
 def distinct_engines(cls,value):
  if len(set(value))!=len(value): raise ValueError("Select each database engine only once.")
  return value
 @field_validator("scale_rows")
 @classmethod
 def supported_scale(cls,value):
  if value not in SCALES: raise ValueError("scale_rows must be 1000000, 3000000 or 5000000.")
  return value
 @field_validator("workloads")
 @classmethod
 def distinct_workloads(cls,value):
  if len(set(value))!=len(value): raise ValueError("Select each workload only once.")
  return value

def utc_now(): return datetime.now(timezone.utc).isoformat()
def connect_store(path):
 conn=sqlite3.connect(path,timeout=10); conn.row_factory=sqlite3.Row; return conn
def initialise_store(path):
 path.parent.mkdir(parents=True,exist_ok=True)
 with connect_store(path) as conn:
  conn.execute("""CREATE TABLE IF NOT EXISTS jobs(
   job_id TEXT PRIMARY KEY,status TEXT NOT NULL,payload_json TEXT NOT NULL,
   created_at TEXT NOT NULL,updated_at TEXT NOT NULL,progress_json TEXT NOT NULL,
   results_json TEXT,error TEXT)""")

def engine_status(engine):
 try:
  driver=importlib.util.find_spec("psycopg" if engine=="postgresql" else "mysql.connector") is not None
 except (ImportError,ModuleNotFoundError,ValueError):
  driver=False
 names=DATA_ENV[engine]; configured=all(os.getenv(name) for name in names[2:])
 return {"engine":engine,"driver_available":driver,"credentials_configured":configured,
         "available_for_submission":driver and configured,
         "note":"Configuration probe only; database connectivity is checked when a job runs."}

def prefixed_environment(engine):
 result=os.environ.copy()
 keys=("DB_HOST","DB_PORT","DB_NAME","DB_USER","DB_PASSWORD")
 for key,source in zip(keys,DATA_ENV[engine]):
  if os.getenv(source): result[key]=os.environ[source]
  elif key in ("DB_HOST","DB_PORT"): result.pop(key,None)
 return result

def run_engine(engine,payload,job_dir,timeout_seconds):
 output=job_dir/(engine+".csv")
 command=[sys.executable,"-m","benchmark.runner","--engine",engine,"--scale",str(payload["scale_rows"]),
          "--workloads",*payload["workloads"],"--repetitions",str(payload["repetitions"]),
          "--write-rows",str(payload["write_rows"]),"--output",str(output)]
 completed=subprocess.run(command,cwd=Path(__file__).resolve().parents[1],env=prefixed_environment(engine),
                           capture_output=True,text=True,timeout=timeout_seconds,check=False)
 if completed.returncode!=0:
  detail=(completed.stderr or completed.stdout or "Benchmark process failed.")[-1200:]
  raise RuntimeError(f"{engine} benchmark failed (exit {completed.returncode}): {detail}")
 metadata_path=output.with_suffix(".metadata.json")
 if not output.is_file() or not metadata_path.is_file():
  raise RuntimeError(f"{engine} completed without producing both result files.")
 with output.open(newline="",encoding="utf-8") as handle: measurements=list(csv.DictReader(handle))
 return measurements,json.loads(metadata_path.read_text(encoding="utf-8"))

def execute_job(job_id,payload,db_path,data_dir,timeout_seconds):
 job_dir=data_dir/"jobs"/job_id; job_dir.mkdir(parents=True,exist_ok=True)
 combined={"result_type":"empirical_client_observation","job_id":job_id,"engines":[],"measurements":[]}
 failures=[]
 for index,engine in enumerate(payload["engines"],start=1):
  progress={"engine":engine,"engine_index":index,"engine_count":len(payload["engines"]),"completed_engines":index-1}
  with connect_store(db_path) as conn:
   conn.execute("UPDATE jobs SET status='running',progress_json=?,updated_at=? WHERE job_id=?",
                (json.dumps(progress),utc_now(),job_id))
  try:
   measurements,metadata=run_engine(engine,payload,job_dir,timeout_seconds)
   combined["engines"].append(metadata); combined["measurements"].extend(measurements)
  except Exception as exc: failures.append(str(exc)[:1400])
 status="completed" if not failures else ("partial" if combined["measurements"] else "failed")
 progress={"completed_engines":len(payload["engines"]),"engine_count":len(payload["engines"]),"engine":None}
 with connect_store(db_path) as conn:
  conn.execute("UPDATE jobs SET status=?,progress_json=?,results_json=?,error=?,updated_at=? WHERE job_id=?",
   (status,json.dumps(progress),json.dumps(combined),"\n".join(failures) or None,utc_now(),job_id))

def create_app(data_dir=None,token=None,executor=None):
 root=Path(data_dir or os.getenv("DB_BENCHMARK_DATA_DIR","./benchmark-data")).resolve()
 store=root/"jobs.sqlite3"; initialise_store(store)
 api_token=token if token is not None else os.getenv("DB_BENCHMARK_API_TOKEN","")
 pool=executor or ThreadPoolExecutor(max_workers=1,thread_name_prefix="db-benchmark")
 timeout=int(os.getenv("DB_BENCHMARK_JOB_TIMEOUT_SECONDS","7200"))
 app=FastAPI(title="DB Performance Lab API",version="0.1.0")
 origins=[x.strip() for x in os.getenv("DASHBOARD_ORIGINS","").split(",") if x.strip()]
 if origins: app.add_middleware(CORSMiddleware,allow_origins=origins,allow_methods=["GET","POST"],allow_headers=["Authorization","Content-Type"])
 def require_token(authorization:str|None=Header(default=None)):
  if not api_token: raise HTTPException(status_code=503,detail="Live benchmark submissions are disabled: API token is not configured.")
  supplied=authorization.removeprefix("Bearer ").strip() if authorization else ""
  if not hmac.compare_digest(supplied,api_token): raise HTTPException(status_code=401,detail="Valid bearer token required.")
  return True
 @app.get("/api/v1/health")
 def health(): return {"status":"ok","service":"db-performance-lab-api","version":app.version}
 @app.get("/api/v1/engines")
 def engines(): return {"engines":[engine_status(x) for x in ENGINES]}
 @app.post("/api/v1/benchmark-jobs",status_code=202)
 def submit_job(request:JobRequest,_auth:bool=Depends(require_token)):
  states={x["engine"]:x for x in (engine_status(engine) for engine in request.engines)}
  unavailable=[name for name,state in states.items() if not state["available_for_submission"]]
  if unavailable: raise HTTPException(status_code=409,detail={"message":"Selected engine is not configured on this service.","unavailable_engines":unavailable,"engine_status":list(states.values())})
  job_id=str(uuid.uuid4()); payload=request.model_dump(); now=utc_now()
  with connect_store(store) as conn:
   conn.execute("INSERT INTO jobs(job_id,status,payload_json,created_at,updated_at,progress_json) VALUES(?,?,?,?,?,?)",
    (job_id,"queued",json.dumps(payload),now,now,json.dumps({"completed_engines":0,"engine_count":len(request.engines)})))
  pool.submit(execute_job,job_id,payload,store,root,timeout)
  return {"job_id":job_id,"status":"queued","created_at":now,"status_url":f"/api/v1/benchmark-jobs/{job_id}"}
 @app.get("/api/v1/benchmark-jobs/{job_id}")
 def job_status(job_id:str,_auth:bool=Depends(require_token)):
  with connect_store(store) as conn: row=conn.execute("SELECT * FROM jobs WHERE job_id=?",(job_id,)).fetchone()
  if row is None: raise HTTPException(status_code=404,detail="Benchmark job not found.")
  return {"job_id":row["job_id"],"status":row["status"],"created_at":row["created_at"],"updated_at":row["updated_at"],"progress":json.loads(row["progress_json"]),"error":row["error"]}
 @app.get("/api/v1/benchmark-jobs/{job_id}/results")
 def job_results(job_id:str,_auth:bool=Depends(require_token)):
  with connect_store(store) as conn: row=conn.execute("SELECT status,results_json,error FROM jobs WHERE job_id=?",(job_id,)).fetchone()
  if row is None: raise HTTPException(status_code=404,detail="Benchmark job not found.")
  if row["status"] not in ("completed","partial","failed"): raise HTTPException(status_code=409,detail="Benchmark results are not ready.")
  result=json.loads(row["results_json"] or "{}"); result["status"]=row["status"]; result["error"]=row["error"]; return result
 app.state.store_path=store; app.state.executor=pool
 return app

app=create_app()
