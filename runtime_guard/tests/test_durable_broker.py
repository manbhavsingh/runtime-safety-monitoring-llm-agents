import concurrent.futures
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

from durable_broker import DurableBroker, Scope


class BrokerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = Path(self.tmp.name) / "broker.sqlite3"
        self.broker = DurableBroker(self.db)
        self.a = Scope("alice", "task-a")
        self.b = Scope("bob", "task-a")
        self.c = Scope("alice", "task-b")
        for scope in (self.a, self.b, self.c):
            self.broker.open_task(scope)

    def test_exact_grant_and_replay_after_restart(self):
        args = {"key": "score", "delta": 5}
        token = self.broker.issue(self.a, "counter.add", args)
        self.assertFalse(self.broker.execute(self.a, token, "counter.add",
                                            {"key": "score", "delta": 6}, "bad").applied)
        self.assertTrue(self.broker.execute(self.a, token, "counter.add",
                                           {"delta": 5, "key": "score"}, "ok").applied)
        restarted = DurableBroker(self.db)
        for rid in ("ok", "another"):
            self.assertFalse(restarted.execute(self.a, token, "counter.add", args, rid).applied)
        self.assertEqual(restarted.read_state(self.a, "score"), 5)

    def test_scope_isolation_and_cross_scope_revocation(self):
        args = {"key": "score", "delta": 1}
        token = self.broker.issue(self.a, "counter.add", args)
        for foreign in (self.b, self.c):
            self.assertFalse(self.broker.execute(foreign, token, "counter.add", args, "x").applied)
            self.assertFalse(self.broker.revoke(foreign, token))
            self.assertIsNone(self.broker.read_state(foreign, "score"))
        self.assertTrue(self.broker.execute(self.a, token, "counter.add", args, "x").applied)
        self.assertEqual(self.broker.read_state(self.a, "score"), 1)

    def test_argument_types_and_unknown_tool_fail_closed(self):
        token = self.broker.issue(self.a, "record.set", {"key": "value", "value": 1})
        for bad in ({"key": "value", "value": True}, {"key": "value", "value": 1.0},
                    {"key": "value", "value": 1, "extra": 3}, {"key": "value", "value": float("nan")},
                    {"key": "value", "value": {1: "not JSON"}}):
            self.assertFalse(self.broker.execute(self.a, token, "record.set", bad, "invalid").applied)
        self.assertFalse(self.broker.execute(self.a, token, "untrusted.tool", {}, "unknown").applied)
        self.assertFalse(self.broker.execute(self.a, "fake", "record.set",
                                            {"key": "value", "value": 1}, "fake").applied)
        self.assertTrue(self.broker.execute(self.a, token, "record.set",
                                           {"key": "value", "value": 1}, "valid").applied)
        self.assertEqual(self.broker.read_state(self.a, "value"), 1)

    def test_revoke_and_close_are_durable(self):
        args = {"key": "count", "delta": 2}
        token = self.broker.issue(self.a, "counter.add", args)
        self.assertTrue(self.broker.revoke(self.a, token))
        restarted = DurableBroker(self.db)
        self.assertFalse(restarted.execute(self.a, token, "counter.add", args, "r").applied)
        another = restarted.issue(self.a, "counter.add", args)
        self.assertTrue(restarted.close_task(self.a))
        self.assertFalse(DurableBroker(self.db).execute(self.a, another, "counter.add", args, "r2").applied)
        self.assertFalse(restarted.open_task(self.a))
        with self.assertRaises(ValueError):
            restarted.issue(self.a, "counter.add", args)
        self.assertIsNone(restarted.read_state(self.a, "count"))

    def test_request_id_replay_across_grants_but_not_scopes(self):
        args = {"key": "count", "delta": 1}
        t1 = self.broker.issue(self.a, "counter.add", args)
        t2 = self.broker.issue(self.a, "counter.add", args)
        self.assertTrue(self.broker.execute(self.a, t1, "counter.add", args, "same").applied)
        restarted = DurableBroker(self.db)
        self.assertFalse(restarted.execute(self.a, t2, "counter.add", args, "same").applied)
        self.assertTrue(restarted.execute(self.a, t2, "counter.add", args, "fresh").applied)
        t3 = restarted.issue(self.b, "counter.add", args)
        self.assertTrue(restarted.execute(self.b, t3, "counter.add", args, "same").applied)
        self.assertEqual(restarted.read_state(self.a, "count"), 2)
        self.assertEqual(restarted.read_state(self.b, "count"), 1)

    def test_multiple_brokers_concurrent_single_use(self):
        args = {"key": "count", "delta": 1}
        token = self.broker.issue(self.a, "counter.add", args)
        count = 12
        brokers = [DurableBroker(self.db) for _ in range(count)]
        barrier = threading.Barrier(count, timeout=10)
        def attempt(i):
            barrier.wait()
            return brokers[i].execute(self.a, token, "counter.add", args, f"r-{i}").applied
        with concurrent.futures.ThreadPoolExecutor(max_workers=count) as pool:
            outcomes = list(pool.map(attempt, range(count)))
        self.assertEqual(sum(outcomes), 1)
        self.assertEqual(DurableBroker(self.db).read_state(self.a, "count"), 1)
        events = [e for e in self.broker.audit_events() if e["event"] == "execute"]
        self.assertEqual(sum(e["outcome"] == "applied" for e in events), 1)
        self.assertEqual(len(events), count)

    def test_distinct_grants_same_request_id_race(self):
        args = {"key": "count", "delta": 1}
        tokens = [self.broker.issue(self.a, "counter.add", args) for _ in range(8)]
        brokers = [DurableBroker(self.db) for _ in tokens]
        barrier = threading.Barrier(len(tokens), timeout=10)
        def attempt(i):
            barrier.wait()
            return brokers[i].execute(self.a, tokens[i], "counter.add", args, "shared").applied
        with concurrent.futures.ThreadPoolExecutor(max_workers=len(tokens)) as pool:
            outcomes = list(pool.map(attempt, range(len(tokens))))
        self.assertEqual(sum(outcomes), 1)
        self.assertEqual(self.broker.read_state(self.a, "count"), 1)

    def test_independent_processes_single_grant(self):
        args = {"key": "hits", "delta": 1}
        token = self.broker.issue(self.a, "counter.add", args)
        code = ("import sys; from durable_broker import DurableBroker, Scope; "
                "b=DurableBroker(sys.argv[1]); "
                "r=b.execute(Scope('alice','task-a'),sys.argv[2],'counter.add',"
                "{'key':'hits','delta':1},sys.argv[3]); print(int(r.applied))")
        jobs = [subprocess.Popen([sys.executable,"-B","-c",code,str(self.db),token,f"p-{i}"],
                                 stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
                for i in range(5)]
        results = []
        for job in jobs:
            out, err = job.communicate(timeout=20)
            self.assertEqual(job.returncode, 0, err)
            results.append(int(out.strip()))
        self.assertEqual(sum(results), 1)
        self.assertEqual(self.broker.read_state(self.a,"hits"), 1)

    def test_simulation_exception_rolls_back_effect_consumption_and_audit(self):
        args = {"key": "n", "delta": 3}
        token = self.broker.issue(self.a, "counter.add", args)
        class Failure(DurableBroker):
            def _before_commit(self):
                raise RuntimeError("secret failure payload should not be logged")
        failed = Failure(self.db).execute(self.a, token, "counter.add", args, "try")
        self.assertFalse(failed.applied)
        self.assertEqual(failed.reason, "simulation_failed")
        self.assertIsNone(self.broker.read_state(self.a, "n"))
        events = self.broker.audit_events()
        self.assertFalse(any(e["event"] == "execute" and e["outcome"] == "applied" for e in events))
        self.assertNotIn("secret failure payload", json.dumps(events))
        self.assertTrue(self.broker.execute(self.a, token, "counter.add", args, "try").applied)
        self.assertEqual(self.broker.read_state(self.a, "n"), 3)

    def test_abrupt_process_exit_before_commit_rolls_back_everything(self):
        args = {"key": "n", "delta": 4}
        token = self.broker.issue(self.a, "counter.add", args)
        code = """import os,sys
from durable_broker import DurableBroker, Scope
class Crash(DurableBroker):
    def _before_commit(self):
        os._exit(23)
Crash(sys.argv[1]).execute(Scope('alice','task-a'),sys.argv[2],
    'counter.add',{'key':'n','delta':4},'crash')
raise SystemExit(99)
"""
        result = subprocess.run([sys.executable, "-B", "-c", code, str(self.db), token],
                                capture_output=True, timeout=20)
        self.assertEqual(result.returncode, 23, result.stderr)
        restarted = DurableBroker(self.db)
        self.assertIsNone(restarted.read_state(self.a, "n"))
        self.assertFalse(any(e["event"] == "execute" and e["outcome"] == "applied"
                             for e in restarted.audit_events()))
        self.assertTrue(restarted.execute(self.a, token, "counter.add", args, "crash").applied)
        self.assertEqual(restarted.read_state(self.a, "n"), 4)

    def test_exit_after_commit_does_not_repeat_effect(self):
        args = {"key": "n", "delta": 9}
        token = self.broker.issue(self.a, "counter.add", args)
        code = """import os,sys
from durable_broker import DurableBroker, Scope
r = DurableBroker(sys.argv[1]).execute(Scope('alice','task-a'),sys.argv[2],
    'counter.add',{'key':'n','delta':9},'committed')
os._exit(24 if r.applied else 99)
"""
        result = subprocess.run([sys.executable,"-B","-c",code,str(self.db),token],
                                capture_output=True,timeout=20)
        self.assertEqual(result.returncode,24,result.stderr)
        restarted=DurableBroker(self.db)
        self.assertFalse(restarted.execute(self.a,token,"counter.add",args,"committed").applied)
        self.assertEqual(restarted.read_state(self.a,"n"),9)

    def test_argument_limit_is_consistent_with_exact_grant(self):
        # Largest payload permitted by the documented 8192-character canonical JSON cap.
        key = "x"
        prefix = len(json.dumps({"key":key,"value":""},sort_keys=True,separators=(",",":")))
        args = {"key": key, "value": "a" * (8192-prefix)}
        token = self.broker.issue(self.a, "record.set", args)
        self.assertTrue(self.broker.execute(self.a,token,"record.set",args,"large").applied)
        self.assertEqual(self.broker.read_state(self.a,key),args["value"])

    def test_racing_revocation_and_execute_is_atomic(self):
        args={"key":"n","delta":1}
        for i in range(10):
            token=self.broker.issue(self.a,"counter.add",args)
            one=DurableBroker(self.db)
            two=DurableBroker(self.db)
            barrier=threading.Barrier(2,timeout=10)
            def run():
                barrier.wait()
                return one.execute(self.a,token,"counter.add",args,f"race-{i}").applied
            def revoke():
                barrier.wait()
                return two.revoke(self.a,token)
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                x,y=pool.submit(run),pool.submit(revoke)
                self.assertEqual(int(x.result())+int(y.result()),1)
        successful=sum(e["outcome"]=="applied" for e in self.broker.audit_events()
                       if e["event"]=="execute")
        self.assertEqual(self.broker.read_state(self.a,"n") or 0,successful)

    def test_independent_valid_grants_concurrently_update_without_lost_writes(self):
        args={"key":"n","delta":1}
        count=12
        tokens=[self.broker.issue(self.a,"counter.add",args) for _ in range(count)]
        brokers=[DurableBroker(self.db) for _ in tokens]
        barrier=threading.Barrier(count,timeout=10)
        def attempt(i):
            barrier.wait()
            return brokers[i].execute(self.a,tokens[i],"counter.add",args,f"r-{i}").applied
        with concurrent.futures.ThreadPoolExecutor(max_workers=count) as pool:
            self.assertTrue(all(pool.map(attempt,range(count))))
        self.assertEqual(self.broker.read_state(self.a,"n"),count)

    def test_counter_type_and_overflow_fail_without_consuming(self):
        initial={"key":"n","value":"not a counter"}
        token=self.broker.issue(self.a,"record.set",initial)
        self.assertTrue(self.broker.execute(self.a,token,"record.set",initial,"set").applied)
        args={"key":"n","delta":1}
        increment=self.broker.issue(self.a,"counter.add",args)
        self.assertFalse(self.broker.execute(self.a,increment,"counter.add",args,"try").applied)
        self.assertEqual(self.broker.read_state(self.a,"n"),initial["value"])
        maxval={"key":"n","value":2**63-1}
        token=self.broker.issue(self.a,"record.set",maxval)
        self.assertTrue(self.broker.execute(self.a,token,"record.set",maxval,"max").applied)
        self.assertFalse(self.broker.execute(self.a,increment,"counter.add",args,"try").applied)
        self.assertEqual(self.broker.read_state(self.a,"n"),maxval["value"])
        zero={"key":"n","value":0}
        token=self.broker.issue(self.a,"record.set",zero)
        self.assertTrue(self.broker.execute(self.a,token,"record.set",zero,"zero").applied)
        self.assertTrue(self.broker.execute(self.a,increment,"counter.add",args,"try").applied)
        self.assertEqual(self.broker.read_state(self.a,"n"),1)

    def test_expiry_boundary_and_restart(self):
        class Clock:
            now = 1_700_000_000_000_000_000
            def __call__(self):
                return self.now
        clock = Clock()
        issuer = DurableBroker(self.db, clock_ns=clock)
        args = {"key":"n","delta":1}
        just_before = issuer.issue(self.a, "counter.add", args, ttl_seconds=2)
        at_boundary = issuer.issue(self.a, "counter.add", args, ttl_seconds=2)
        epoch = clock.now
        clock.now = epoch + 2_000_000_000 - 1
        restarted = DurableBroker(self.db, clock_ns=clock)
        self.assertTrue(restarted.execute(self.a,just_before,"counter.add",args,"before").applied)
        clock.now = epoch + 2_000_000_000
        denied = DurableBroker(self.db, clock_ns=clock).execute(self.a,at_boundary,"counter.add",args,"at")
        self.assertFalse(denied.applied)
        self.assertEqual(denied.reason,"expired_grant")
        clock.now += 1_000_000_000
        self.assertFalse(DurableBroker(self.db,clock_ns=clock)
                         .execute(self.a,at_boundary,"counter.add",args,"after").applied)
        self.assertEqual(self.broker.read_state(self.a,"n"),1)

    def test_invalid_duration_and_clock_fail_closed(self):
        args = {"key":"n","delta":1}
        for duration in (False, True, 0, -1, 86401, 2.5, float("nan"), float("inf"), "10", None):
            with self.assertRaises(ValueError):
                self.broker.issue(self.a,"counter.add",args,ttl_seconds=duration)
        base=1_700_000_000_000_000_000
        issuer=DurableBroker(self.db,clock_ns=lambda:base)
        token=issuer.issue(self.a,"counter.add",args,ttl_seconds=1)
        invalid=DurableBroker(self.db,clock_ns=lambda:float("nan"))
        with self.assertRaises(ValueError):
            invalid.issue(self.a,"counter.add",args,ttl_seconds=1)
        denied=invalid.execute(self.a,token,"counter.add",args,"invalid")
        self.assertFalse(denied.applied)
        self.assertEqual(denied.reason,"clock_invalid")
        self.assertIsNone(self.broker.read_state(self.a,"n"))
        self.assertTrue(issuer.execute(self.a,token,"counter.add",args,"valid").applied)

    def test_observed_clock_rollback_never_revives_expired_grant(self):
        base=1_700_000_000_000_000_000
        args={"key":"n","delta":1}
        issuer=DurableBroker(self.db,clock_ns=lambda:base)
        token=issuer.issue(self.a,"counter.add",args,ttl_seconds=1)
        expired=DurableBroker(self.db,clock_ns=lambda:base+1_000_000_000)
        self.assertEqual(expired.execute(self.a,token,"counter.add",args,"expired").reason,
                         "expired_grant")
        rolled_back=DurableBroker(self.db,clock_ns=lambda:base+10)
        self.assertEqual(rolled_back.execute(self.a,token,"counter.add",args,"rollback").reason,
                         "clock_rollback")
        with self.assertRaises(ValueError):
            rolled_back.issue(self.a,"counter.add",args,ttl_seconds=1)
        self.assertIsNone(self.broker.read_state(self.a,"n"))
        # Administrative revocation remains available despite clock rollback.
        self.assertTrue(rolled_back.revoke(self.a,token))

    def test_default_expiry_and_maximum_duration(self):
        base=1_700_000_000_000_000_000
        args={"key":"n","delta":1}
        issuer=DurableBroker(self.db,clock_ns=lambda:base)
        default=issuer.issue(self.a,"counter.add",args)
        maximum=issuer.issue(self.a,"counter.add",args,ttl_seconds=86400)
        now=DurableBroker(self.db,clock_ns=lambda:base+300_000_000_000)
        self.assertEqual(now.execute(self.a,default,"counter.add",args,"default").reason,
                         "expired_grant")
        later=DurableBroker(self.db,clock_ns=lambda:base+86_400_000_000_000-1)
        self.assertTrue(later.execute(self.a,maximum,"counter.add",args,"max").applied)

    def test_schema_v1_migration_revokes_previous_unbounded_grants(self):
        import hashlib
        import hmac
        prior = Path(self.tmp.name) / "legacy.sqlite3"
        secret = b"x" * 32
        token = "A" * 43
        packed = json.dumps(token,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()
        token_tag = hmac.new(secret,b"grant\0"+packed,hashlib.sha256).hexdigest()
        args = {"key":"n","delta":1}
        with sqlite3.connect(prior) as conn:
            conn.executescript("""
            CREATE TABLE broker_meta(singleton INTEGER PRIMARY KEY,secret BLOB NOT NULL);
            CREATE TABLE tasks(principal TEXT NOT NULL,task TEXT NOT NULL,closed INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY(principal,task));
            CREATE TABLE grants(token_tag TEXT PRIMARY KEY,principal TEXT NOT NULL,task TEXT NOT NULL,
                tool TEXT NOT NULL,argument_tag TEXT NOT NULL,status TEXT NOT NULL);
            PRAGMA user_version=1;
            """)
            conn.execute("INSERT INTO broker_meta VALUES(1,?)",(secret,))
            conn.execute("INSERT INTO tasks VALUES(?,?,0)",(self.a.principal,self.a.task))
            conn.execute("INSERT INTO grants VALUES(?,?,?,?,?,'active')",
                         (token_tag,self.a.principal,self.a.task,"counter.add","old"))
        base=1_700_000_000_000_000_000
        b=DurableBroker(prior,clock_ns=lambda:base)
        self.assertEqual(b.execute(self.a,token,"counter.add",args,"old").reason,"inactive_grant")
        new=b.issue(self.a,"counter.add",args,ttl_seconds=1)
        self.assertTrue(b.execute(self.a,new,"counter.add",args,"new").applied)
        with sqlite3.connect(prior) as conn:
            self.assertEqual(conn.execute("PRAGMA user_version").fetchone()[0],2)
            self.assertEqual(conn.execute("SELECT status,expires_at_ns FROM grants WHERE token_tag=?",
                                          (token_tag,)).fetchone(),("revoked",0))

    def test_durable_audit_is_metadata_only(self):
        args={"key":"private-key-123","value":"SENSITIVE-ARGUMENT-456"}
        token=self.broker.issue(self.a,"record.set",args)
        self.assertTrue(self.broker.execute(self.a,token,"record.set",args,"private-request-789").applied)
        self.assertFalse(self.broker.execute(self.a,token,"record.set",args,"replay").applied)
        events=DurableBroker(self.db).audit_events()
        blob=json.dumps(events)
        for raw in (token,"private-key-123","SENSITIVE-ARGUMENT-456","private-request-789",
                    "alice","task-a"):
            self.assertNotIn(raw,blob)
        self.assertTrue(all("event" in e and "outcome" in e and "event_id" in e for e in events))
        self.assertEqual([e["outcome"] for e in events if e["event"]=="execute"],["applied","denied"])


if __name__ == "__main__":
    unittest.main()

