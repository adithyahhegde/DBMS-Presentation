#!/usr/bin/env python3
"""Focused real-execution harness for PostgreSQL and MySQL."""
from __future__ import annotations
import argparse, csv, json, os, platform, random, statistics, time, uuid, importlib.metadata
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

SCALES=(1_000_000,3_000_000,5_000_000)
WORKLOADS=("select","join","count","sum","insert","update")
SPEC_VERSION="1.3"

def connection_for(engine):
    if engine=="postgresql":
        import psycopg
        return psycopg.connect(host=os.getenv("DB_HOST","127.0.0.1"),port=int(os.getenv("DB_PORT","5432")),dbname=os.environ["DB_NAME"],user=os.environ["DB_USER"],password=os.environ["DB_PASSWORD"],connect_timeout=10)
    if engine=="mysql":
        import mysql.connector
        return mysql.connector.connect(host=os.getenv("DB_HOST","127.0.0.1"),port=int(os.getenv("DB_PORT","3306")),database=os.environ["DB_NAME"],user=os.environ["DB_USER"],password=os.environ["DB_PASSWORD"],connection_timeout=10,autocommit=False)
    raise ValueError("Unsupported engine: "+engine)

def prepare(conn,engine,rows,batch_size=5000,write_rows=10000):
    identity="BIGSERIAL PRIMARY KEY" if engine=="postgresql" else "BIGINT AUTO_INCREMENT PRIMARY KEY"
    with conn.cursor() as cur:
        for table in ("write_probe","sales_order","customer"):
            cur.execute("DROP TABLE IF EXISTS "+table)
        cur.execute("CREATE TABLE customer (customer_id BIGINT PRIMARY KEY, customer_name VARCHAR(80) NOT NULL)")
        cur.execute("CREATE TABLE sales_order (order_id "+identity+", customer_id BIGINT NOT NULL, sales_amount DECIMAL(12,2) NOT NULL, order_status VARCHAR(16) NOT NULL, created_at TIMESTAMP NOT NULL, FOREIGN KEY (customer_id) REFERENCES customer(customer_id))")
        cur.execute("CREATE INDEX idx_sales_order_customer ON sales_order(customer_id)")
        cur.execute("CREATE TABLE write_probe (probe_id BIGINT PRIMARY KEY, amount DECIMAL(12,2) NOT NULL, marker INTEGER NOT NULL)")
        cur.executemany("INSERT INTO customer (customer_id,customer_name) VALUES (%s,%s)",[(i,"Customer %05d"%i) for i in range(1,5001)])
        conn.commit()
        rng=random.Random(20261224); base=datetime(2024,1,1)
        sql="INSERT INTO sales_order (customer_id,sales_amount,order_status,created_at) VALUES (%s,%s,%s,%s)"
        expected_sum_cents=0
        for start in range(0,rows,batch_size):
            batch=[]
            for _ in range(min(batch_size,rows-start)):
                customer_id=rng.randint(1,5000)
                amount_cents=rng.randint(100,250000)
                expected_sum_cents+=amount_cents
                status=("paid","pending","refunded")[rng.randrange(3)]
                batch.append((customer_id,Decimal(amount_cents).scaleb(-2),status,base))
            cur.executemany(sql,batch); conn.commit()
        cur.executemany("INSERT INTO write_probe (probe_id,amount,marker) VALUES (%s,%s,%s)",[(i,Decimal("10.00"),0) for i in range(1,write_rows+1)])
        conn.commit()
        if engine=="postgresql":
            cur.execute("ANALYZE customer")
            cur.execute("ANALYZE sales_order")
        else:
            cur.execute("ANALYZE TABLE customer, sales_order")
            cur.fetchall()
        conn.commit()
    return expected_sum_cents

def validate_scale(conn,expected_rows):
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM sales_order")
        actual=cur.fetchone()[0]
    if actual!=expected_rows:
        raise RuntimeError("Dataset scale mismatch: requested %s sales_order rows, found %s"%(expected_rows,actual))

