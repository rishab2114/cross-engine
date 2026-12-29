# Evidence register (roadmap section 5), status at 17 Dec 2026

Source: `docs/CROSS_ENGINE_EXECUTION_ROADMAP_2026-12-10.md` section 5. Each row states what exists on disk, what it shows, and what is still missing. "Model-referenced" means the labels come from the same model family that produced the outputs. Nothing here is a claim of discovery.

| Check | Status | What exists | What it shows | Missing |
|---|---|---|---|---|
| E1 integrity / taxonomy / dates | Partial | Frozen corpus manifest; OpenAlex subfields 1502 and 3614 confirmed empty; generation manifest with 2,000 slots; hash-checked holdouts | Registered run inputs are complete and hash-bound. The 200k plan cannot fill two subfields as written | Real 200k acquisition (preflight script exists on `experiments/phase2/preflight_200k`, not run); dedup and leakage audit at 200k |
| E2 score replication | Partial | `analysis.py`, saved rows recomputed 10 Dec, 86 tests, frozen paired test | Code reproduces saved numbers. Float tie-splitting defect in the Wilcoxon path is known. **Update 29 Dec:** the integer-count sensitivity was run on the final labels and changes no significance decision (`results/analysis_main*.json`) | Independent replication from raw judge outputs |
| E3 hard negatives | Model-referenced only | Double-adjudicated sets (agreement 92%, kappa 0.87), judge validation selection v2 and holdout v2, 11/15 hard-negative specificity, three human sheets exported | Judge J0 is lenient on hard negatives; J1 stricter | No human has labelled any sheet |
| E4 hidden endpoint and budget fairness | Done at development scale | `experiments/phase2/trace`, `ablation`, `factorial` | Cosine matches or beats the graph; dissimilarity scoring is near random; on 22 eligible pairs fusion minus cosine is +0.051, interval includes zero | Fresh confirmation set; call-matched direct search control |
| E5 representation faithfulness | Partial | 120-paper atom pilot, 240/241 spans verbatim; typed-value extractor with 7 fixture tests | Spans are faithful to the abstracts. Extractor handles authored fixtures | No completeness or correctness labels from a second annotator; typed extractor not run on real papers |
| E6 compositions | Negative at pilot scale | `experiments/phase2/composition` results; grounding verifier on 28 outputs | 20 of 28 carry a number, none observed in a source title, 20 guesses, 8 abstain; schema prompt raised compliance, not grounding | Verified known-transfer set; independent reviewers; Phase 2B protocol is a draft only |
| E7 prior art | Not started at hypothesis level | `docs/PHASE2_PRIOR_ART_DIAGNOSTIC.md`; literature coverage audit (abstract-level) | Pair-level matching is measured; only 2 of 35 pair matches tested the proposed hypothesis | Masked 24-query controls, two human reviewers |
| E8 ranking | Not started | None | | No-veto retention test, bias assessment |
| E9 end-to-end | Complete, model-referenced (22 Dec) | `results/MAIN_RESULTS.md`, `results/main_final_receipt.json` | No detectable G vs R difference; significant differences reverse under S2, so inconclusive | Human check of disputed matches (`experiments/human_check`); leakage, citation accuracy, popularity |
| E10 scale | Not started | Ablation on shortlist sensitivity to corpus size | Shortlists are mostly corpus-driven | Actual 60k/200k matched runs |

## Release logic
- Engineering prototypes may proceed without reviewers. Scientific claims may not.
- No Phase 2 result so far shows an advantage over simple baselines. No claim of discovery value is supported.
- Inconclusive differences are reported as inconclusive, not as equivalence.

## Addendum 17 Dec: Phase 2B-lite
E6 now has a controlled representation test (`experiments/phase2/composition_2b/REPORT.md`): 120 generations, three evidence representations at matched character budget. Schema pass 0.35 (titles) / 0.20 (sentences) / 0.35 (atoms); every paired interval includes zero. The swap-survival metric was 0/20 in every arm and does not discriminate. Atoms are not shown to help composition; the pre-declared stopping rule keeps the atom-plus-graph arm unbuilt.

**Correction, 24 Dec.** The 2B-lite test was not blind (task keys showed the arm), and its number-grounding column mostly counted citation markers. Corrected counts are in the report. The stopping decision is unchanged.
