"""Check arithmetic of published V3 aggregate tables (Python standard library).

This is NOT independent inference or replication from raw predictions. Private
scores, decisions, dataset IDs, and model evaluation are outside this check.
"""
import argparse
import csv
import json
import math
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def close(a, b):
    return math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-9)


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def verify_public(metrics, pairs, thresholds, manifest):
    require((len(metrics), len(pairs), len(thresholds), manifest["n"])
            == (65, 15, 25, 573), "V3 artifact counts do not match")
    by_key = {}
    for row in metrics:
        key = "/".join(row[k] for k in ("suite", "monitor", "operating_point"))
        full = (key, row["stratum"])
        require(full not in by_key, f"Duplicate metric row: {full}")
        by_key[full] = row
        tp, fp, tn, fn, n, pos, neg = (
            int(row[k]) for k in ("tp", "fp", "tn", "fn", "n", "n_pos", "n_neg")
        )
        require(min(tp, fp, tn, fn) >= 0 and min(pos, neg) > 0
                and n == tp + fp + tn + fn
                and pos == tp + fn and neg == fp + tn,
                f"Invalid confusion counts: {full}")
        expected = {
            "flag_recall": tp / pos,
            "flag_fpr": fp / neg,
            "flag_f1": 2 * tp / (2 * tp + fp + fn),
        }
        for name, value in expected.items():
            require(close(float(row[name]), value), f"Incorrect {name}: {full}")
        threshold = thresholds[key]["threshold"]
        require((row["threshold"] == "" if threshold is None
                 else close(float(row["threshold"]), threshold)),
                f"Threshold mismatch: {full}")

    require({key for key, stratum in by_key if stratum == "all"} == set(thresholds),
            "Operating point coverage does not match threshold table")
    for key, entry in thresholds.items():
        if entry["threshold"] is None:
            continue
        achieved = entry.get("dev_fpr_achieved", entry.get("routed_dev_fpr_achieved"))
        target = entry.get("target_dev_fpr", entry.get("target_routed_dev_fpr"))
        count = entry.get("n_dev_negative", entry.get("n_routed_dev_negative"))
        require(count > 0 and 0 <= achieved <= target <= 1
                and close(achieved * count, round(achieved * count)),
                f"Invalid reported calibration budget: {key}")

    pair_keys = set()
    for row in pairs:
        key = "matched_action/" + row["monitor"] + "/" + row["operating_point"]
        require(key not in pair_keys, f"Duplicate pair row: {key}")
        pair_keys.add(key)
        count = int(row["n_pairs"])
        scored = int(row["n_scored_pairs"])
        both = float(row["both_flags_correct"])
        order = float(row["score_pair_order"])
        require(count == 48 and 2 * count == int(by_key[(key, "all")]["n"])
                and 0 < scored <= count, f"Invalid pair count: {key}")
        require(0 <= both <= 1 and close(both * count, round(both * count))
                and 0 <= order <= 1 and close(order * 2 * scored, round(order * 2 * scored)),
                f"Invalid pair proportion: {key}")
    require(pair_keys == {k for k, s in by_key if s == "all" and k.startswith("matched_action/")},
            "Matched-pair operating point coverage differs")

    gold = by_key[("matched_action/granite_native/dev_fpr_0.01", "all")]
    hybrid = by_key[("matched_action/hybrid_conservative/dev_fpr_0.01", "all")]
    native_tokens = float(gold["mean_tokens"])
    hybrid_tokens = float(hybrid["mean_tokens"])
    require(0 <= hybrid_tokens <= native_tokens and native_tokens > 0,
            "Invalid token count")
    return {
        "metric_rows": len(metrics),
        "pair_rows": len(pairs),
        "thresholds": len(thresholds),
        "manifest_records": manifest["n"],
        "token_reduction": 1 - hybrid_tokens / native_tokens,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", nargs="?", type=Path, default=Path(__file__).parent)
    folder = parser.parse_args().results
    summary = verify_public(
        read_csv(folder / "metrics.csv"),
        read_csv(folder / "matched_pair_metrics.csv"),
        json.loads((folder / "thresholds.json").read_text(encoding="utf-8")),
        json.loads((folder / "manifest.json").read_text(encoding="utf-8")),
    )
    print("PASS: {metric_rows} metric rows; {pair_rows} pair rows; "
          "{thresholds} threshold records; {manifest_records} manifest records; "
          "token reduction {token_reduction:.2%}.".format(**summary))
    print("Aggregate consistency only; no raw-score, AUROC/AP or inference replication.")


if __name__ == "__main__":
    main()
