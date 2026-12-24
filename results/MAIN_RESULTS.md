# Study 1 main run: results (22 Dec 2026)

40 questions, 5 methods, 10 slots each (2,000 ideas). Outcome: **retrospective match rate**, the share of slots whose concept pair had no earlier match (≤2019) and a later match (2020–2024). All labels are model-judged; no human has checked them.

## Verdict
**No method comparison holds up.** The preregistered primary test (G vs R) shows no detectable difference. Every comparison that changes sign between the matching rules is reported as inconclusive (Amendment 7), and that includes all the significant ones.

G = graph paths, P = pairwise graph without paths, R = retrieval + brainstorm, RN = retrieval + novelty filter, B = popularity baseline.

## Mean match rate by rule
| Rule | G | P | R | RN | B |
|---|---|---|---|---|---|
| Primary | 3.75% | 10.5% | 2.75% | 11.25% | 3.5% |
| S1 (second judge agrees) | 11.75% | 12.25% | 10.0% | 13.5% | 10.25% |
| S2 (same paper, verified quote) | 20.25% | 13.0% | 20.5% | 18.0% | 20.5% |
| U (unmapped as non-hit; no idea was unmapped) | 3.75% | 10.5% | 2.75% | 11.25% | 3.5% |
| S3 (descriptive), range | 9.5–16.3% | 2.8–11.0% | 9.8–17.8% | 6.3–14.5% | 14.5–16.8% |

## Tests under the primary rule
| Comparison | Difference (points) | p (registered) | p (integer counts) | Under S1 / S2 | Status |
|---|---|---|---|---|---|
| G − R (primary) | +1.0, 95% CI −2.0 to +3.8 | 0.433 | 0.433 | + / − | not significant; sign reverses |
| G − P | −6.75 | 0.0025 | 0.0024 | − / + | **inconclusive** |
| G − RN | −7.5 | 0.0006 | 0.0006 | − / + | **inconclusive** |
| G − B | +0.25 | 0.956 (Holm 0.956) | 0.956 | + / − | not significant; sign reverses |
| R − B | −0.75 | 0.291 (Holm 0.582) | 0.291 | − / 0 | not significant |
| RN − B | +7.75 | 0.0002 (Holm 0.0007) | 0.0002 | + / − | **inconclusive** |

The integer-count sensitivity changes no decision. Under S2, G beats P (p = 0.011), the opposite of the primary rule.

## Why the rules disagree
A hit needs *no* earlier match, so the rule that decides "already studied" drives the result.

| Ideas with an earlier match found (of 400; minimums) | G | P | R | RN | B |
|---|---|---|---|---|---|
| Primary | 339 | 200 | 360 | 242 | 354 |
| S2 | 166 | 106 | 208 | 143 | 201 |
| Earlier work not settled (primary) | 45 | 156 | 28 | 110 | 31 |

**Corrected 24 Dec:** the first version gave these counts as totals. They are minimums. A pair with no later match cannot be a hit, so its earlier window was not always searched fully, and that happened most for P and RN.

A stricter rule removes many earlier matches, which turns those ideas into hits. It helps most for the methods with the most earlier matches. So the ranking depends on how strictly "already studied" is defined, and this study cannot say which definition is right.

**Post hoc (24 Dec).** The reversal comes from relaxing the earlier-work check, not from stricter later matches. For 45 of G's 81 S2 hits, both judges had found an earlier study but cited different papers. If the primary rule is kept for earlier work and S2 is used only for later work, G stays behind P (−3.75 points, p = 0.004) and RN (−5.0, p = 0.001). This is exploratory and does not change the verdict. See `paper/SHORT_REPORT.md`.

One observation that does not depend on a method comparison: every G, P, RN and B pair had zero co-occurrence in the sampled corpus, yet under the primary rule at least 50% (P) to 89% (B) of them had an earlier match in the wider literature. The corpus filter is a poor proxy for "not yet studied". This is exploratory.

## Measurement checks
- 10% J0 re-judge: agreement 93.3%, κ 0.856 (374 of 374 lists). 22 lists went from no match to match on re-judging, 3 the other way.
- Judges are the same model family as the generators.
- S3 negation audit: 27 quotes flagged; sample in `data/s3_negation_audit_main.json`, not yet reviewed by a person.
- OpenAlex spend logged for the whole project: $7.84; no day above the $0.90 cap.

## Deviations and missing items
- **S3 is incomplete** (134 ideas undetermined). It queues no searches by design, so it is shown as a range with no tests or figures. `report()` was changed so this no longer blocks the receipt. The change was made after labelling, before any by-method result was read.
- **Not produced:** three preregistered descriptive measures.
  - Concept popularity: the search index and corpus file were lost with an earlier container.
  - Citation accuracy: needs that corpus.
  - Leakage probe: not run for the main set.
- **Not produced:** setup time (recorded as 0).

## Files
Receipt: `results/main_final_receipt.json`. Analyses: `results/analysis_main*.json`. Labels: `data/labelled_main*.jsonl`. Figures: `results/hit_rate_by_method.png`, `results/paired_differences.png`, `results/figures_S1/`, `figures_S2/`, `figures_U/`.
