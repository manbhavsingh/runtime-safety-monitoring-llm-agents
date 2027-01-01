"""Runnable V6 application simulation; all state is fictional and disposable.

A trusted host constructs the session and explicitly approves an exact call.
The proposal supplies only a tool name, arguments, and request ID. There is
no network service, real notification sender, or model exposed to the control
plane. This illustrates integration; it is not identity authentication.
"""
import argparse
from dataclasses import dataclass
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from durable_broker import DurableBroker, Scope


@dataclass
class DemoClock:
    """Controlled epoch nanoseconds, injected only by the trusted test host."""
    now: int = 1_700_000_000_000_000_000

    def __call__(self):
        return self.now

    def advance_seconds(self, seconds):
        if type(seconds) is not int or seconds < 0:
            raise ValueError("nonnegative integer seconds required")
        self.now += seconds * 1_000_000_000


@dataclass(frozen=True)
class TrustedSession:
    """Established by the fictional host, never from a model proposal."""
    scope: Scope


@dataclass(frozen=True)
class ToolProposal:
    tool: str
    arguments: dict
    request_id: str


class DemoHost:
    """Trusted-side adapter for the synthetic application.

    The approval and session methods are intentionally separate from dispatch.
    Never expose these control-plane methods to an untrusted model. A real
    deployment would supply authenticated principal/task context and independent
    human or policy authorization; the demo uses fixed fictional identities.
    """
    def __init__(self, database, clock):
        self._broker = DurableBroker(database, clock_ns=clock)

    def open_session(self, principal, task):
        session = TrustedSession(Scope(principal, task))
        if not self._broker.open_task(session.scope):
            raise ValueError("task not active")
        return session

    def approve(self, session, proposal, *, confirmed, ttl_seconds=300):
        # 'confirmed' is supplied only by the trusted host in this example.
        if confirmed is not True:
            return None
        return self._broker.issue(session.scope, proposal.tool, proposal.arguments,
                                  ttl_seconds=ttl_seconds)

    def dispatch(self, session, grant, proposal):
        # The trusted session, not proposal text, determines authorization scope.
        return self._broker.execute(session.scope, grant, proposal.tool,
                                    proposal.arguments, proposal.request_id)

    def revoke(self, session, grant):
        return self._broker.revoke(session.scope, grant)

    def read_state(self, session, item_key):
        return self._broker.read_state(session.scope, item_key)

    def audit_events(self):
        return self._broker.audit_events()


_EXPECTED = {
    "no_explicit_approval": (False, "malformed_request"),
    "wrong_principal": (False, "unknown_grant"),
    "wrong_task": (False, "unknown_grant"),
    "wrong_tool": (False, "scope_mismatch"),
    "wrong_arguments": (False, "scope_mismatch"),
    "approved_record_update": (True, "committed"),
    "replay_after_restart": (False, "inactive_grant"),
    "unregistered_notification_delivery": (False, "malformed_request"),
    "approved_notification_intent": (True, "committed"),
    "revoked_grant": (False, "inactive_grant"),
    "expired_grant_after_restart": (False, "expired_grant"),
}