def measure_one(conn,workload,write_rows=10000,expected_rows=None,validation=None,expected_sum_cents=None):
    """Measure one operation and verify its result shape outside the timed boundary."""
    checks={}
    sum_observed=None
    with conn.cursor() as cur:
        if workload in ("insert","update"):
            cur.execute("DELETE FROM write_probe")
            cur.executemany("INSERT INTO write_probe (probe_id,amount,marker) VALUES (%s,%s,%s)",[(i,Decimal("10.00"),0) for i in range(1,write_rows+1)])
            conn.commit()
        start=time.perf_counter_ns()
        if workload in ("select","join"):
            if workload=="select":
                cur.execute("SELECT order_id,customer_id,sales_amount,order_status FROM sales_order ORDER BY order_id")
            else:
                cur.execute("SELECT s.order_id,s.sales_amount,c.customer_name FROM sales_order s LEFT JOIN customer c ON c.customer_id=s.customer_id ORDER BY s.order_id")
            fetched=0
            while True:
                batch=cur.fetchmany(10000)
                if not batch: break
                fetched+=len(batch)
            checks["rows_fetched"]=fetched
        elif workload=="count":
            cur.execute("SELECT COUNT(*) FROM sales_order")
            observed=cur.fetchone()[0]
            checks["count_result"]=int(observed)
        elif workload=="sum":
            cur.execute("SELECT SUM(sales_amount) FROM sales_order")
            sum_observed=cur.fetchone()[0]
        elif workload=="insert":
            cur.executemany("INSERT INTO write_probe (probe_id,amount,marker) VALUES (%s,%s,%s)",[(i+write_rows,Decimal("25.00"),1) for i in range(1,write_rows+1)]); conn.commit()
        elif workload=="update":
            cur.execute("UPDATE write_probe SET amount=amount+1.25,marker=1 WHERE probe_id<=%s",(write_rows,)); conn.commit()
        else: raise ValueError("Unknown workload: "+workload)
        elapsed=(time.perf_counter_ns()-start)/1_000_000
        if workload=="sum":
            if sum_observed is None:
                raise RuntimeError("SUM verification failed: sales_amount returned NULL.")
            checks["sum_non_null"]=True
            if expected_sum_cents is not None:
                actual_cents=Decimal(str(sum_observed))*100
                if actual_cents != actual_cents.to_integral_value():
                    raise RuntimeError("SUM verification failed: aggregate has fractional cents.")
                actual_cents=int(actual_cents)
                if actual_cents != expected_sum_cents:
                    raise RuntimeError("SUM verification failed: expected %s cents, got %s cents."%(expected_sum_cents,actual_cents))
                checks["sum_cents"]=actual_cents
                checks["expected_sum_match"]=True
        if workload in ("insert","update"):
            cur.execute("SELECT COUNT(*) FROM write_probe WHERE marker=1")
            actual=cur.fetchone()[0]
            if actual!=write_rows: raise RuntimeError("%s verification failed: expected %s, got %s"%(workload,write_rows,actual))
            checks["verified_write_rows"]=int(actual)
        if expected_rows is not None:
            observed=checks.get("rows_fetched",checks.get("count_result"))
            if workload in ("select","join","count") and observed!=expected_rows:
                raise RuntimeError("%s result verification failed: expected %s rows, got %s"%(workload,expected_rows,observed))
            if workload in ("select","join","count"): checks["expected_rows_match"]=True
        checks["passed"]=True
        if validation is not None: validation.update(checks)
        return elapsed

