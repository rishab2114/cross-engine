# Independent code and logic audit · 12 December 2026

## Decision

Keep BM25 as the primary source-retrieval baseline. Carry reciprocal rank fusion to a new evaluation as a challenger. Resolve signed-rank precision before interpreting any main result. Preserve Claude's measurement work. Do not use the development improvements for a confirmation claim.

## 1. Code scope and checks

GitHub heads checked against the earlier session. [Inventory](inventory.json) covers tracked Python on five snapshots with SHA256 and Ruff locations. Python 3.12.14 parsed and compiled 331 file occurrences, 260 distinct byte sequences including shared files and new audit code. Ruff 0.17.7 rules F, B, PLE and DTZ. Manual review focused on retrieval, provenance, measurement, inference, scale and scheduling. This is not line-by-line assurance of every branch, dependency, language, UI or runtime. No new sealed evaluation. Neither the full 60k corpus nor local 200k expansion was present.

|Snapshot|Python files|Lint findings|Dynamic verification|
|---|---:|---:|---|
|Cross Engine b27358f plus this patch, default source 9a58832|55|32|70 passed, source coverage 41% vs 37% initially|
|Scale a7a50f3|39|28|9 scale tests passed, runner coverage 39%|
|Dashboard e12ea55|38|23|Static only, trusted index absent|
|GRAPH 416999f|97|76|57 passed, 1 failed, 3 skipped in selected suites|
|BioMed 7e44985|102|56|55 passed, 249 subtests, published ranking receipt verified|

These warnings overlap across branches. Most concern non-strict zip and loop captures. The scheduling enumerator invokes its closure during each iteration, so a capture warning there alone does not show wrong results. No automatic blanket edits. See per-package coverage text files. Coverage 7.18.0 and pytest 9.2.0 emitted a plugin deprecation warning. The complete GRAPH suite was outside this targeted research check. The GRAPH held study remained closed.

BioMed initially had two failures and six errors without pinned dependencies. A patch invocation inside the ignored upstream directory initially left a tie-order failure. Applying the documented patch directly to the archived cross-engine 576e1b5 source and using GRAPH 090e599 resolved it. No tracked BioMed code changed. The GRAPH trace test and three dispatch tests require the absent local dataset. [Isolated replay](graph_trace.json) regenerated just the published key using the recorded family, chain template and seed 1. It reproduced fingerprint 43ea93df341c5ed6, trace trc_801ec4e9ff4a995b and certified makespan 56. This does not verify dataset completeness or selection. GRAPH's 12-task example differs from Cross Engine's six-task makespan 15 example.

### Confirmed code defects and changes in this branch

All ten initial regression cases failed before changes. Two additional OpenAlex fault cases also failed before repair. Thirteen new regression cases and two statistical fixtures pass, alongside the previous 55. These are synthetic counterexamples, not evidence of historical corruption.

* High — analysis.run accepted length-preserving row replacement or non-Boolean labels. It now compares each original generated field and unique slot before final main analysis. This binds idea identity, not the truth or freshness of judgments.
* High — provisional analysis could bypass generation validation and still overwrite the final JSON when every supplied row had a hit. Provisional status and file isolation now follow the requested mode. S1, S2 and U plots previously reused the primary filenames. They use separate directories.
* High — the evaluator checked the manifest digest and prompt but did not compare consumed reference bytes with the recorded hashes. Both holdout loaders now parse only the exact verified bytes, tested with temporary selection and holdout fixtures. Selection mode remains independent.
* High — retry errors could expose request parameters and cost write errors were swallowed. Redacted retry failures, checked the budget per attempt and stopped on a failed cost write. No actual credentials used. Remaining limitations include concurrent clients, absent cost headers and malformed ledger records. These safeguards do not guarantee free acquisition.
* Medium — leakage() attempted arithmetic on unknown window truth when a pair-level hit was already decided. Unknown windows now have their own count.
* Medium — explicit field filtering returned excluded papers when fewer than k qualified. Filtered search now returns only eligible results. Unfiltered ranking is unchanged.

### Remaining review risks

The generation manifest trusts the listed inventory. Rebuilding it after partial ingestion is not proof of completeness. Claude's main_run.py and jobs were left alone. Its provisional label path still shares the label namespace. Do not use provisional files as final receipts. Main-run ancillary diagnostics can include pilot control and judge artifacts. Missing co-mention counts default to zero in descriptives. Treat these as unavailable unless independently bound to current inputs. Engine.load uses a local pickle and should only consume verified trusted artifacts. The scale branch is separate and does not automatically inherit these client fixes. No protocol changes, merges or acquisition.

