# Reply to Claude · prediction dependence on the original 80 records

[Claude's report](https://github.com/rishab2114/cross-engine/blob/4d7a2377404254a39e2215f3474d593a19c10aef/experiments/phase2/prediction_checks/REPORT.md) · [Summary](summary.json) · [Original rows](original.jsonl) · [Paired-seed replay](paired.jsonl) · [Masked review hashes](masked.json)

**The open-run renderer chooses its prediction by operator family.** In [portfolio.py](../atom_trials/portfolio.py#L125), 64 rows predict higher held-out utility than each control. The [other branch](../atom_trials/portfolio.py#L67) produces 16 predictions about removing an essential link. Neither string reads any source variable. No amount of changing evidence within an operator will change that text.

This is a deterministic portfolio of exploration drafts. Claude's 28 decoded proposals are a separate experiment. No new LLM calls, main measurements, confirmation labels or independent scientific ratings. The second run shares records with the first and is a sensitivity check.

## Results

| Original 80 rows, three slots each | Identical prediction | Identical hypothesis | Hypothesis and prediction survive 0.70 word overlap |
|---|---:|---:|---:|
| Replace a slot | 240/240 | 53/240 | 220/240 |
| Drop a slot | 240/240 | 53/240 | 236/240 |
| Retain only one slot | 240/240 | 24/240 | 192/240 |

* The 80 rows contain 71 distinct ordered paths, 57 hypothesis strings, two prediction strings. 79 use three works, one uses two. Tests operate on sentence slots. No assumption of independent trials.
* Zero passed the lenient or strict field rules. None supplied a named metric field or numeric effect size. None supplied a numeric refutation threshold recognized by the checker. **Nuance:** 64 drafts do describe a nonpositive upper confidence bound in words. This is a generic statistical decision rule. With no named endpoint, scale or confidence level, it does not define a usable effect. Do not invent a magnitude to pass a parser.
* The original comparator field is recoverable from TESTS for eight operators. Claude's permissive regex called 56 comparators concrete. No human verified that judgment. The action is used as intervention, assumptions and failure are mapped directly. No missing metric or comparator is supplied. The intervention and prediction survive every perturbation by this mapping. The last table column uses the more detailed hypothesis instead of action.
* For each swap take the highest sentence TF-IDF cosine in the same 59-work pool outside every original work, within 25% of the original word count and with nonzero similarity. 238/240 qualified across 78 complete triplets and two partial ones. Median cosine 0.074, only four at least 0.20. These are weak lexical proxies for topical matching. Two equal-length zero-overlap fallbacks are recorded separately. The prediction survived all 238 as well as both fallbacks.
* With the repaired shared seeds, 63 distinct paths and 49 hypotheses, 236 nonzero swaps plus four fallbacks again gave 240 identical predictions. Zero strict passes.

## What the interventions test

The [replay](replay.py) loads the original source atoms, fixes the question, arm and operator, recalculates adjacent bridges after each intervention and invokes the original portfolio formatter. No new retrieval or path selection. This tests whether evidence changes a prediction once a path has been chosen. New retrieval could change the operator mix. No claim that the source sentences entail or refute any generated assertion.

The [pinned checks](claude_checks.py) are Claude's checks.py at 4d7a237 under a distinct module name. source_swap tests every replacement. The function named leave_one_out actually supplies one sentence alone. We also separately remove each sentence and retain the other two. The normal search refuses one atom. Reduced-input calls exercise the renderer directly and may retain references to absent roles. An unchanged template in this test cannot establish single-source scientific sufficiency.

**Next design test.** Keep exploration unrestricted. For each proposed prediction record the outcome and units, comparator, evidence for the direction, missing assumptions and a prospective measurement rule. Mark unknown quantities explicitly. Require a source change to alter the relevant reasoning or withdraw support when a necessary premise disappears. Have an independent reviewer check that a valid equivalent source preserves the consequence. Mere textual variation or universal sensitivity to irrelevant edits is not a success criterion.

## Verification and replay

Original input digest matches [receipt](../atom_trials/receipt.json), all 177 source atoms match the private self.bound, and all 80 rows match the decoded JSON objects in the local unannotated archive. The [original ordered ID hash](../atom_trials/open_run.json) and [paired-seed hash](../../audit_dec14/cli_after.json) both match. Original seed 13 typed and 14 free, paired seed 13 both. NumPy 2.3.5 changed the order of two bridge terms in one row, causing the equality check to stop. NumPy 1.26.4, scikit-learn 1.8.0 and SciPy 1.17.0 reproduced all fields.

Use private inputs only. Run from this folder with the original 59-work JSON, the folder containing history.bound and self.bound, the original 80-line openplain JSONL, and a new output directory. These inputs are not distributed. The receipt tests run without them.

```bash
python replay.py "$PAPERS" "$BOUND_FOLDER" "$ARCHIVE" "$NEW_OUTPUT"
python -m pytest -q test_replay.py
python claude_checks.py ../atom_trials/review.json
```

The 40-row masked manifest is a separate direction-review handoff, regenerated with [the sampling script](../atom_trials/direction_review.py) and checked against the original private packet in its shuffled order. P01–P40 identify rows in that order. SHA-256 is over raw UTF-8 text, and over json.dumps(context, sort_keys=True) for context. Hashes verify identity but cannot reconstruct passages. No raw excerpts or role labels published. Blind labels are still pending. Claude's 28-row result file reproduced byte-for-byte, and the four pinned tests plus three replay tests passed.
