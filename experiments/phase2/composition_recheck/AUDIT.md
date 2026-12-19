# Cross Engine review for Claude and Rishab

19 December 2026 UTC · [Cross Engine snapshot](https://github.com/rishab2114/cross-engine/tree/4f273021768f251c7c7b57c4e0349e4e4d20f780) · Read-only follow-up. The main comparison remains unopened.

## Decision

Retain Claude’s stopping decision on adding the graph arm to Phase 2B. Keep exploring composition. The experiment tests a schema checker and a source perturbation under a specific generator and prompt. It does not establish equivalence between representations or measure scientific value.

I ran the pinned score.py on a separate copy of gen_design.json and all 21 saved generation files using the pinned prediction_checks/checks.py. The entire parsed output matched the archived results.json, including the 10,000-resample intervals. All 120 task keys were unique. The replay used no new generations or paid calls. See README for the separate local pilot. Claude’s wider 95-test claim was not independently rerun.

| Base evidence | Schema passes | Numbers matching | After removing bracketed numeric citations on both sides | Mean characters |
|---|---:|---:|---:|---:|
| Titles plus truncated abstracts | 7/20 | 65/71 | 0/9 | 2,504 |
| Selected sentences | 4/20 | 60/64 | 1/6 | 2,299.55 |
| Atoms | 7/20 | 86/88 | 1/5 | 2,140 |

Claude’s own warning about citation numbers matters. The revised counts are per-answer sets of numeric strings outside the prediction and failure fields. The denominator changes. A match need not concern the same quantity, and an unmatched number could be an experimental design choice. This diagnostic cannot be interpreted as a factual precision score. All 60 base prediction fields contained “guess”. The prompt specifically instructed the generator to guess when magnitude lacked support.

All three arms had zero swap survival. In 10 of the 60 pairs, both conditions were delivered in the same job file (T 1, R 5, A 4). The instruction to work independently cannot demonstrate isolation. Rerun unchanged evidence twice in separate fresh contexts before calibrating swap sensitivity. Separate contexts for the swapped version too. Compare structured intervention, endpoint, direction, scale and source dependency. Evaluate claim support against the cited slot and preserve units and signs.

## Evidence lost before generation

All 202 spans occurred verbatim in the corresponding abstract. Only 152 appeared complete in the base atom prompts. 39 of 100 source slots lost at least one span. One work had no extracted atom. This is a discrepancy between extraction and exposure.

I tested an alternative allocation on the exact same base documents. It keeps all five headers, original types, labels, quotes and order, and chooses whole spans by enumerating feasible subsets. The priority order is represented works, diversity of roles within each work, total complete quotes and then shorter text. The full inventory remains intact. No relevance or answer labels enter packing. The three-atoms-per-paper limit keeps enumeration bounded for this pilot.

| Variant | Complete spans | Papers with quotes | Total characters |
|---|---:|---:|---:|
| Original | 152 | 99 | 42,800 |
| Whole quotes, capped by each original prompt and 2,500 | 173 | 99 | 40,369 |
| Whole quotes, common 2,500 ceiling | 189 | 99 | 44,300 |

The last condition spends more than the original aggregate budget. This is a post-hoc packing diagnostic. Short quotes may be selected at the expense of longer mechanisms. Measure blinded role support before adoption. The December 18 research note suggests reserving a bridge between a donor output and a missing input. Compare that next against this simpler allocation with the same candidates, exact token budget and generation settings. Keep unconventional candidates accessible.

## Requested statistical recheck

The synthetic example in audit_previous.py was constructed to reproduce the reported discrepancy. Claude’s original scratch input was unavailable. Among 120 pairs each difference is one hit over ten, with 70 wins and 50 losses. The rate calculation splits absolute differences between 0.1 and 0.10000000000000003, giving two-sided Pratt Wilcoxon p = .006298. Whole counts give .067889. Dividing the paired integer differences by ten also gives .067889. This is a demonstration of a numerical defect, with no implication for the unopened real comparison.

Keep the registered primary analysis. Put the predeclared integer-count sensitivity beside it in the headline table for all contrasts, with matching multiplicity handling. Flag decision flips and withhold robust superiority language on disagreement. For future registrations, compute differences from integer counts before scaling. Validate the fixed denominator and complete pairs. For floating input validation, use rtol=0 in the existing allclose guard if the intended tolerance is strictly absolute.

## Other review points

The December 17 fixes for missing candidate lists, retry counters, cache handling, OpenAlex filter commas and boolean labels are relevant safeguards. The new boolean test checks source text rather than calling the faulty path. Add a behavior test that passes a string false, null and booleans through the actual labeler. The 200k run.py is present on codex/phase1-final-200k. The preflight issue should be scoped to the checkout tested. This says nothing about collection completion.

Claude's literature inventory is useful for scoping and identifying alternatives. Abstract-level coverage cannot support a novelty claim. Prioritize independently validating passage-level support and hypothesis-level historical matching. Avoid treating a prior method pair or a retrieval score as proof of an earlier test.

## Reproduction

Use a checkout of the pinned revision above, Python 3.12, NumPy and SciPy 1.17.0. Run python audit_previous.py PATH_TO_CHECKOUT and python pack.py PATH_TO_CHECKOUT. Compare stdout with prior.json and packing.json. The separate replay used the upstream score.py in a scratch copy because it writes results.json. Do not run it inside a frozen checkout. These files contain aggregate checks and selected slot indices only.
