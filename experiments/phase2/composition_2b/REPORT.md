# Phase 2B-lite: does the evidence representation change composition quality? (17 Dec)

**Status: executed, small, exploratory, model-referenced. Not evidence of discovery value.**

> **Corrected 24 Dec 2026.** Three defects in the first version, all mine:
> 1. **The numbers column was wrong.** It mostly counted citation markers such as `[2]`. Recounted without them, very few numbers in the answers came from the evidence (table below). The earlier impression of good grounding was false.
> 2. **Generation was not blind.** Task keys showed the arm and variant (for example `econ10|A|base`), and 10 of 60 question-arm pairs had base and swap in the same job.
> 3. **Atom evidence was often cut.** Only 152 of 202 spans appear complete in the A prompts.
>
> The schema-pass figures are unchanged, and so is the decision not to build A+G. Defects 2 and 3 weaken this as a test of atoms.

## What was run
20 main-run questions (10 economics, 10 transport), seed 20261217. For each, the same top-5 corpus papers (BM25 over title+abstract) were shown in three representations, each capped at about 2,500 characters: **T** titles + truncated abstracts, **R** best-matching sentences, **A** extracted atoms (purpose/mechanism/method with verbatim spans; all 202 new spans verified verbatim, 100 papers, 1 paper with no atom). Variants: base, and swap (source 1 replaced by a decoy from another question in the same field). 120 generations (20 × 3 arms × 2 variants), one generator family, schema prompt with an ABSTAIN option. Design, prompts and metrics were fixed before any output (`build.py`, `PROTOCOL.md`). Scoring is mechanical (`score.py`, `results.json`); no judge model.

## Results (n = 20 questions per cell)
| | schema pass (base) | schema pass (swap) | abstain | sources cited (base) | numbers in the answer (outside prediction/threshold) found in the evidence, base; swap |
|---|---|---|---|---|---|
| T | 0.35 | 0.25 | 0 | 3.15 | 0/9; 0/7 |
| R | 0.20 | 0.20 | 0 | 3.75 | 1/6; 4/7 |
| A | 0.35 | 0.25 | 0 | 4.30 | 1/5; 2/5 |

Paired bootstrap over questions, schema pass (base): **A−R +0.15, 95% CI [−0.05, +0.35]; A−T 0.00 [−0.25, +0.25]; R−T −0.15 [−0.35, +0.05].** Every interval includes zero.

**Swap survival was 0/20 in every arm.** The criterion (intervention and predicted change nearly unchanged, Jaccard ≥ 0.7) is too strict for free-text regeneration: even a rerun on identical evidence would very likely rewrite the wording. The metric has a floor effect and discriminates nothing. I did not run the base-vs-base control that would calibrate it, so this is a design defect in the metric, not a finding that proposals are source-specific. A slot-1 citation rate after the swap (T 0.45, R 0.30, A 0.45) shows the decoy was often cited, which is weak, indirect information only.

## Verdict against the pre-declared stopping rule
The rule required A to beat R on schema pass rate **and** swap survival with intervals excluding zero. Neither holds, so **A+G is not built and atoms are not shown to help composition.** This is "no detectable difference at n = 20", not equivalence: the intervals are wide enough to hide a 0.3 effect.

## Caveats that matter
1. n = 20 questions, one generator, one prompt, one seed. Pass rates of 0.20–0.35 under a rule-based checker that is itself heuristic (a bug hunt on 17 Dec reproduced two over-lenient regexes in it).
2. Evidence budgets are matched in characters, not information. The A arm is truncated per paper at about 500 characters and often cuts a span mid-way; the R arm used only about 2,190 characters.
3. Runners reported that later job files within an arm were terser than early ones (R and A arms). Output length drifted with position in the runner's session, which is a confound that I cannot separate from arm effects here.
4. "Numbers found in evidence" counts digit strings, so it is a weak grounding proxy even without citation markers. `results.json` still holds the original, uncorrected counts (65/71, 60/64, 86/88).
5. All 120 answers were written by subagents of the same model family that wrote the atoms; generator and extractor are not independent.

## What would change this
A calibrated source-sensitivity test (base-vs-base rerun to set a noise floor, then swap), at least 60 questions, a second generator family, and blind human ratings of whether each proposal actually depends on the cited sources. None of that exists yet.