def collect_measurements(conn,workloads,repetitions,write_rows,warmups=1,progress_callback=None,expected_rows=None,expected_sum_cents=None):
    """Run warm-ups and measurements, reporting operation-level progress when requested."""
    records=[]
    total=len(workloads)*(warmups+repetitions)
    completed=0
    measured_completed=0
    def report(workload,workload_index,phase,repetition):
        if progress_callback:
            progress_callback({
                "workload":workload,"workload_index":workload_index,
                "workload_count":len(workloads),"phase":phase,"repetition":repetition,
                "completed_steps":completed,"total_steps":total,
                "completed_measurements":measured_completed,
                "total_measurements":len(workloads)*repetitions,
                "percent":round(completed*100/total) if total else 100,
            })
    for workload_index,workload in enumerate(workloads, start=1):
        for warmup in range(1,warmups+1):
            report(workload,workload_index,"warmup",warmup)
            measure_one(conn,workload,write_rows,expected_rows=expected_rows,expected_sum_cents=expected_sum_cents)
            completed+=1
            report(workload,workload_index,"warmup_complete",warmup)
        for repetition in range(1,repetitions+1):
            report(workload,workload_index,"measurement",repetition)
            validation={"repetition":repetition}
            duration=measure_one(conn,workload,write_rows,expected_rows=expected_rows,validation=validation,expected_sum_cents=expected_sum_cents)
            records.append({"workload":workload,"repetition":repetition,"duration_ms":round(duration,3),"result_validation":json.dumps(validation,sort_keys=True)})
            measured_completed+=1
            completed+=1
            report(workload,workload_index,"measurement_complete",repetition)
    return records

def write_progress(path,state):
    """Atomically publish the latest operation-level state for API polling."""
    if not path:
        return
    target=Path(path)
    target.parent.mkdir(parents=True,exist_ok=True)
    temporary=target.with_name(target.name+".tmp")
    temporary.write_text(json.dumps(state,sort_keys=True),encoding="utf-8")
    temporary.replace(target)

def driver_version(engine):
    package = "psycopg" if engine == "postgresql" else "mysql-connector-python"
    try:
        return importlib.metadata.version(package)
    except importlib.metadata.PackageNotFoundError:
        return None

def server_metadata(conn, engine):
    with conn.cursor() as cur:
        cur.execute("SELECT VERSION()" if engine == "mysql" else "SHOW server_version")
        row = cur.fetchone()
    return str(row[0]) if row else None

