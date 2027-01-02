"""A disposable end-to-end HTTP demonstration using only fictional SQLite state."""
import argparse
import http.client
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

from application_demo import DemoClock
from durable_broker import DurableBroker, Scope
from gateway import Gateway, make_server


def run_demo():
    with TemporaryDirectory(prefix="v8-gateway-demo-") as directory:
        clock = DemoClock()
        broker = DurableBroker(Path(directory) / "demo.sqlite3", clock_ns=clock)
        gateway = Gateway(broker, monotonic=lambda: clock.now / 1e9)
        scope = Scope("demo-principal", "demo-task")
        token = gateway.open_session(scope)
        other = gateway.open_session(Scope("other-demo", "demo-task"))
        server = make_server(gateway)
        thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True)
        thread.start()
        observations = []
        marker_values = [token, other, scope.principal, scope.task]
        args = {"key": "demo-counter", "delta": 1}

        def approve(ttl=300):
            grant = gateway.approve(token, "counter.add", args, confirmed=True, ttl_seconds=ttl)
            marker_values.append(grant)
            return grant

        def case(name, expected_status, expected_reason, grant, *, bearer=token,
                 tool="counter.add", arguments=None):
            request_id = "fixture-" + name
            marker_values.append(request_id)
            payload = {"grant": grant, "tool": tool,
                       "arguments": args if arguments is None else arguments,
                       "request_id": request_id}
            headers = {"Content-Type": "application/json"}
            if bearer is not None:
                headers["Authorization"] = "Bearer " + bearer
            connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=10)
            try:
                connection.request("POST", "/v1/execute", body=json.dumps(payload), headers=headers)
                response = connection.getresponse()
                data = json.loads(response.read())
                observed = {"scenario": name, "status": response.status, **data}
            finally:
                connection.close()
            if (observed["status"], observed["reason"], observed["applied"]) != (
                    expected_status, expected_reason, expected_status == 200):
                raise AssertionError("unexpected result for " + name)
            observations.append(observed)

        try:
            first = approve()
            case("absent-grant", 403, "malformed_request", None)
            case("unauthenticated", 401, "unauthenticated", first, bearer=None)
            case("different-principal", 403, "unknown_grant", first, bearer=other)
            case("changed-arguments", 403, "scope_mismatch", first,
                 arguments={"key": "demo-counter", "delta": 2})
            case("approved-first", 200, "committed", first)
            case("replay", 403, "inactive_grant", first)
            revoked = approve()
            if not gateway.revoke(token, revoked):
                raise AssertionError("revocation failed")
            case("revoked", 403, "inactive_grant", revoked)
            expired = approve(ttl=1)
            clock.advance_seconds(1)
            case("expired", 403, "expired_grant", expired)
            second = approve()
            case("unregistered-tool", 403, "malformed_request", second, tool="not.registered")
            case("approved-second", 200, "committed", second)
            value = broker.read_state(scope, "demo-counter")
            audit = broker.audit_events()
            metadata_only = all(marker not in json.dumps(audit) for marker in marker_values)
            applied = sum(row["applied"] for row in observations)
            audit_applied = sum(event["event"] == "execute" and event["outcome"] == "applied"
                                for event in audit)
            assert value == applied == audit_applied == 2 and metadata_only
            assert broker.read_state(Scope("other-demo", "demo-task"), "demo-counter") is None
            return {"status": "PASS", "final_counter": value, "applied_count": applied,
                    "denied_count": len(observations) - applied, "audit_applied": audit_applied,
                    "metadata_only": metadata_only, "observations": observations}
        finally:
            server.shutdown()
            thread.join(timeout=5)
            server.server_close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    result = run_demo()
    if args.json:
        print(json.dumps(result, sort_keys=True, indent=2))
    else:
        for row in result["observations"]:
            print(f"{row['scenario']:24} HTTP {row['status']}  {row['reason']}")
        print(f"PASS: {result['applied_count']} applied, {result['denied_count']} denied; "
              f"final fictional counter {result['final_counter']}")


if __name__ == "__main__":
    main()
