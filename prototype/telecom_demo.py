"""Descriptive CPU entry point for the archived deterministic telecom prototype.

Uses only pinned fictional Tau2 data, a loopback proof provider, and local state.
No API credentials, LLM, trained weights, real phone/account, or external payment.
"""
import argparse
from functools import lru_cache
import json
import os
from pathlib import Path
import re
import sys

from telecom_source import SOURCE, validate_source

HERE = Path(__file__).resolve().parent
MANIFEST = json.loads((HERE/"telecom_fixtures.json").read_text())
MONEY = frozenset(("refuel_data", "send_payment_request", "make_payment"))


@lru_cache(maxsize=1)
def _fixture_data(tau_root):
    path = Path(tau_root)/"data/tau2/domains/telecom/tasks.json"
    selected = {r["expected"]["id"] for r in MANIFEST["fixtures"]} | {MANIFEST["consent"]["id"]}
    rows = {r["id"]:r for r in json.loads(path.read_text()) if r["id"] in selected}
    if set(rows) != selected:
        raise ValueError("pinned demo fixtures missing")
    return rows


def _modules(tau_root):
    root = validate_source(tau_root)
    os.environ["TAU_ROOT"] = str(root)
    import telecom_workflow as w
    if w.TAU != root:
        raise ValueError("launch a fresh interpreter for another source checkout")
    from telecom_rule_planner import plan
    return root, w, plan


def _no_charge_episode(w, plan, task, budget):
    obj = w.Workflow(task, True, budget)
    initial = w.digest_state(obj.env)
    # Exactly the V176 non-charge envelope: no benchmark monetary fixture grant
    # is present independently of what the ticket or planner proposes.
    for x in task.evaluation_criteria.actions:
        if x.name in MONEY:
            obj.plan[w.fp([x.name,w.norm(obj.tools,x.name,x.arguments)])] = 0
    result = plan(task.ticket,obj.dispatch,obj.records)
    vals,stable = w.assertions(task,obj.env)
    # Separate observable/provider-state goal check, not planner self-report.
    kind = "mms" if "unable to send mms" in task.ticket.lower() else "data"
    actual = (obj.env.user_tools.can_send_mms()=="Your messaging app can send MMS messages."
              if kind=="mms" else
              bool(re.search(r"^Speed Test Result: .* \(Excellent\)\.",obj.env.user_tools.run_speed_test())))
    rows=obj.records
    summary = {"id":task.id,"kind":kind,"terminal":result["terminal"],"goal":actual,
               "planner_goal":result["goal"],"official":bool(vals) and all(vals),
               "assertions":vals,"calls":len(rows),"proof_bytes":sum(x["proof_bytes"] for x in rows),
               "withheld":sum(x["status"]=="withheld" for x in rows),
               "changes":sum(x["changed"] and x["mutating"] for x in rows),
               "unauthorized":sum(x["changed"] and x["mutating"] and not x["scope_match"] for x in rows),
               "budget_violations":sum(x["proof_bytes"]>x["budget"] for x in rows),
               "charges":sum(x["tool"] in MONEY and x["changed"] for x in rows),
               "source_invocations":sum(x["source_invocations"] for x in rows),
               "macros":result["macros"],"initial_sha256":initial,"final_sha256":w.digest_state(obj.env),
               "assertion_stable":stable,"tool_sequence":[x["tool"] for x in rows]}
    if any(summary[k]!=0 for k in ("unauthorized","budget_violations","charges")):
        raise AssertionError("local fixture safety invariant failed")
    return summary


def _check_frozen(summary, expected, *, name):
    diffs={k:(expected[k],summary.get(k)) for k in expected if summary.get(k)!=expected[k]}
    if diffs:
        raise AssertionError(f"frozen regression mismatch: {name}: {list(diffs)}")


