import json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from benchmark.api import create_app,execute_job,connect_store,prefixed_environment,safe_error
class ImmediateExecutor:
 def submit(self,fn,*args): fn(*args)
class ApiTests(unittest.TestCase):
 def setUp(self):
  self.scale_env=patch.dict(os.environ,{"DB_BENCHMARK_MAX_SCALE_ROWS":"1000000"})
  self.scale_env.start()
  self.temp=tempfile.TemporaryDirectory();self.client=TestClient(create_app(self.temp.name,token="test-secret",executor=ImmediateExecutor()))
 def tearDown(self): self.client.close();self.temp.cleanup();self.scale_env.stop()
 def auth(self): return {"Authorization":"Bearer test-secret"}
 def test_health_and_engine_disclosure(self):
  health=self.client.get("/api/v1/health").json()
  self.assertEqual(health["status"],"ok")
  self.assertEqual(health["max_scale_rows"],1000000)
  self.assertEqual(health["max_active_jobs"],1)
  self.assertEqual(health["scale_limit_source"],"DB_BENCHMARK_MAX_SCALE_ROWS")
  e=self.client.get("/api/v1/engines").json()["engines"];self.assertEqual([x["engine"] for x in e],["postgresql","mysql"]);self.assertIn("credentials_configured",e[0])
 def test_submission_requires_token(self):
  b={"mode":"live","engines":["postgresql","mysql"],"scale_rows":1000000,"workloads":["select"]}
  self.assertEqual(self.client.post("/api/v1/benchmark-jobs",json=b).status_code,401)
 def test_rejects_duplicate_engine_and_unsupported_scale(self):
  b={"mode":"live","engines":["postgresql","postgresql"],"scale_rows":1000000,"workloads":["select"]}
  self.assertEqual(self.client.post("/api/v1/benchmark-jobs",json=b,headers=self.auth()).status_code,422)
  b["engines"]=["postgresql","mysql"];b["scale_rows"]=2000000
  self.assertEqual(self.client.post("/api/v1/benchmark-jobs",json=b,headers=self.auth()).status_code,422)
  for scale in (3000000,5000000):
   b["scale_rows"]=scale
   self.assertEqual(self.client.post("/api/v1/benchmark-jobs",json=b,headers=self.auth()).status_code,422)
 def test_operator_can_raise_api_ceiling_only_to_a_supported_scale(self):
  root=Path(self.temp.name)/"raised-ceiling"
  env={"DB_BENCHMARK_MAX_SCALE_ROWS":"3000000",
       "DB_POSTGRESQL_NAME":"pg","DB_POSTGRESQL_USER":"u","DB_POSTGRESQL_PASSWORD":"p",
       "DB_MYSQL_NAME":"my","DB_MYSQL_USER":"u","DB_MYSQL_PASSWORD":"p"}
  class QueuedExecutor:
   def submit(self,fn,*args): self.pending=(fn,args)
  with patch.dict(os.environ,env),patch("benchmark.api.importlib.util.find_spec",return_value=object()):
   client=TestClient(create_app(root,token="test-secret",executor=QueuedExecutor()))
   self.assertEqual(client.get("/api/v1/health").json()["max_scale_rows"],3000000)
   body={"mode":"live","engines":["postgresql","mysql"],"scale_rows":3000000,"workloads":["count"]}
   self.assertEqual(client.post("/api/v1/benchmark-jobs",json=body,headers=self.auth()).status_code,202)
   body["scale_rows"]=5000000
   self.assertEqual(client.post("/api/v1/benchmark-jobs",json=body,headers=self.auth()).status_code,422)
   client.close()
 def test_rejects_arbitrary_sql_and_extra_fields(self):
  b={"mode":"live","engines":["postgresql","mysql"],"scale_rows":1000000,"workloads":["select"],"sql":"DROP TABLE customer"}
  self.assertEqual(self.client.post("/api/v1/benchmark-jobs",json=b,headers=self.auth()).status_code,422)
 def test_engine_credentials_are_not_configured_by_default(self):
  with patch.dict(os.environ,{},clear=True):
   r=self.client.post("/api/v1/benchmark-jobs",json={"mode":"live","engines":["postgresql","mysql"],"scale_rows":1000000,"workloads":["count"]},headers=self.auth())
  self.assertEqual(r.status_code,409)
 def test_queued_job_does_not_expose_results_early(self):
  class QueuedExecutor:
   def submit(self,fn,*args): self.pending=(fn,args)
  client=TestClient(create_app(Path(self.temp.name)/"queued",token="test-secret",executor=QueuedExecutor()))
  env={"DB_POSTGRESQL_NAME":"db","DB_POSTGRESQL_USER":"u","DB_POSTGRESQL_PASSWORD":"p","DB_MYSQL_NAME":"db","DB_MYSQL_USER":"u","DB_MYSQL_PASSWORD":"p"}
  with patch.dict(os.environ,env),patch("benchmark.api.importlib.util.find_spec",return_value=object()):
   r=client.post("/api/v1/benchmark-jobs",headers=self.auth(),json={"mode":"live","engines":["postgresql","mysql"],"scale_rows":1000000,"workloads":["count"]})
  self.assertEqual(r.status_code,202);job=r.json()["job_id"]
  self.assertEqual(client.get(f"/api/v1/benchmark-jobs/{job}/results",headers=self.auth()).status_code,409);client.close()
 def test_single_worker_rejects_a_second_active_job(self):
  class QueuedExecutor:
   def submit(self,fn,*args): self.pending=(fn,args)
  root=Path(self.temp.name)/"single-worker"
  client=TestClient(create_app(root,token="test-secret",executor=QueuedExecutor()))
  env={"DB_POSTGRESQL_NAME":"pg","DB_POSTGRESQL_USER":"u","DB_POSTGRESQL_PASSWORD":"p",
       "DB_MYSQL_NAME":"my","DB_MYSQL_USER":"u","DB_MYSQL_PASSWORD":"p"}
  body={"mode":"live","engines":["postgresql","mysql"],"scale_rows":1000000,"workloads":["count"]}
  with patch.dict(os.environ,env),patch("benchmark.api.importlib.util.find_spec",return_value=object()):
   first=client.post("/api/v1/benchmark-jobs",json=body,headers=self.auth())
   second=client.post("/api/v1/benchmark-jobs",json=body,headers=self.auth())
   self.assertEqual(first.status_code,202)
   self.assertEqual(second.status_code,429)
   self.assertIn("already queued or running",second.json()["detail"])
   with connect_store(client.app.state.store_path) as conn:
    self.assertEqual(conn.execute("SELECT COUNT(*) FROM jobs WHERE status IN ('queued','running')").fetchone()[0],1)
    conn.execute("UPDATE jobs SET status='completed' WHERE job_id=?",(first.json()["job_id"],))
   third=client.post("/api/v1/benchmark-jobs",json=body,headers=self.auth())
   self.assertEqual(third.status_code,202)
  client.close()

 def test_partial_results_are_persisted_truthfully(self):
  store=self.client.app.state.store_path;data=Path(self.temp.name)/"data";job="test-job"
  payload={"engines":["postgresql","mysql"],"scale_rows":1000000,"workloads":["count"],"repetitions":1,"write_rows":10}
  with connect_store(store) as c:c.execute("INSERT INTO jobs VALUES(?,?,?,?,?,?,?,?)",(job,"queued",json.dumps(payload),"now","now","{}",None,None))
  def fake(engine,payload,job_dir,timeout):
   if engine=="mysql":raise RuntimeError("test engine failure")
   return ([{"result_type":"empirical_client_observation","engine":engine,"workload":"count","duration_ms":"4.2"}],{"engine":engine,"engine_version":"test"})
  with patch("benchmark.api.run_engine",side_effect=fake):execute_job(job,payload,store,data,10)
  with connect_store(store) as c:row=c.execute("SELECT status,results_json,error FROM jobs WHERE job_id=?",(job,)).fetchone()
  result=json.loads(row["results_json"]);self.assertEqual(row["status"],"partial");self.assertEqual(result["result_type"],"empirical_client_observation");self.assertEqual(len(result["measurements"]),1);self.assertIn("test engine failure",row["error"])
 def test_child_process_gets_only_selected_engine_credentials(self):
  env={"DB_POSTGRESQL_HOST":"pg","DB_POSTGRESQL_PORT":"5432","DB_POSTGRESQL_NAME":"pgdb","DB_POSTGRESQL_USER":"pguser","DB_POSTGRESQL_PASSWORD":"pg-secret","DB_MYSQL_HOST":"my","DB_MYSQL_PORT":"3306","DB_MYSQL_NAME":"mydb","DB_MYSQL_USER":"myuser","DB_MYSQL_PASSWORD":"my-secret","DB_BENCHMARK_API_TOKEN":"api-token","DB_PASSWORD":"stale"}
  with patch.dict(os.environ,env,clear=True): child=prefixed_environment("postgresql")
  self.assertEqual(child["DB_HOST"],"pg");self.assertEqual(child["DB_PASSWORD"],"pg-secret")
  for key in ("DB_MYSQL_PASSWORD","DB_BENCHMARK_API_TOKEN","DB_POSTGRESQL_PASSWORD"):self.assertNotIn(key,child)
 def test_restart_marks_queued_and_running_jobs_failed(self):
  root=Path(self.temp.name)/"restart";first=create_app(root,token="x",executor=ImmediateExecutor())
  with connect_store(first.state.store_path) as c:
   for state in ("queued","running"):c.execute("INSERT INTO jobs VALUES(?,?,?,?,?,?,?,?)",(state,state,"{}","old","old","{}",None,None))
  second=create_app(root,token="x",executor=ImmediateExecutor())
  self.assertEqual(second.state.recovered_jobs,2)
  with connect_store(second.state.store_path) as c:rows=c.execute("SELECT status,error FROM jobs ORDER BY job_id").fetchall()
  self.assertTrue(all(x["status"]=="failed" and "Service restarted" in x["error"] for x in rows))
 def test_worker_setup_failure_is_persisted(self):
  store=self.client.app.state.store_path;job="startup-failure";payload={"engines":["postgresql","mysql"]}
  with connect_store(store) as c:c.execute("INSERT INTO jobs VALUES(?,?,?,?,?,?,?,?)",(job,"queued",json.dumps(payload),"now","now","{}",None,None))
  with patch("benchmark.api.Path.mkdir",side_effect=OSError("disk password=supersecret")):execute_job(job,payload,store,Path(self.temp.name)/"unwritable",10)
  with connect_store(store) as c:row=c.execute("SELECT status,error FROM jobs WHERE job_id=?",(job,)).fetchone()
  self.assertEqual(row["status"],"failed");self.assertNotIn("supersecret",row["error"])
 def test_safe_error_redacts_configured_secret(self):
  with patch.dict(os.environ,{"DB_POSTGRESQL_PASSWORD":"my-secret-pass"},clear=True):
   self.assertNotIn("my-secret-pass",safe_error("connection failed: my-secret-pass"));self.assertIn("[REDACTED]",safe_error("connection failed: my-secret-pass"))

 def test_job_status_includes_atomic_runner_progress(self):
  from pathlib import Path
  job="progress-job";root=Path(self.temp.name);store=self.client.app.state.store_path
  progress={"engine":"postgresql","workload":"join","workload_index":2,"workload_count":3,
            "phase":"measurement","repetition":2,"completed_measurements":4,
            "total_measurements":9,"completed_steps":6,"total_steps":12,"percent":50}
  with connect_store(store) as c:
   c.execute("INSERT INTO jobs VALUES(?,?,?,?,?,?,?,?)",(job,"running","{}","now","now",
    json.dumps({"engine":"postgresql","completed_engines":0,"engine_count":2}),None,None))
  path=root/"jobs"/job/"postgresql.progress.json";path.parent.mkdir(parents=True)
  path.write_text(json.dumps(progress),encoding="utf-8")
  response=self.client.get(f"/api/v1/benchmark-jobs/{job}",headers=self.auth())
  self.assertEqual(response.status_code,200)
  observed=response.json()["progress"]
  self.assertEqual(observed["workload"],"join")
  self.assertEqual(observed["repetition"],2)
  self.assertEqual(observed["percent"],50)
  self.assertEqual(observed["completed_measurements"],4)
if __name__=="__main__":unittest.main()
