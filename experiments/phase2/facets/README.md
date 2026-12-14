# Similarity indexes · 13 December 2026

**Index format 2, 14 December 2026.** Build in a new directory. Earlier caches lack the required manifest. Keep all metadata, checksums and matrices together. Keywords now enter the sparse vocabulary. See the [repair log](../../audit_dec14/REPAIRS.md).

Isolated local prototype. No change to the registered engine, Claude jobs, corpus, scoring rules or holdouts. Existing engine uses BM25, TF-IDF/LSA, keyword centroids and paths. The new index keeps alternative views independently searchable. It has no mandatory topic filter.

## What works

[Coverage](coverage.json) counts nonempty lexical vectors on 77 selection abstracts. Every view has a persisted sparse TF-IDF matrix and optional BGE-small matrix. One shared vocabulary and one pretrained encoder. Exact cosine, nonpositive matches suppressed in direct search. With --combine, reciprocal rank fusion at 60 retains matches from either channel. A paper-only match can have no matching facet span. See component scores and positions before interpreting.

|View|Papers|Meaning and limits|
|---|---:|---|
|paper|77|Title plus abstract|
|concept|77|Title plus optional keywords. These 77 have titles only. No entity resolution|
|context|49|Union of selected method and finding sentences with one neighbor each side|
|method|34|How the work was performed|
|finding|34|Reported result, without entailment verification|
|problem|31|Purpose cues or supplied objective label|
|background|31|Background plus objective. Identical to problem on this input because no supplied background labels exist|
|mechanism|15|Candidate explanatory phrases|
|constraint|7|Assumption and requirement cues|
|structure|7|Math terminology only. No equation matching here|
|limitation|5|Candidate caveats|

Coverage is not correctness. On a dense method search for market equilibrium a result sentence in W2097300957 was tagged by the word model. Inspect the returned sentence list, zero-based positions, work identifier and record hash. Terms, negation, units and causal direction remain unverified. Semantic similarity cannot establish transfer or complementarity. Missing labels stay empty. The index has no canonical idea resolution, compatibility model, typed complement search or autonomous generator. Results apply to this sample only.

## Try it

From this directory with Python 3.12, scikit-learn 1.8, scipy 1.17 and numpy 2.3.5. Supply a new private folder on each build. The default uses repository selection sources. For custom authorized JSONL supply --input with id, title, abstract (text or sentence array), optional keywords array and optional aligned pred_labels. Recognized labels are background_label, objective_label, method_label and result_label. Others remain unassigned for those roles. Keep generated indexes private because they contain source text.

```sh
python search.py build /tmp/ce-lex
python search.py search /tmp/ce-lex --query "market equilibrium" --facet method --combine -k 5
python search.py build /tmp/ce-dense --dense /path/model.onnx /path/tokenizer.json
python search.py search /tmp/ce-dense --query "market equilibrium" --facet finding --dense /path/model.onnx /path/tokenizer.json
```

Dense model and library versions follow the [BGE pilot](../pilot/README.md). CLS normalization, 512 token limit, batch 8, shared duplicate-text encoding. Input hashes bind model and index metadata. Only load trusted local files. No hosted service or scale timing claim. Empty or sparse facets and tail truncation can omit support.

## External evaluation

[Mysore et al., CSFCube](https://github.com/iesl/CSFCube/tree/7ffe012c1d92c470f185fc086086caf5b8e05ef3), CC BY-NC 4.0, noncommercial research use. No source papers or annotations redistributed. Run python evaluate.py /path/to/CSFCube at that revision. See [plan](PLAN.md) and [per-query output](csfcube.json).

4,207 papers. 24 fold1_dev query-facet tasks, 19 distinct query works, 2,549 candidate slots. Only these tasks scored. No tuning on relevance. Full collection used for unsupervised IDF. Query and candidates use supplied predicted sentence labels. Human adjudication provides relevance grades. These results do not evaluate the 77-paper heuristic extractor or BGE. Linear gain nDCG@10 with tie averaging. Paired 95% percentile intervals over 10,000 query-work bootstrap draws. This is a local diagnostic, not a reproduction of official leaderboard scores.

|Goal|Title + abstract|Facet|Facet with paper fallback|Fusion|Fusion minus paper interval|
|---|---:|---:|---:|---:|---|
|Background|.683|.635|.631|.658|−.129 to .059|
|Method|.299|.330|.252|.363|−.030 to .194|
|Finding|.621|.604|.543|.652|−.027 to .088|
|All|.534|.523|.476|.558|−.029 to .080|

The first run stopped on a self-match. Retain original pools for reporting and show a sensitivity removing query 8781666 from its own result pool. Overall paper .524 and fusion .547 after removal. No winner established. Candidate facet absent for 124 slots. Mixing raw fallback scores from differently sized text fields reduced overall performance. Prefer retaining separate rankings. Test learned role extraction and variable/condition checks on independently labeled cross-field problems before deciding on deployment. Full external rerun reproduced JSON byte for byte.

## Audit follow-up

The new [comparison utility](../../audit_dec12/compare_counts.py) accepts completed analysis receipts. From repo root run PYTHONPATH=src python experiments/audit_dec12/compare_counts.py results/analysis_pilot.json. Six comparisons with matching Holm treatment in each of [original](../../audit_dec12/pilot_counts.json) and [widened](../../audit_dec12/widened_counts.json) two-question pilots showed no decision changes. These share questions. The sensitivity recomputes both versions from the panel and does not authorize changing the frozen test. Main results remain unavailable. The analysis patch excludes pilot agreement, controls and search audit from main reports and returns missing co-mention means as null. No historical outputs overwritten. 76 tests passed with one pytest plugin warning across tests, audit_dec12/test_logic.py and the pilot and facets tests under experiments/phase2.