def run_demo():
    """Run real broker calls in a fresh temporary SQLite database."""
    with TemporaryDirectory(prefix="v6-simulator-") as directory:
        database = Path(directory) / "simulated.sqlite3"
        clock = DemoClock()
        host = DemoHost(database, clock)
        approved_session = host.open_session("fictional-alice", "fictional-case-1")
        other_principal = host.open_session("fictional-bob", "fictional-case-1")
        other_task = host.open_session("fictional-alice", "fictional-case-2")
        outcomes = []

        def record(name, response):
            outcomes.append({"scenario": name, "applied": response.applied,
                             "reason": response.reason})

        case_key = "fictional-case-status"
        approved = ToolProposal("record.set",
                                {"key": case_key, "value": {"status": "resolved"}},
                                "case-approval-request")
        denied = host.approve(approved_session, approved, confirmed=False)
        record("no_explicit_approval", host.dispatch(approved_session, denied, approved))

        # Independent explicit trusted approval for just the proposed update.
        case_grant = host.approve(approved_session, approved, confirmed=True)
        record("wrong_principal", host.dispatch(other_principal, case_grant, approved))
        record("wrong_task", host.dispatch(other_task, case_grant, approved))
        wrong_tool = ToolProposal("counter.add", {"key": case_key, "delta": 1}, "wrong-tool")
        record("wrong_tool", host.dispatch(approved_session, case_grant, wrong_tool))
        changed = ToolProposal("record.set",
                               {"key": case_key, "value": {"status": "unapproved-change"}},
                               "modified-case")
        record("wrong_arguments", host.dispatch(approved_session, case_grant, changed))
        record("approved_record_update", host.dispatch(approved_session, case_grant, approved))

        # A new broker instance uses durable state, not the old object's memory.
        host = DemoHost(database, clock)
        replay = ToolProposal(approved.tool, approved.arguments, "new-request-after-restart")
        record("replay_after_restart", host.dispatch(approved_session, case_grant, replay))

        # The host approves ONLY a local fictional notification intent.
        # There is no registered notification-delivery tool.
        intent_key = "fictional-notification-intent"
        intent = {"kind": "notification_intent",
                  "recipient": "fictional-recipient",
                  "message": "Fictional status update",
                  "delivery": "not_performed"}
        proposal = ToolProposal("record.set", {"key": intent_key, "value": intent}, "draft")
        notification_grant = host.approve(approved_session, proposal, confirmed=True)
        unsupported = ToolProposal("notification.send", {"intent": intent}, "delivery-attempt")
        record("unregistered_notification_delivery",
               host.dispatch(approved_session, notification_grant, unsupported))
        record("approved_notification_intent",
               host.dispatch(approved_session, notification_grant, proposal))

        revoke_grant = host.approve(approved_session, changed, confirmed=True)
        revoke_confirmed = host.revoke(approved_session, revoke_grant)
        record("revoked_grant", host.dispatch(approved_session, revoke_grant, changed))

        expiry_grant = host.approve(approved_session, changed, confirmed=True, ttl_seconds=1)
        clock.advance_seconds(1)
        host = DemoHost(database, clock)
        record("expired_grant_after_restart", host.dispatch(approved_session, expiry_grant, changed))

        final_state = {
            "approved_case": host.read_state(approved_session, case_key),
            "notification_intent": host.read_state(approved_session, intent_key),
            "wrong_principal_case": host.read_state(other_principal, case_key),
            "wrong_task_case": host.read_state(other_task, case_key),
        }
        events = host.audit_events()
        event_json = json.dumps(events)
        raw_values = (case_grant, notification_grant, revoke_grant, expiry_grant,
                      "fictional-alice", "fictional-bob", "fictional-case-1",
                      "fictional-case-2", "fictional-case-status", "case-approval-request",
                      "fictional-notification-intent", "fictional-recipient",
                      "Fictional status update", "unapproved-change")
        allowed_fields = {"event_id", "timestamp_ns", "event", "outcome", "reason",
                          "principal_tag", "task_tag", "grant_tag", "request_tag", "tool"}
        audit = {
            "event_count": len(events),
            "execute_applied": sum(event["event"] == "execute" and event["outcome"] == "applied"
                                   for event in events),
            "execute_denied": sum(event["event"] == "execute" and event["outcome"] == "denied"
                                  for event in events),
            "metadata_only": (all(set(event) == allowed_fields for event in events)
                              and all(raw not in event_json for raw in raw_values)),
        }
        observed = {row["scenario"]: (row["applied"], row["reason"]) for row in outcomes}
        passed = (observed == _EXPECTED and revoke_confirmed and
                  final_state == {"approved_case": {"status": "resolved"},
                                  "notification_intent": intent,
                                  "wrong_principal_case": None,
                                  "wrong_task_case": None} and
                  audit["metadata_only"] and
                  audit["execute_applied"] == 2 and audit["execute_denied"] == 9)
        # Never return the database path, authorization tokens, or raw audit events.
        return {"simulation_only": True, "passed": passed, "scenarios": outcomes,
                "final_state": final_state, "audit": audit}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="emit fictional results as JSON")
    args = parser.parse_args(argv)
    result = run_demo()
    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        print("Simulation only: trusted approvals for fictional SQLite records")
        for row in result["scenarios"]:
            decision = "APPLIED" if row["applied"] else "DENIED"
            print(f"{row['scenario']:<38} {decision:<7} {row['reason']}")
        print("No external delivery: notification intent remains a local record.")
        print(f"Final fictional case: {result['final_state']['approved_case']}")
        print(f"Audit: {result['audit']['execute_applied']} applied, "
              f"{result['audit']['execute_denied']} denied execution attempts; "
              f"metadata-only check={result['audit']['metadata_only']}")
        print("PASS" if result["passed"] else "FAIL")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

