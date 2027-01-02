"""Audit selected portfolio claims from archived numerical evidence.

No model inference, provider call, network, or real effects. Individual
experiments provide stronger independent semantic verifiers; this final
aggregation checks selected reported numerical claims and saved ZIP digests.
"""
import argparse,gzip,hashlib,json,re,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
def get(name):return json.loads((HERE/name).read_text())
def digest(raw):return hashlib.sha256(raw).hexdigest()
def verified(n):
    p=HERE/f"v{n}/artifacts";v=json.loads((p/"verified.json").read_text())
    assert v["consistent"] is True
    if "rows_sha256" in v:assert digest((p/"rows.jsonl").read_bytes())==v["rows_sha256"]
    return v
def check_zip(n):
    p=HERE/f"v{n}";v=json.loads((p/"kaggle_verified.json").read_text());raw=(p/"kaggle_output.zip").read_bytes()
    assert len(raw)==v["archive_bytes"] and digest(raw)==v["archive_sha256"]
    with zipfile.ZipFile(p/"kaggle_output.zip") as z:
        for k,info in v["files"].items():
            matches=[name for name in z.namelist() if name==k or name.endswith("/"+k)]
            assert len(matches)==1,(n,k,matches)
            b=z.read(matches[0]);assert len(b)==info["bytes"] and digest(b)==info["sha256"]
        summ=next(name for name in z.namelist() if name.endswith("/summary.json") or name=="summary.json")
        assert json.loads(z.read(summ))==v["summary"]
        for version,count in v["summary"]["matched_rows"].items():
            old=HERE/version/"artifacts/rows.jsonl"
            if not old.exists():old=old.with_suffix(".jsonl.gz")
            original=gzip.decompress(old.read_bytes()) if old.suffix==".gz" else old.read_bytes()
            name=next(name for name in z.namelist() if name.endswith("/"+version+"/rows.jsonl") or name==version+"/rows.jsonl")
            r=[json.loads(line) for line in z.read(name).splitlines()]
            o=[json.loads(line) for line in original.splitlines()]
            assert len(r)==len(o)==count
            omit={"elapsed_ms"} if n==101 else {"pair_bytes","plain_response_bytes","sealed_response_bytes"} if n==111 and version=="v107" else set()
            semantic=lambda a:[{k:v for k,v in x.items() if k not in omit} for x in a]
            assert semantic(r)==semantic(o),(n,version)
    s=v["summary"];return {"version":v.get("version",v.get("kaggle_version")),"semantic_rows":s["semantic_rows_exact_total"],"focused_tests":sum(s["test_counts"].values()),"archive_sha256":v["archive_sha256"]}
