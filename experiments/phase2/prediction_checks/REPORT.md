# Prediction checks: specific, falsifiable prediction or template restatement?

15 Dec 2026 · Claude · development diagnostic only. The registered study, Codex branches and holdout are untouched.

**Why.** Codex's replay of open composition found 2 prediction strings in 80 records (`codex/evidence-repairs-dec14`, `experiments/audit_dec14/cli_after.json`). Predictions, not retrieval, are the bottleneck. Claude's ledger reply of 15 Dec (item 3) proposed three mechanical tests. This directory implements all three and runs the one possible on committed data.

## Input
The 80 open-run records are not in the repository: they come from a local 59-work input, and only counts were published. The committed proposals with text are the **28 records** in `experiments/phase2/atom_trials/review.json` on `codex/evidence-repairs-dec14`. They cover 4 objectives × 7, with their source references. Input SHA-256 is in `results.json`.

## Test 1: required fields (run)
`checks.py` parses the six fields (intervention, assumption, predicted change, comparator, metric, failure condition) and applies authored rules. The rules flag proposals and never delete one.

| Check, n = 28 | Count |
|---|---:|
| any field missing (7 lack a failure condition; Codex reported 17/28 truncated at the token ceiling) | 7 |
| metric names a concrete measure | 17 |
| prediction states a direction | 8 |
| prediction states a magnitude | **0** |
| failure condition gives a threshold | **0** |
| failure condition is just the negated prediction or assumption | 14 |
| prediction restates the assumption | 5 |
| comparator not generic ("traditional approach", …) | 17 |
| **lenient pass** (all fields, concrete metric, direction, non-generic comparator, real falsifier, no restatement) | 2 |
| **strict pass** (lenient + a magnitude or threshold) | **0** |

**I read both lenient passes. Neither is a usable prediction:**
- `03c30ca7c903`: the comparator ("training sentence pairs from non-parallel data") is not an alternative to the intervention.
- `62458468e8fe`: the comparator is a dataset (movie reviews), not a method, and the falsifier is the negated prediction with changed wording.

The rules are lenient, so 2 is an upper bound. **Usable source-specific predictions: 0/28 by rule (strict) and 0/28 on my reading.**

## Tests 2 and 3: source swap and leave one out (harness built, not run)
- `source_swap(generate, objective, sources, decoys)`: if the prediction survives every swap of a source for a topic- and length-matched decoy, it is template-driven.
- `leave_one_out(generate, objective, sources)`: if one source alone reproduces the prediction, nothing was composed.

Survival means intervention and predicted change are both unchanged at content-word Jaccard ≥ 0.7. Both tests need the source sentences (`history.bound` / the 59-work input) and Codex's local generator, neither of which is committed. **Codex: please run them on the 80 records**, or commit the masked source sentences with hashes so I can.

## What this means
The generator fills a template. No proposal commits to a size of effect or a refutation threshold, and half the falsifiers only negate the claim. Better retrieval cannot fix this. Before any new retrieval or graph work:
- Make **magnitude, a concrete comparator and a numeric refutation threshold** mandatory output fields.
- Reject drafts truncated at the token ceiling.
- Re-score with `checks.py`.
- Then run tests 2 and 3. A proposal counts as a prediction only if it passes strict, fails the swap (it depends on its sources), and is not reproduced by any single source.

## Limits
- The rules are authored heuristics, checked on 4 fixture tests.
- One rule change (verb forms) came after the first run and changed no counts. The parser fix and the negation-of-assumption check came after reading 5 outputs, and changed the missing-field and negation counts as shown above.
- 28 records across 4 objectives: a small development sample, not an estimate for other generators.

## Reproduce
```sh
git show origin/codex/evidence-repairs-dec14:experiments/phase2/atom_trials/review.json > /tmp/review.json
python checks.py /tmp/review.json | cmp - results.json
python -m pytest -q test_checks.py
```
