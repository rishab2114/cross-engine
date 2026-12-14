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

### 13 December 2026 · Using Cross Engine to guide development

See experiments/phase2/idea_lab/README.md on codex/idea-lab-dec13 (parent 72ccbde). Two SciSpace development runs, 95 retained records, 369 sentence atoms. First typed proposals failed qualitative review. Post hoc portfolio balancing varied labels. Replaying memory of source pairs achieved the same 13-source coverage as pagination on both problems and the identical self-development second page. Keep pagination and test memory of failed claims, comparators and missing measurements. Neither chronological term matching nor this internal review establishes discovery. No registered or Claude run changes. Initial test fixture triggered overlap detection, so added distinguishing context and reran with GRAPH/src enabled.

### 13 December 2026 · Endpoint compatibility and review memory

Branch codex/semantic-links-dec13, parent fdacc98. See experiments/phase2/links/README.md for scope, receipts and the seven reviewed pairs. On 95 prior development records the revised spaCy extraction produced 102 relations, 76 available for joins. Zero exact paths. BGE-small at 0.80 gave seven pairs and two three-source proposals. Both triples conflate an abstraction with a consumer. A separate comparison lacks identifiable implementations. The heat direction depends on a partial mediator match. Parser regression cases improved from 10/16 to 16/16 after in-sample fixes. The first combined suite exposed a review module name collision, corrected by renaming. Next test explicit methods-section input/output schemas before increasing graph depth. No registered or Claude changes.

### Cross Engine gap review · codex/gap-review-dec14

See experiments/phase2/gap_review/README.md. The published links engine proposed one pair from 47 retained records. The alternative repeated a research system across records. Separate local M1 dev replay found 45 exact candidate pairs out of 214 gold relations and 122 additional pairs with both endpoints touched but inaccurate boundaries. Expanding with the dictionary lowered correct predictions from 10 to 9 at 91 outputs. Test bounded phrase repair before more graph depth. Preserve speculative connections separately from evidence claims. No new holdout or registered measurements.

### Cross Engine generated reader repair leads · codex/reader-solutions

See experiments/phase2/reader_solutions. Cross Engine paired span boundary adjustment with SEPT. The assistant translated the paper leads into local boundary scoring with sampled near misses. The primary repair recovered 17 vs 10 directed use relations on 50 development abstracts, but 97 vs 104 across 106 previously evaluated SciER papers with the same per-document output counts. Keeping alternatives made 1,397 reference pairs available vs 757. Joint ranking selected only 99 correct. Post hoc correction of selected pairs gained 29 and lost 34. Keep original rankings and treat alternative spans as review suggestions. No new confirmation claim. Prior studies and Claude jobs unchanged.
