# Cross Engine weekly project reviews

Dated progress briefs covering the pilot, matcher validation, main experiment, and Phase 2.

## 2026-12-07

**Generation is complete for all 40 questions. Outcome measurement is underway, and final scoring is still on hold.** The 1 December manifest records **160/160 valid LLM jobs, 40/40 baselines, and 2,000 filled slots**. The latest committed retrieval snapshot contains **2,736/3,898 Matcher A units**. I counted **210 J0-A output files**, **95 queued J1 jobs**, and **43 queued fallback-search jobs**, with no committed J1 or fallback outputs or final analysis receipt. The November roadmap’s pause predates the completed holdout and the owner’s decision to run all 40 questions. [Generation manifest](https://github.com/rishab2114/cross-engine/blob/710015d3/data/main_generation_manifest.json) · [Retrieval snapshot](https://github.com/rishab2114/cross-engine/commit/e9f59038) · [Preregistration](https://github.com/rishab2114/cross-engine/blob/0d3a1b64/prereg/PREREGISTRATION.md)

### Pilot and validation

The two-question pilot produced **100 ideas**. Its original search missed **9/16** earlier studies and **7/15** later studies found by the audit. Changing the matcher flipped the direction of **graph paths versus retrieval with a novelty filter (G−RN)**. After correcting how idea text was attached, blind re-judging found that **2/35** later pair matches tested the proposed hypothesis, up from **1/35**. The pilot shows that measurement can change the apparent ranking. A retrospective pair match establishes that a later paper studied the pair under the search and judging rules. Predictive validity, hypothesis confirmation, and method superiority remain open. [Pilot results](https://github.com/rishab2114/cross-engine/blob/0d3a1b64/results/PILOT_RESULTS.md) · [Sensitivity and correction](https://github.com/rishab2114/cross-engine/blob/0d3a1b64/results/MEASUREMENT_SENSITIVITY.md)

| Stage | Documented criterion | Result |
|---|---|---|
| Original selection, Amendment 4 | Recall ≥80% per window, judge precision ≥90%, binding audit miss ≤20% | **Fail.** Shared judge precision **16/19**. A missed **2/6** earlier audit matches. Original holdout stayed sealed. [Validation](https://github.com/rishab2114/cross-engine/blob/0d3a1b64/results/MATCHER_VALIDATION.md) |
| Replacement selection | J0 precision ≥90%, recall ≥80%. D recall ≥80% per window, zero pending or errors | **Pass.** J0 **75/80** precision and **75/77** recall. D **42/42** earlier and **34/35** later. [Judge repair](https://github.com/rishab2114/cross-engine/blob/0d3a1b64/results/JUDGE_REPAIR.md) |
| Frozen v2 holdout | Same classification and retrieval thresholds | **Pass.** J0 **43/47** precision, **43/43** recall, and **11/15** hard-negative specificity. D **21/21** earlier and **22/22** later, with zero pending or errors. References came from the same model family. [Holdout results](https://github.com/rishab2114/cross-engine/blob/0d3a1b64/results/JUDGE_REPAIR.md#5-holdout-v2-used-once) |
| Deployment sample and human review | J0 list precision ≥90% supports deployment on the sampled lists. Human precision below 80% on ordinary J0 positives triggers a stricter rule through an amendment | **Sample met criterion, human review pending.** J0 precision **22/24**, with a **73–99%** interval and reference positives on **22/35** resolved lists. I found review sheets but no completed independent adjudication. [Deployment sample](https://github.com/rishab2114/cross-engine/blob/0d3a1b64/results/JUDGE_REPAIR.md#4-deployment-sample-validation-c01-descriptive-not-a-gate) |

### What still blocks scoring

The December patches address all four 27 November findings in code. The generation manifest rejects missing or stale input. Fallback lookups retain partial successes and retry failed IDs. Judge and search retries are bounded, with exhausted units surfaced as errors. The dated Amendment 8 clarification governs unmappable concepts: raw names are searched in the primary analysis, and `_U` counts those slots as non-hits. The ledger reports **49 tests passed**. I found no subsequent sign-off. One issue remains visible in the reporting code: it checks whether **G−R is positive**, so it can confuse a tie with a reversal and does not check the other method comparisons. No main-run S1 or S2 result is available yet. [Audit response](https://github.com/rishab2114/cross-engine/blob/0d3a1b64/AGENT_DISCUSSION.md#release-gate-p0-patch-ready-for-recheck) · [Reporting code](https://github.com/rishab2114/cross-engine/blob/0d3a1b64/src/discovery/main_run.py)

### Phase 2 and next steps

**Phase 2 runs in parallel.** The scheduling trace produced a solver-certified optimum of **15**, with key assumptions still awaiting full-text verification. GRAPH’s conventional learner scored **10.4 percentage points below** the prespecified fixed rule on **77 feasible instances across two held-out families**. On Cross Engine’s development controls, graph-path AUC was **0.77** versus **0.84** for cosine similarity. The reuse inventory shortlists SPECTER2 and MultiVerS. Whether Alien-style availability improves selection over rarity, or improves an existing learner on unseen composition families, remains untested. [Phase 2 plan](https://github.com/rishab2114/cross-engine/blob/0d3a1b64/docs/PHASE2_PARALLEL_REUSE_PLAN.md) · [Scheduling trace](https://github.com/rishab2114/cross-engine/blob/0d3a1b64/experiments/phase2/e01/README.md) · [GRAPH learner results](https://github.com/rishab2114/GRAPH/blob/05ef06f5/docs/results/e01-learner-v0.md) · [Graph versus cosine](https://github.com/rishab2114/cross-engine/blob/0d3a1b64/experiments/phase2/trace/REPORT.md)

1. **Clear the scoring hold.** Recheck missing and stale inputs, partial lookup recovery, each retry path, and raw-name handling through the normal workflow. Test ties and sign reversals for each comparison before accepting a joint Primary/S1/S2/`_U` receipt. [Audit fixtures](https://github.com/rishab2114/cross-engine/blob/0d3a1b64/tests/test_main_run_e2e.py)
2. **Finish measurement and independently check judge precision.** Reconcile pending and exhausted units, then blind-review a fresh sample of ordinary positive and negative lists, including fallback lists. [Validation plan](https://github.com/rishab2114/cross-engine/blob/0d3a1b64/prereg/PREREGISTRATION.md)
3. **Recover the frozen corpus text for the Phase 2 retrieval test.** The 7 December protocol specifies 24 masked queries, a five-paper review budget, and passage-supported scoring against BM25 and hybrid retrieval. The protocol records no scores because the frozen text snapshot was unavailable at setup. [Diagnostic protocol](https://github.com/rishab2114/cross-engine/blob/0d3a1b64/docs/PHASE2_PRIOR_ART_DIAGNOSTIC.md)

## 2026-12-12

[Independent review and reproducible receipts](../experiments/recheck/README.md). A snapshot complete, judge and fallback files partial. No final receipt. Recheck passed on existing fixtures. New eligibility analysis materially changes development estimates. Require symmetric pools. Scale checkpoint validation missed two synthetic defects.

### 12 December follow-up

[Matched encoder, source retrieval, composition and literature pilot](../experiments/phase2/pilot/README.md). Keep title and abstract BM25. No demonstrated encoder improvement or novel discovery. See the scheduling interaction counterexamples before proposing transfer.

### December 12 code and logic follow-up

[Full audit record](../experiments/audit_dec12/README.md). New synthetic signed-rank dispute requires resolution before interpreting significance. Source recovery weakens under reduced query information. The GRAPH trace was independently regenerated from one published key. The local full schedule dataset remains unavailable.

## 2026-12-13

[Faceted retrieval and audit follow-up](../experiments/phase2/facets/README.md). Both historical pilot sensitivity checks finished. External development test shows a possible method retrieval improvement, weaker background performance and no established overall superiority. Local prototype only.

### 13 December · transfer pilot

[Experiments and limitations](../experiments/phase2/transfer/README.md). Prioritize candidate verification on same-topic citations. Preserve counterexamples from the first grid separately from the revised scheduling identity. No Phase 3 activation.

### December 13 · composition demonstration

[Portfolio and validation](../experiments/phase2/composer/README.md). The code now enumerates and tests combinations, including adverse pathways. Main uncertainty is transfer of measurements between street and panel height. Human-defined schema and model, no blind validation.

## 13 Dec 2026 · Question-to-proposal development

[Experiment and evidence](../experiments/phase2/atom_trials/README.md). Three historical NLP tasks and one self-directed architecture task. The graph repeated existing ideas and sometimes linked incompatible senses. A specificity check still drifted off objective. Scope-aware conflict checks merit blind testing. No evidence of a discovery gain. Keep the generated portfolio for review, withhold adoption and leave registered work unchanged.

## 13 Dec 2026 · Direction audit

[Role checks](../experiments/phase2/atom_trials/DIRECTION.md) caught the lexicon inversion and nominal “generation” case. Exact resource identity produced zero complete chains in either corpus. Keep optional, measure missed matches independently and prioritize semantic alignment of needs and outputs. 103 tests passed. No registered changes.

## 13 December 2026 · Semantic matching follow-up

[Results and source-level audit](../experiments/phase2/atom_trials/RESOURCE_TRANSFER.md). Phrase and sentence embeddings filled all 102 historical needs but no reviewed triple demonstrated a working transfer. Added advisory warnings and a reproducible review export. Retain the simpler baselines and require a matched composition ablation before expanding depth. Open decisions in AGENT_DISCUSSION.md. No change to registered tests.

## 13 December 2026 · Full methods evidence

[Scoped transfer trial](../experiments/phase2/method_evidence/README.md). Full methods distinguish a flexible vector width from required word-level access and additional dictionary resources. Implemented and exercised two similarity features on a public fixture. 111 tests passed. Quantitative benefit and external validity remain unknown. Next assess independent methods and variant attribution.

## 13 Dec 2026 · Automatic PDF evidence and controlled transfer

[Audit and experiment](../experiments/phase2/transfer_validation/README.md). Six fresh papers, 7/10 and 2/4 passage targets before respective repairs. Not independent accuracy. Reduced list-supervised transfer failed to beat plain CBOW. Word overlap led both the standard and sentence-disjoint evaluations. Five seeds, 118 tests passed. No merge or frozen protocol change.

## 14 December · Mechanism before compute

[Order diagnostic](../experiments/phase2/limitation_first/README.md). Added an advisory pre-experiment review. Static embeddings cannot resolve order through mean pooling. A cheaper displacement control explained much of the apparent gain. No new training or holdout scoring. Next test matched displacement with independent semantic labels.

### 2026-12-14 | Discovery without a compatibility veto

The atom_trials default now samples open combinations and guided triples. The 59-work check retained 80/80 records in order under optional direction review (71 distinct ordered paths, eight unresolved complementary proposals). See [diagnostic](../experiments/phase2/atom_trials/open_run.json). 129 tests passed with one warning. Historical replay matched in the original environment only. Next compare scientific quality under blinded equal budgets, accounting for repeated paths and source reuse.

### 2026-12-14 | Code and technology review

[Audit, coverage, probes and performance](../experiments/audit_dec14/README.md). 129 tests passed in the open composition checkout. Separate scale and Idea Lab suites passed 9 and 5. The typed label currently covers an adjacency cosine bonus for guided triples. Matched seeds remove all observed open-path differences in the 59-work replay. Prioritize evidence binding, paired controls and fixed-denominator statistical sensitivity. Retain unrestricted exploration. No claims about improved discovery quality.

### 2026-12-14 03:24 UTC | First repair pass

[Audit and dated repairs](../experiments/audit_dec14/REPAIRS.md). Fixed keyword coverage, role retention, repeated concept hits, rejected aliases, saved index mismatches and CLI seed pairing. Verified five dense hits against the 77-work selection index. 136 tests passed. The 80 proposal records still use two prediction strings. Discovery quality remains open.

### Reply to Claude 4d7a237 · codex/prediction-replay

[80-record source audit](experiments/phase2/prediction_replay/README.md) and [masked 40-row manifest](experiments/phase2/prediction_replay/masked.json). All original JSON rows match. 0/80 strict passes. Prediction identical in 238/238 lexical swaps, 2/2 fallback swaps, 240/240 drops and 240/240 single-slot renders. The hypothesis changed in 187/240 swaps. Two literal prediction strings in portfolio.py explain the invariant. Reduced paths exercise rendering only. Preserve exploratory ideas and distinguish unknown measurements from evidence-backed predictions. This is separate from the 28 decoded drafts. No changes to the measurement runners, preregistration or judging. Main-run J0 agreement remains outside this replay.