def run(args):
    if args.prepare and not args.allow_destructive_prepare:
        raise SystemExit("--prepare drops and recreates benchmark tables. Re-run with --allow-destructive-prepare only in a dedicated disposable database.")
    conn=connection_for(args.engine)
    try:
        expected_sum_cents=prepare(conn,args.engine,args.scale,write_rows=args.write_rows) if args.prepare else None
        validate_scale(conn,args.scale)
        with conn.cursor() as cur: cur.execute("SELECT 1"); cur.fetchone()
        run_id=str(uuid.uuid4())
        metadata={"record_type":"run_metadata","result_type":"empirical_client_observation","run_id":run_id,"created_at":datetime.now(timezone.utc).isoformat(),"spec_version":SPEC_VERSION,"engine":args.engine,"engine_version":server_metadata(conn,args.engine),"driver_version":driver_version(args.engine),"scale_rows":args.scale,"table_row_counts":{"customer":5000,"sales_order":args.scale,"write_probe_baseline":args.write_rows},"workloads":args.workloads,"repetitions":args.repetitions,"write_rows":args.write_rows,"expected_sum_cents":expected_sum_cents,"sum_validation_mode":"prepared_dataset_oracle" if expected_sum_cents is not None else "external_dataset_non_null_only","host_platform":platform.platform(),"architecture":platform.machine(),"python_version":platform.python_version(),"cpu_count_logical":os.cpu_count(),"timing_boundary":"client-observed; SELECT/JOIN include complete fetch; COUNT/SUM include scalar result fetch; INSERT/UPDATE include commit","cache_policy":"not controlled; database buffers and OS page cache persist; warm-ups are intended to reduce first-run effects","warmup_policy":(str(args.warmups)+" untimed execution(s) per selected workload; no cold-cache guarantee"),"warmup_repetitions":args.warmups,"statistics_refresh":"ANALYZE customer and sales_order after data loading; outside measured query timings","memory_metric":None,"result_validation":"Each measured SELECT/JOIN fetch count and COUNT result are checked against sales_order target rows; prepared SUM runs are compared with an independent integer-cents generation oracle, while externally prepared runs receive a non-NULL-only check; INSERT/UPDATE verify the expected marked write-row count. Correctness checks run outside the timed boundary where possible.","limitations":"Single client; PostgreSQL and MySQL run sequentially on the same hosted runner with equal container caps; database defaults differ and cold-cache state is not controlled. Results describe this setup only. SELECT/JOIN include ORDER BY order_id, which is part of this implementation's workload."}
        progress_path=args.progress_file or os.getenv("BENCHMARK_PROGRESS_FILE")
        def report_progress(state):
            state.update({"engine":args.engine,"run_id":run_id,"updated_at":datetime.now(timezone.utc).isoformat()})
            write_progress(progress_path,state)
        report_progress({"phase":"starting","completed_steps":0,"total_steps":len(args.workloads)*(args.warmups+args.repetitions),
                         "completed_measurements":0,"total_measurements":len(args.workloads)*args.repetitions,"percent":0})
        records=collect_measurements(conn,args.workloads,args.repetitions,args.write_rows,args.warmups,report_progress,expected_rows=args.scale,expected_sum_cents=expected_sum_cents)
        report_progress({"phase":"complete","completed_steps":len(args.workloads)*(args.warmups+args.repetitions),
                         "total_steps":len(args.workloads)*(args.warmups+args.repetitions),
                         "completed_measurements":len(records),"total_measurements":len(records),"percent":100})
        for record in records:
            record.update({"record_type":"measurement","result_type":"empirical_client_observation","run_id":run_id,
                           "engine":args.engine,"scale_rows":args.scale,"status":"completed",
                           "timing_boundary":metadata["timing_boundary"],"memory_observation":None})
        output=Path(args.output); output.parent.mkdir(parents=True,exist_ok=True)
        with output.open("w",newline="",encoding="utf-8") as handle:
            writer=csv.DictWriter(handle,fieldnames=list(records[0])); writer.writeheader(); writer.writerows(records)
        output.with_suffix(".metadata.json").write_text(json.dumps(metadata,indent=2),encoding="utf-8")
        for workload in args.workloads:
            vals=[r["duration_ms"] for r in records if r["workload"]==workload]
            print("%-8s mean=%.3f ms runs=%d"%(workload,statistics.mean(vals),len(vals)))
        print("Saved measurements:",output)
    finally: conn.close()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--engine",choices=("postgresql","mysql"),required=True)
    p.add_argument("--scale",type=int,choices=SCALES,default=1_000_000)
    p.add_argument("--workloads",nargs="+",choices=WORKLOADS,default=list(WORKLOADS))
    p.add_argument("--repetitions",type=int,choices=(1,2,3),default=3)
    p.add_argument("--warmups",type=int,choices=(0,1,2),default=1,help="Untimed executions per workload before measured repetitions")
    p.add_argument("--write-rows",type=int,default=10000)
    p.add_argument("--prepare",action="store_true",help="Destructively recreate benchmark tables and generate data")
    p.add_argument("--allow-destructive-prepare",action="store_true",help="Required acknowledgement that --prepare drops existing benchmark tables")
    p.add_argument("--output",default="results/measurements.csv")
    p.add_argument("--progress-file",default=os.getenv("BENCHMARK_PROGRESS_FILE"),
                   help="Optional JSON file atomically updated after each warm-up/measurement step")
    a=p.parse_args()
    if not 1<=a.write_rows<=100000: p.error("--write-rows must be between 1 and 100000")
    run(a)
if __name__=="__main__": main()
