import json, tempfile, unittest
from pathlib import Path
from scripts.summarize_ci_benchmark import validate_3m_guard_evidence

def fixture():
    growth={"postgresql":412923044,"mysql":176581834}; projection=sum(growth.values())*2
    pre={"record_type":"scale_feasibility_preflight","target_scale_rows":3000000,"decision":"eligible_for_manual_trial_review","blockers":[],"required_independent_storage_sessions":3,"independent_storage_sessions":3,"workflow_run_ids":["16","17","18"],"comparable_runner_profile_count":1,"host_memory_profile_tolerance_mib":1,"host_memory_mib_range":[15982,15983],"engine_versions":{"mysql":["8.4.13"],"postgresql":["17.12"]},"method_signatures":[["simplified customer/sales_order/write_probe","client-observed; SELECT/JOIN include complete fetch; COUNT/SUM include scalar result fetch; INSERT/UPDATE include commit",3,1]],"worst_observed_1m_volume_growth_bytes":growth,"screening_projection":{"projected_additional_combined_volume_bytes":projection}}
    def guard(engines):
        p=sum(growth[e] for e in engines)*2; r=4200000000; q=p+r
        return {"record_type":"live_scale_capacity_guard","target_scale_rows":3000000,"remaining_engines":engines,"projected_additional_database_volume_bytes":p,"safety_reserve_bytes":r,"required_free_bytes":q,"observed_live_root_free_bytes":q+100000000,"result_type":"live_host_free_space_check_not_capacity_guarantee","decision":"pass","claim_boundary":"This is not a capacity guarantee."}
    return {"scale-feasibility-3m.json":pre,"scale-guard-before-first.json":guard(["postgresql","mysql"]),"scale-guard-before-second.json":guard(["mysql"])}

class ThreeMillionGuardArtifactTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.path=Path(self.tmp.name); self.docs=fixture(); self.write()
    def tearDown(self): self.tmp.cleanup()
    def write(self):
        for n,v in self.docs.items(): (self.path/n).write_text(json.dumps(v),encoding="utf-8")
    def check(self): return validate_3m_guard_evidence(self.path,["postgresql","mysql"],{"mysql":"8.4.13","postgresql":"17.12"},"client-observed; SELECT/JOIN include complete fetch; COUNT/SUM include scalar result fetch; INSERT/UPDATE include commit")
    def test_valid_two_guard_artifact(self):
        r=self.check(); self.assertEqual(r["independent_storage_sessions"],3); self.assertEqual(r["second_guard"]["remaining_engines"],["mysql"])
    def test_missing_second_guard_rejected(self):
        (self.path/"scale-guard-before-second.json").unlink()
        with self.assertRaisesRegex(ValueError,"Cannot read valid JSON"): self.check()
    def test_blocked_first_guard_rejected(self):
        self.docs["scale-guard-before-first.json"]["decision"]="blocked"; self.write()
        with self.assertRaisesRegex(ValueError,"did not pass"): self.check()
    def test_wrong_engine_order_rejected(self):
        self.docs["scale-guard-before-first.json"]["remaining_engines"]=["mysql","postgresql"]; self.write()
        with self.assertRaisesRegex(ValueError,"expected remaining engine order"): self.check()
    def test_second_guard_must_project_only_remaining_engine(self):
        d=self.docs["scale-guard-before-second.json"]; d["projected_additional_database_volume_bytes"]+=825846088; d["required_free_bytes"]+=825846088; d["observed_live_root_free_bytes"]+=825846088; self.write()
        with self.assertRaisesRegex(ValueError,"projection or safety reserve"): self.check()
    def test_pass_decision_requires_sufficient_observed_free_space(self):
        d=self.docs["scale-guard-before-first.json"]; d["observed_live_root_free_bytes"]=d["required_free_bytes"]-1; self.write()
        with self.assertRaisesRegex(ValueError,"arithmetic"): self.check()
    def test_wrong_preflight_scale_rejected(self):
        self.docs["scale-feasibility-3m.json"]["target_scale_rows"]=5000000; self.write()
        with self.assertRaisesRegex(ValueError,"target scale"): self.check()
    def test_duplicate_preflight_workflow_ids_rejected(self):
        self.docs["scale-feasibility-3m.json"]["workflow_run_ids"]=["16","16","18"]; self.write()
        with self.assertRaisesRegex(ValueError,"uniquely identify"): self.check()
    def test_preflight_engine_versions_must_match_pair(self):
        self.docs["scale-feasibility-3m.json"]["engine_versions"]["mysql"]=["8.0.0"]; self.write()
        with self.assertRaisesRegex(ValueError,"engine versions"): self.check()
    def test_preflight_methodology_must_match_pair(self):
        self.docs["scale-feasibility-3m.json"]["method_signatures"][0][2]=2; self.write()
        with self.assertRaisesRegex(ValueError,"methodology"): self.check()
    def test_guard_must_retain_the_documented_reserve(self):
        self.docs["scale-guard-before-first.json"]["safety_reserve_bytes"]=1
        self.docs["scale-guard-before-first.json"]["required_free_bytes"]-=4_199_999_999; self.write()
        with self.assertRaisesRegex(ValueError,"projection or safety reserve"): self.check()
    def test_preflight_projection_must_match_evidence(self):
        self.docs["scale-feasibility-3m.json"]["screening_projection"]["projected_additional_combined_volume_bytes"]+=1; self.write()
        with self.assertRaisesRegex(ValueError,"does not match"): self.check()

if __name__=="__main__": unittest.main()
