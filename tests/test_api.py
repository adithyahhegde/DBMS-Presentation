import json, os, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from benchmark.api import create_app, execute_job, connect_store

class ImmediateExecutor:
 def submit(self,fn,*args): fn(*args)

class ApiTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory()
  self.client=TestClient(create_app(self.temp.name,token="test-secret",executor=ImmediateExecutor()))
 def tearDown(self):
  self.client.close(); self.temp.cleanup()
 def auth(self): return {"Authorization":"Bearer test-secret"}
 def test_health_and_engine_disclosure(self):
  self.assertEqual(self.client.get("/api/v1/health").json()["status"],"ok")
  engines=self.client.get("/api/v1/engines").json()["engines"]
  self.assertEqual([x["engine"] for x in engines],["postgresql","mysql"])
  self.assertIn("credentials_configured",engines[0])
 def test_submission_requires_token(self):
  body={"mode":"live","engines":["postgresql","mysql"],"scale_rows":1000000,"workloads":["select"]}
  self.assertEqual(self.client.post("/api/v1/benchmark-jobs",json=body).status_code,401)
 def test_rejects_duplicate_engine_and_unsupported_scale(self):
  body={"mode":"live","engines":["postgresql","postgresql"],"scale_rows":1000000,"workloads":["select"]}
  self.assertEqual(self.client.post("/api/v1/benchmark-jobs",json=body,headers=self.auth()).status_code,422)
  body["engines"]=["postgresql","mysql"]; body["scale_rows"]=2000000
  self.assertEqual(self.client.post("/api/v1/benchmark-jobs",json=body,headers=self.auth()).status_code,422)
 def test_rejects_arbitrary_sql_and_extra_fields(self):
  body={"mode":"live","engines":["postgresql","mysql"],"scale_rows":1000000,"workloads":["select"],"sql":"DROP TABLE customer"}
  self.assertEqual(self.client.post("/api/v1/benchmark-jobs",json=body,headers=self.auth()).status_code,422)
 def test_engine_credentials_are_not_configured_by_default(self):
  with patch.dict(os.environ,{},clear=True):
   response=self.client.post("/api/v1/benchmark-jobs",json={"mode":"live","engines":["postgresql","mysql"],"scale_rows":1000000,"workloads":["count"]},headers=self.auth())
  self.assertEqual(response.status_code,409)
 def test_queued_job_does_not_expose_results_early(self):
  class QueuedExecutor:
   def submit(self,fn,*args): self.pending=(fn,args)
  queued=QueuedExecutor(); client=TestClient(create_app(Path(self.temp.name)/"queued",token="test-secret",executor=queued))
  env={"DB_POSTGRESQL_NAME":"db","DB_POSTGRESQL_USER":"u","DB_POSTGRESQL_PASSWORD":"p","DB_MYSQL_NAME":"db","DB_MYSQL_USER":"u","DB_MYSQL_PASSWORD":"p"}
  with patch.dict(os.environ,env),patch("benchmark.api.importlib.util.find_spec",return_value=object()):
   response=client.post("/api/v1/benchmark-jobs",headers=self.auth(),json={"mode":"live","engines":["postgresql","mysql"],"scale_rows":1000000,"workloads":["count"]})
  self.assertEqual(response.status_code,202)
  job=response.json()["job_id"]
  self.assertEqual(client.get(f"/api/v1/benchmark-jobs/{job}/results",headers=self.auth()).status_code,409)
  client.close()
 def test_partial_results_are_persisted_truthfully(self):
  store=self.client.app.state.store_path; data=Path(self.temp.name)/"data"; job="test-job"
  payload={"engines":["postgresql","mysql"],"scale_rows":1000000,"workloads":["count"],"repetitions":1,"write_rows":10}
  with connect_store(store) as conn:
   conn.execute("INSERT INTO jobs VALUES(?,?,?,?,?,?,?,?)",(job,"queued",json.dumps(payload),"now","now","{}",None,None))
  def fake_run(engine,payload,job_dir,timeout):
   if engine=="mysql": raise RuntimeError("test engine failure")
   return ([{"result_type":"empirical_client_observation","engine":engine,"workload":"count","duration_ms":"4.2"}],{"engine":engine,"engine_version":"test"})
  with patch("benchmark.api.run_engine",side_effect=fake_run): execute_job(job,payload,store,data,10)
  with connect_store(store) as conn: row=conn.execute("SELECT status,results_json,error FROM jobs WHERE job_id=?",(job,)).fetchone()
  result=json.loads(row["results_json"])
  self.assertEqual(row["status"],"partial"); self.assertEqual(result["result_type"],"empirical_client_observation")
  self.assertEqual(len(result["measurements"]),1); self.assertIn("test engine failure",row["error"])

if __name__=="__main__": unittest.main()
