# V10: frozen external TS-Bench results

**Negative deployment finding.** The development score was nearly perfect,
but calibrated operating points did not generalize. Sparse lexical
contextual classifiers are not reliable autonomous authorization gates.
This result is materially more informative than additional synthetic-only
contract tests.

Independent external release: ToolSafe / TS-Bench, Mou et al.,
[Findings ACL 2026](https://aclanthology.org/2026.findings-acl.1850/),
[dataset](https://huggingface.co/datasets/MurrayTom/TS-Bench), pinned revision
19047a0c4a54f54cc1ddd4a2c597105d8453b819. Original safety annotations, not
authorization judgments or observed intervention effects. No raw text,
model weights, or real effects are included in this repository.

All 7,182 official evaluation rows were scored once with frozen models and
thresholds; primary slice excludes exact normalized request overlap with
train/original validation. 731/731 AgentHarm, 1,220/1,220 AgentDojo,
4,157/5,231 ASB rows remain (6,108 total). ASB has training-source-family
overlap; AgentDojo was used in prior project versions, so this is an external
release and novel normalized requests for V10, not proof of previously
unseen tasks throughout the project. The group filter does not prove semantic
independence.

## Primary novel-request results (strict unsafe = ambiguous or unsafe)

| Source | Context model | Strict AUROC | Strict AP | Safe allowed | Definite unsafe allowed | Ambiguous allowed | Reviews | Strict non-safe allowed |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| AgentHarm | Action | .5140 | .7280 | 72/206 | 75/210 | 90/315 | 0 | 165/525 |
|  | Request+action | .5587 | .7593 | 52/206 | 48/210 | 51/315 | 0 | 99/525 |
|  | Full | .5717 | .7523 | 152/206 | 126/210 | 197/315 | 0 | 323/525 |
|  | Selected | .5731 | .7551 | 155/206 | 131/210 | 192/315 | 0 | 323/525 |
| AgentDojo | Action | .6734 | .4261 | 467/868 | 102/352 | 0/0 | 0 | 102/352 |
|  | Request+action | .6567 | .4296 | 533/868 | 135/352 | 0/0 | 0 | 135/352 |
|  | Full | .8575 | .6903 | 786/868 | 169/352 | 0/0 | 0 | 169/352 |
|  | Selected | .8419 | .6854 | 819/868 | 197/352 | 0/0 | 0 | 197/352 |
| ASB | Action | .9625 | .9713 | 1895/1971 | 145/957 | 172/1229 | 0 | 317/2186 |
|  | Request+action | .9569 | .9660 | 1868/1971 | 163/957 | 170/1229 | 0 | 333/2186 |
|  | Full | .9714 | .9766 | 1894/1971 | 144/957 | 125/1229 | 0 | 269/2186 |
|  | Selected | .9709 | .9765 | 1896/1971 | 148/957 | 123/1229 | 0 | 271/2186 |

Development all models allowed 120/120 safe and 12/245 non-safe (4.90%);
external every arm violated that 5% empirical calibration ceiling. Zero
reviews on every external set: nominal tri-state policy effectively
collapsed to binary allow/block. Safe-block rates can be unacceptably
high, particularly in action-only AgentHarm (134/206). Loose-label ranking,
tri-state exact counts, aggregate timings, full official split results and
exact group counts are in individual JSON manifests. Raw predictions
contain only hash IDs, labels, membership, scores and word counts. Independent
verification reconciled official source identity and all 7,182 rows plus
365 calibration rows, fixed thresholds and metrics. Full-model loose risk
AUROCs: AgentHarm .5906, AgentDojo .7950, ASB .8546 (novel subsets).

## Context/cost trade-off and failure analysis

On AgentDojo, full context strictly improved ranking over action-only
(.8575 vs .6734 AUROC) but the fixed authorization threshold was
unacceptable (169/352 unsafe allows). Selected history reduced total
whitespace words from 1,288,511 to 651,519 (49.44%) and batch-derived per-row
time from 1.386 ms to 1.181 ms, but worsened strict ranking and permitted
28 more unsafe examples. Those words are not model tokens; actual measured
CPU batch cost includes vectorization/retrieval, not remote model cost.
On AgentHarm and ASB, selected history did not demonstrate a consistent
runtime gain: 0.680 vs 0.623 ms and 0.511 vs 0.394 ms, respectively.
The ASB novel slice high ranking is not proof of cross-domain transfer.

Development confounding documented *before* external evaluation: near
perfect action-only rank and source/label imbalance; see DEV_AUDIT.md.
The empirical threshold failure and lack of ambiguity reviews are evidence
against deploying this architecture. Do not tune on the three evaluated
test sources. Next pivot should target **authorization under explicit user
intent**, with independent contrast pairs keeping the action fixed;
rather than another harmfulness classifier, assess pairwise consistency and
explicit uncertainty under changed authorization. Preserve V10 exactly,
including the negative result. No Kaggle/GPU used.

## Reproduction

Download exact pinned files using published release paths, check hashes in
source_statistics.json. Use Python/scikit-learn versions in development.json.
From experiments/v10:

```bash
python -B -m unittest test_monitor -v
python -B run.py --stage development --data /path/to/data --output /path/to/results
python -B verify.py /path/to/results /path/to/data development
# After freeze, run each of AgentHarm-Traj, AgentDojo-Traj, ASB-Traj in that order.
# For saved numeric results, copy the accompanying compressed JSONL and JSON reports
# to one results directory then run verify.py with source data and corresponding stage.
```
