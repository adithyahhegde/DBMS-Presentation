import unittest
from types import SimpleNamespace
from benchmark.runner import run, collect_measurements, prepare
from benchmark.runner import SCALES, WORKLOADS, SPEC_VERSION, measure_one, validate_scale, write_progress

class Cursor:
    def __init__(self, verified=3): self.affected=3; self.verified=verified; self.batches=[]; self.fetchall_calls=0
    def __enter__(self): return self
    def __exit__(self,*args): return False
    def execute(self,sql,params=()): self.sql=sql
    def executemany(self,sql,params):
        rows=list(params)
        self.batches.append(rows)
        self.affected=len(rows)
    def fetchmany(self,size): return []
    def fetchone(self): return (self.verified,)
    def fetchall(self): self.fetchall_calls+=1; return []

class Connection:
    def __init__(self,verified=3): self.c=Cursor(verified); self.commits=0
    def cursor(self): return self.c
    def commit(self): self.commits+=1

class RunnerTests(unittest.TestCase):
    def test_prepare_requires_explicit_destructive_acknowledgement(self):
        args = SimpleNamespace(prepare=True, allow_destructive_prepare=False, engine='postgresql')
        with self.assertRaisesRegex(SystemExit, 'dedicated disposable database'):
            run(args)

    def test_prepare_write_probe_matches_configured_batch_size(self):
        c=Connection()
        prepare(c,"postgresql",10,batch_size=5,write_rows=3)
        self.assertEqual([row[0] for row in c.c.batches[-1]],[1,2,3])
        from decimal import Decimal
        self.assertTrue(all(isinstance(row[1],Decimal) and row[1] == Decimal("10.00") for row in c.c.batches[-1]))

    def test_mysql_analyze_result_set_is_consumed(self):
        c=Connection()
        prepare(c,"mysql",10,batch_size=5,write_rows=3)
        self.assertEqual(c.c.fetchall_calls,1)

    def test_focused_scope(self):
        self.assertEqual(SCALES,(1000000,3000000,5000000))
        self.assertEqual(WORKLOADS,("select","join","count","sum","insert","update"))
        self.assertEqual(SPEC_VERSION,"1.3")
    def test_warmups_are_excluded_from_measured_repetitions(self):
        from unittest.mock import patch
        conn=Connection()
        with patch("benchmark.runner.measure_one",side_effect=[1,2,3,4,5]) as measured:
            rows=collect_measurements(conn,["count"],3,10,warmups=2)
        self.assertEqual(measured.call_count,5)
        self.assertEqual([r["repetition"] for r in rows],[1,2,3])
        self.assertEqual([r["duration_ms"] for r in rows],[3,4,5])

    def test_dataset_scale_validation(self):
        validate_scale(Connection(),3)
        with self.assertRaises(RuntimeError): validate_scale(Connection(verified=2),3)
    def test_read_and_aggregate_paths(self):
        for w in ("select","join","count","sum"):
            self.assertGreater(measure_one(Connection(),w,3),0)
    def test_write_paths_commit_and_verify(self):
        for w in ("insert","update"):
            c=Connection(); self.assertGreater(measure_one(c,w,3),0); self.assertGreaterEqual(c.commits,2)
    def test_insert_uses_non_overlapping_keys_after_reset(self):
        c=Connection()
        measure_one(c,"insert",3)
        self.assertEqual([row[0] for row in c.c.batches[0]],[1,2,3])
        from decimal import Decimal
        self.assertTrue(all(isinstance(row[1],Decimal) and row[1] == Decimal("10.00") for row in c.c.batches[0]))
        self.assertEqual([row[0] for row in c.c.batches[1]],[4,5,6])
        from decimal import Decimal
        self.assertTrue(all(isinstance(row[1],Decimal) and row[1] == Decimal("25.00") for row in c.c.batches[1]))

    def test_failed_write_verification_surfaces(self):
        with self.assertRaises(RuntimeError):
            measure_one(Connection(verified=2),"insert",3)

    def test_operation_progress_tracks_warmups_and_measured_repetitions(self):
        from unittest.mock import patch
        events=[]
        with patch("benchmark.runner.measure_one",side_effect=[1,2,3]):
            rows=collect_measurements(Connection(),["count"],2,10,warmups=1,progress_callback=events.append)
        self.assertEqual(len(rows),2)
        self.assertEqual(events[0]["phase"],"warmup")
        self.assertEqual(events[2]["phase"],"measurement")
        self.assertEqual(events[2]["repetition"],1)
        self.assertEqual(events[-1]["phase"],"measurement_complete")
        self.assertEqual(events[-1]["completed_measurements"],2)
        self.assertEqual(events[-1]["percent"],100)

    def test_progress_file_is_written_atomically_as_json(self):
        import json, tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as directory:
            target=Path(directory)/"job"/"postgresql.progress.json"
            write_progress(target,{"engine":"postgresql","workload":"select","percent":50})
            self.assertEqual(json.loads(target.read_text(encoding="utf-8"))["percent"],50)
            self.assertFalse(target.with_name(target.name+".tmp").exists())

    def test_select_and_join_verify_complete_result_cardinality(self):
        class ResultCursor(Cursor):
            def __init__(self): super().__init__(); self.remaining=3
            def fetchmany(self,size):
                if self.remaining:
                    rows=[(1,),(2,),(3,)][:self.remaining]
                    self.remaining=0
                    return rows
                return []
        class ResultConnection(Connection):
            def __init__(self): self.c=ResultCursor(); self.commits=0
        for workload in ("select","join"):
            validation={}
            duration=measure_one(ResultConnection(),workload,3,expected_rows=3,validation=validation)
            self.assertGreater(duration,0)
            self.assertEqual(validation["rows_fetched"],3)
            self.assertTrue(validation["expected_rows_match"])
            self.assertTrue(validation["passed"])

    def test_select_and_join_reject_truncated_results(self):
        class EmptyCursor(Cursor):
            def fetchmany(self,size): return []
        class EmptyConnection(Connection):
            def __init__(self): self.c=EmptyCursor(); self.commits=0
        for workload in ("select","join"):
            with self.subTest(workload=workload):
                with self.assertRaisesRegex(RuntimeError,"expected 3 rows, got 0"):
                    measure_one(EmptyConnection(),workload,3,expected_rows=3)

    def test_count_result_is_checked_against_target_scale(self):
        validation={}
        measure_one(Connection(verified=3),"count",3,expected_rows=3,validation=validation)
        self.assertTrue(validation["expected_rows_match"])
        with self.assertRaisesRegex(RuntimeError,"expected 4 rows, got 3"):
            measure_one(Connection(verified=3),"count",3,expected_rows=4)

    def test_prepare_uses_exact_decimal_values_for_money_columns(self):
        from decimal import Decimal
        c=Connection()
        expected=prepare(c,"postgresql",10,batch_size=5,write_rows=3)
        sales_batches=c.c.batches[1:3]
        values=[row[1] for batch in sales_batches for row in batch]
        self.assertEqual(len(values),10)
        self.assertTrue(all(isinstance(value,Decimal) for value in values))
        self.assertTrue(all(value * 100 == (value * 100).to_integral_value() for value in values))
        self.assertEqual(sum(int(value * 100) for value in values),expected)

    def test_prepare_returns_independent_deterministic_sum_oracle(self):
        import random
        rng=random.Random(20261224)
        expected=0
        for _ in range(10):
            rng.randint(1,5000)
            expected+=rng.randint(100,250000)
            rng.randrange(3)
        self.assertEqual(prepare(Connection(),"postgresql",10,batch_size=5,write_rows=3),expected)

    def test_sum_matches_independent_preparation_oracle(self):
        from decimal import Decimal
        class OracleCursor(Cursor):
            def fetchone(self): return (Decimal("123.45"),)
        class OracleConnection(Connection):
            def __init__(self): self.c=OracleCursor(); self.commits=0
        validation={}
        measure_one(OracleConnection(),"sum",3,validation=validation,expected_sum_cents=12345)
        self.assertEqual(validation["sum_cents"],12345)
        self.assertTrue(validation["expected_sum_match"])
        with self.assertRaisesRegex(RuntimeError,"expected 12344 cents, got 12345 cents"):
            measure_one(OracleConnection(),"sum",3,expected_sum_cents=12344)

    def test_external_sum_without_preparation_oracle_is_only_non_null_checked(self):
        validation={}
        measure_one(Connection(),"sum",3,validation=validation)
        self.assertTrue(validation["sum_non_null"])
        self.assertNotIn("sum_cents",validation)
        self.assertNotIn("expected_sum_match",validation)

    def test_sum_rejects_null_result(self):
        class NullCursor(Cursor):
            def fetchone(self): return (None,)
        class NullConnection(Connection):
            def __init__(self): self.c=NullCursor(); self.commits=0
        with self.assertRaisesRegex(RuntimeError,"SUM verification failed"):
            measure_one(NullConnection(),"sum",3)


    def test_sum_oracle_validation_runs_after_timing_stops(self):
        from unittest.mock import Mock, patch
        clock=Mock(side_effect=[100,200])
        class TimingAwareAggregate:
            def __str__(self):
                if clock.call_count != 2:
                    raise AssertionError("SUM validation ran before the timer stopped")
                return "123.45"
        class AggregateCursor(Cursor):
            def fetchone(self): return (TimingAwareAggregate(),)
        class AggregateConnection(Connection):
            def __init__(self): self.c=AggregateCursor(); self.commits=0
        with patch("benchmark.runner.time.perf_counter_ns",clock):
            validation={}
            duration=measure_one(AggregateConnection(),"sum",3,validation=validation,expected_sum_cents=12345)
        self.assertEqual(duration,0.0001)
        self.assertTrue(validation["expected_sum_match"])
        self.assertEqual(validation["sum_cents"],12345)

if __name__=="__main__": unittest.main()