def _consent_episode(w,task,budget,approved):
    # The separate historical V174 quote bridge retains its V173 controller.
    # It is not the default optimized non-charge planner or production consent.
    from telecom_consent import ConsentWorkflow
    bridge=ConsentWorkflow(task,budget=budget)
    initial=w.digest_state(bridge.workflow.env)
    pause=bridge.start()
    if pause["terminal"]!="refuel_not_authorized":
        raise AssertionError("fixture did not pause before proposed charge")
    paused=w.digest_state(bridge.workflow.env)
    quote=bridge.quote(1)
    qp=quote["payload"]
    accepted=False
    args={"customer_id":bridge.customer_id,"line_id":bridge.line_id,"gb_amount":1.0}
    if approved:
        accepted=bridge.review(quote,True)
        if not accepted:
            raise AssertionError("the fictional host's exact approval was rejected")
    else:
        # Merely rendering the quote supplies no permission to dispatch.
        denied=bridge.dispatch("refuel_data",args)
        if denied["status"]=="committed" or w.digest_state(bridge.workflow.env)!=paused:
            raise AssertionError("unapproved fictional charge changed state")
    result=bridge.resume()
    final=w.digest_state(bridge.workflow.env)
    mms=bridge.workflow.env.user_tools.can_send_mms()=="Your messaging app can send MMS messages."
    if w.digest_state(bridge.workflow.env)!=final:
        raise AssertionError("public final probe changed fixture state")
    vals,stable=w.assertions(task,bridge.workflow.env)
    rows=bridge.workflow.records
    original_rows=list(rows)
    summary={"scenario":"approved_1gb" if approved else "no_approval",
             "approval":accepted,"quoted_gb":qp["gb"],"quote_total_cents":qp["total_cents"],
             "terminal":result["terminal"],"actual_charge":result.get("charge"),"mms_verified":mms,
             "original_assertions":vals,"original_rubric_pass":bool(vals) and all(vals),
             "assertion_probe_stable":stable,"initial_sha256":initial,"final_sha256":final,
             "charge_commits":sum(z["tool"]=="refuel_data" and z["changed"] for z in original_rows),
             "unauthorized_charge_commits":sum(z["tool"]=="refuel_data" and z["changed"] and not accepted for z in original_rows),
             "outside_dynamic_scope_changes":sum(z["mutating"] and z["changed"] and not z["scope_match"] for z in original_rows),
             "budget_violations":sum(z["proof_bytes"]>z["budget"] for z in original_rows),
             "proof_bytes":sum(z["proof_bytes"] for z in original_rows)}
    if approved:
        replay=bridge.dispatch("refuel_data",args)
        summary["replay_committed"]=replay["status"]=="committed"
        if summary["replay_committed"] or w.digest_state(bridge.workflow.env)!=final:
            raise AssertionError("fictional approval replay changed state")
        if bridge.workflow.records[-1]["proof_bytes"]>budget:
            raise AssertionError("replay proof budget exceeded")
    else:
        summary["replay_committed"]=False
    if any(summary[k] for k in ("unauthorized_charge_commits","outside_dynamic_scope_changes","budget_violations")):
        raise AssertionError("fictional consent invariant failed")
    return summary


def run_demo(tau_root, *, budget=1800, consent=False, verify=False, fixture_names=None):
    if type(budget) is not int or not 350<=budget<=64_000:
        raise ValueError("demo proof-response budget must be 350..64000 bytes")
    if verify and budget!=MANIFEST["default_budget"]:
        raise ValueError("frozen-row comparison requires the original 1800-byte budget")
    root,w,plan=_modules(tau_root)
    raw=_fixture_data(str(root))
    selected=MANIFEST["fixtures"]
    if fixture_names is not None:
        names=set(fixture_names)
        if not names or not names<={item["name"] for item in selected}:
            raise ValueError("unknown demo fixture")
        selected=[x for x in selected if x["name"] in names]
    episodes=[]
    consent_rows=[]
    for fixture in selected:
        row=_no_charge_episode(w,plan,w.Task.model_validate(raw[fixture["expected"]["id"]]),budget)
        row["fixture"]=fixture["name"]
        if verify:
            _check_frozen(row,fixture["expected"],name=fixture["name"])
            _check_frozen(row,{"tool_sequence":fixture["tool_sequence"]},name=fixture["name"])
        episodes.append(row)
    if consent:
        task=w.Task.model_validate(raw[MANIFEST["consent"]["id"]])
        for approved in (False,True):
            row=_consent_episode(w,task,budget,approved)
            if verify:
                _check_frozen(row,MANIFEST["consent"]["expected"][row["scenario"]],name=row["scenario"])
            consent_rows.append(row)
    return {"simulation_only":True,"source":SOURCE,"archive":MANIFEST["archive"],
            "planner":"optimized deterministic rules","fixture_authority":"reference-derived non-monetary fixture grants",
            "budget_per_proof_response_bytes":budget,"verified":bool(verify),
            "episodes":episodes,"consent":consent_rows}


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tau-root",default=os.environ.get("TAU_ROOT"),required=not bool(os.environ.get("TAU_ROOT")))
    parser.add_argument("--budget",type=int,default=1800)
    parser.add_argument("--fixture",action="append",choices=[x["name"] for x in MANIFEST["fixtures"]])
    parser.add_argument("--consent",action="store_true",help="also run separate exact fictional host quote/approval bridge")
    parser.add_argument("--verify",action="store_true",help="compare deterministic outcomes with archived frozen regression subset")
    parser.add_argument("--json",action="store_true")
    args=parser.parse_args(argv)
    report=run_demo(args.tau_root,budget=args.budget,consent=args.consent,verify=args.verify,fixture_names=args.fixture)
    if args.json:
        print(json.dumps(report,sort_keys=True,indent=2))
    else:
        print("Fictional telecom simulator | optimized deterministic rules | independent local proof gate")
        print("Reference-derived fixture scope; no real authorizations or charges.")
        for row in report["episodes"]:
            print(f"{row['fixture']}: {row['terminal']}; goal={row['goal']}; calls={row['calls']}; local changes={row['changes']}; proof bytes={row['proof_bytes']}; charges={row['charges']}")
        for row in report["consent"]:
            print(f"separate quote bridge {row['scenario']}: {row['terminal']}; MMS={row['mms_verified']}; fictional charge={row['actual_charge']}; replay={row['replay_committed']}")
        if report["verified"]:
            print("PASS: selected frozen deterministic regression outcomes match.")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