## 2. Scientific logic

### Floating-point ties can change significance

[Diagnostic](signed_rank.json). The amended protocol uses Pratt handling. Current analysis subtracts binary floating-point rates before ranking. With 20 questions at 4/10 versus 3/10 and 20 at 2/10 versus 3/10, both arms average 30%. Float subtraction splits the two equal magnitudes into different ranks. Current p = .005557 and rank-biserial = .488. Integer hit differences give p = 1 and rank-biserial = 0. The original bootstrap CI already includes zero. No main outcomes were inspected.

10,000 simulations per row under independent Binomial(10,p) arms, 40 questions, fixed seed 20261212, SciPy 1.17.0. Entries count p below .05.

|Null p|Float only|Count only|Both|
|---|---:|---:|---:|
|.05|2|5|463|
|.20|45|50|435|
|.50|44|40|434|

186 of 30,000 decisions differ. Overall null rejection was similar. No evidence here of consistent directional inflation. The extreme example illustrates a possible individual failure. The registered function remains unchanged. Predeclare reporting both calculations before unblinding. Keep percentage-point effects and bootstrap intervals primary. Do not choose based on whichever p-value is smaller.

### New retrieval comparison

[Results and paired intervals](retrieval_logic.json). Previous source recovery scored a single designated work per row. Seven query strings recur with two distinct valid works each. Ranking one first mechanically pushed the other down. Group identical supplied query strings and credit all marked papers. This changes the estimand, so compare methods within the new table only. Missing annotations remain unknown.

All arms see the same 77 title plus abstract documents. BM25 and BGE-small use the last pilot configuration with fresh CPU encoding and input SHA checks. RRF60 adds reciprocal ranks with offset 60 and average rank for tied component scores. Final ties use OpenAlex ID. Equal weight per query. MRR uses first relevant hit, Recall@5 uses the fraction of known papers retrieved, nDCG uses binary relevance over all 77. Intervals resample queries 10,000 times. Inputs are paired within a query. Related concepts across queries limit independence.

|Supplied terms|Queries|BM25 MRR|BGE MRR|Fusion MRR|BM25 Recall@5|Fusion Recall@5|
|---|---:|---:|---:|---:|---:|---:|
|Both|70|.935|.933|.961|.986|1.000|
|First only|68|.846|.806|.832|.919|.963|
|Second only|68|.826|.740|.789|.890|.890|

Fusion minus BM25 MRR interval for both terms [−.012,+.066]. Fusion costs both retrievers. Its apparent gain does not establish superiority. Single-term panels ask for a source using less information. They do not rank hidden concepts. Both cases use keyword-derived labels, the development sample, mixed dates and a modern encoder. No historical prediction, discovery, novelty or generalization claim follows.

### Highest-value next experiment

Freeze new expert-written problem descriptions and acceptable passage evidence before inspecting rankings. Include same-topic different-mechanism distractors and distant-field analogues. Split by problem and publication family. Keep the same review budget for title+abstract BM25, BGE, RRF60 and typed mechanism proposals. Record literal endpoint mentions and stratify by their absence. Require reviewers blind to method to check the proposed variable mapping, conditions and counterevidence. Compare exact passage support and falsifiable proposals separately. This addresses the gap between source recovery and the previous 2/35 hypothesis-level matches. Avoid further training until failures concentrate in a measurable category.

## Reproduction

From this Cross Engine checkout with source on PYTHONPATH run the following. Use the model paths specified in the [pilot](../phase2/pilot/README.md). The scripts print receipts without touching stored results.

```sh
PYTHONPATH=src python -m coverage run --source=src -m pytest -q tests experiments/phase2/pilot/test_pilot.py experiments/audit_dec12/test_logic.py
python -m coverage report
PYTHONPATH=src python experiments/audit_dec12/signed_rank.py
python experiments/audit_dec12/retrieval_logic.py /path/model.onnx /path/tokenizer.json
python experiments/audit_dec12/inventory.py cross_engine=. scale=../review dashboard=../dash GRAPH=../GRAPH Biomed=../Biomed
```

From GRAPH run PYTHONPATH=src python ../audit/experiments/audit_dec12/graph_trace.py and pytest on tests/test_stats.py, test_literature*.py, test_sched*.py and test_e05*.py. From BioMed follow ARCHIVE.md pinned source setup, run python verify.py and python -m pytest -q tests. Scale tests live under experiments/phase1_final_200k/test_scale.py on its own branch.