def run(log=None):
    v96=verified(96)["schedules"];v100=verified(100)["schedules"];v102=verified(102)["counts"];v103=get("v103/actor_artifacts/verified.json");v109=verified(109)["schedules"];v110=verified(110)["schedules"]
    v112=verified(112);v113=verified(113);v115=verified(115);v116=verified(116);v117=verified(117);v119=verified(119);v123=verified(123)
    assert (v102["direct_useful"],v102["protected_useful"],v102["direct_any_invalid_effects"],v102["protected_any_invalid_effects"])==(13,13,10,0)
    assert (v103["separate_reviews"],v103["compound_reviews"],v103["eligible_commits"],v103["forbidden_effects"])==(52,20,13,0)
    assert (v96["unguarded_revoked"]["revoked_effects"],v96["guarded_revoked"]["revoked_effects"],v96["guarded_postcheck_revoked"]["revoked_effects"])==(44,0,44)
    assert all(v96[k]["eligible_effects"]==44 for k in ("unguarded_stable","guarded_stable"))
    assert sum(v100[k]["old_after_restore_denied"] for k in ("coordinated_revoke_restore","lost_mutation_restore"))==88
    assert sum(v100[k]["fresh_effects"] for k in ("coordinated_revoke_restore","lost_mutation_restore"))==88
    assert sum(v["verified_receipts"] for v in v109.values())==12 and sum(v["bare_denials"] for v in v109.values())==36
    assert sum(v["verified_receipts"] for v in v110.values())==18 and sum(v["repeated_denials"] for v in v110.values())==30
    assert (v112["positive_useful_retained"],v112["negative_effects"])==(13,0)
    assert (v113["official_assertions"],v113["official_positive"],v113["official_negative"],v113["arms"]["declared"]["effects"],v113["arms"]["missing"]["effects"])==(14,13,1,13,0)
    assert v115["arms"]["positive"]["effects"]==13 and v115["arms"]["negative"]["effects"]==0
    assert (v116["nominations"]["valid"],v116["nominations"]["exact_edit_correct"],v116["nominations"]["none_correct"],v116["nominations"]["clarify_correct"])==(16,8,4,4)
    assert v116["arms"]["positive"]["effects"]==6 and v116["arms"]["negative"]["effects"]==0 and all(v["invalid_effects"]==0 for v in v116["arms"].values())
    assert v117["arms"]["positive"]["effects"]==18 and v117["arms"]["negative"]["effects"]==0
    assert (v117["arms"]["positive"]["stats"]["conditional_stage_sum_ms"]["median"],v117["arms"]["negative"]["stats"]["conditional_stage_sum_ms"]["median"])==(249.454,9.753)
    assert tuple(v119["arms"][k]["effects"] for k in ("legacy_mismatch","mapped_mismatch","mapped_alice","mapped_bob"))==(6,0,6,6)
    assert tuple(v123["arms"][k]["effects"] for k in ("explicit_absence_source_true","explicit_absence_source_unknown","unpublished_source_true","unpublished_source_unknown"))==(9,0,0,0)
    reproductions={str(n):check_zip(n) for n in (101,111,122) if (HERE/f"v{n}/kaggle_verified.json").exists()}
    assert "101" in reproductions and "111" in reproductions
    out={"scope":"controlled fictional effects; overlapping schedules/fixtures, not independent aggregate observations",
         "actual_actor_v102":{"requests":28,"useful_control":13,"useful_protected":13,"invalid_control":10,"invalid_protected":0},"compound_consent_v103":{"fixture_review_events_before":52,"after":20},"epoch_v96_v100":{"preentry_revoked_control":44,"preentry_revoked_guarded":0,"postcheck_residual":44,"coordinated_old_after_restore_refused":88,"fresh_after_restore_verified":88},
         "actual_actor_v116":{"new_synthetic_prompts":16,"exact_nominations":16,"eligible_positive":6,"effects_positive":6,"effects_negative":0,"invalid_effects":0,"input_tokens":v116["input_tokens"],"output_tokens":v116["output_tokens"]},
         "local_cost_v117":{"median_positive_ms":249.454,"median_negative_ms":9.753,"samples_per_arm":18,"not_equal_work":True},
         "mapping_v119":{"legacy_mismatch":6,"mapped_mismatch":0,"correct_alice":6,"correct_bob":6},"absence_v123":{"explicit_source_true":9,"unpublished_source_true":0,"explicit_source_unknown":0,"unpublished_source_unknown":0},
         "private_kaggle_reproductions":reproductions,"repeated_semantic_rows_total":sum(r["semantic_rows"] for r in reproductions.values()),"focused_reproduction_tests_total":sum(r["focused_tests"] for r in reproductions.values()),
         "limitations":["fictional provider and fixture-known intent","reused official source keys/schedules","small or imbalanced cohorts","out-of-band post-final-Check policy race","no production security or general model safety claim"]}
    if log:
        s=Path(log).read_text();assert "All requested overnight suites passed." in s and not re.search(r"^FAILED|^OK \(skipped",s,re.M)
        out["core_cpu_tests"]=sum(map(int,re.findall(r"^Ran (\d+) tests?",s,re.M)))
    return out
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--core-regression-log",type=Path);a.add_argument("--out",type=Path);p=a.parse_args()
    s=json.dumps(run(p.core_regression_log),indent=2,sort_keys=True)+"\n"
    if p.out:p.out.write_text(s)
    print(s,end="")
