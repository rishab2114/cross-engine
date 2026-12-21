# M1 qualification, argument binding and evidence | 21 December 2026, 12:12 SGT

Experimental extension of [assembly](../README.md) on the existing data. No candidate pruning or edits to frozen records. The external evaluation uses the previously inspected SciClaim split. Treat results as development evidence. The economics and transport abstracts have no independent reference labels.

## What improved

[Exact scores and ablations](audit/metrics.json) · [validation](dev_replay/metrics.json)

We trained six separate linear-chain conditional random fields on the 238 positive PubMed training records. Separate tag sequences preserve overlap across types. The features include neighboring words, part of speech, dependencies, syntactic heads and word shape. A logistic classifier learns each of arg0, arg1 and modifier attachment separately using distance, intermediate predicates, lexical and dependency features. Associations retain source offsets. The prior independent token classifier, argument perceptrons and nearest attachment are replayed unchanged for comparison.

The 23 validation examples favored the new spans with the earlier argument classifier for triples (.578 vs .512 with new binding) and the new attachment model for modifiers (.491 vs .464). We chose that hybrid before scoring the 100 previously inspected examples again. The all-new pipeline scored .352 for triples and .255 for qualified triples there. Keep both versions, with the validation-selected hybrid as the primary comparison.

|Exact task|Earlier F1|Hybrid F1|Correct / predicted / reference|Paired F1 difference 95% interval|
|---|---:|---:|---:|---:|
|Qualifier span|.081|.447|17 / 28 / 48|+.204 to +.522|
|Factor role|.263|.406|103 / 217 / 290|+.085 to +.203|
|Modifier attached to correct predicate|.269|.488|61 / 81 / 169|+.121 to +.317|
|Two arguments with their predicate|.155|.337|31 / 70 / 114|+.107 to +.265|
|Triple and attached qualifier|0|.235|6 / 18 / 33|+.047 to +.419|

Micro F1 with exact token boundaries. Intervals use 2,000 paired record resamples with seed 73. Records may share source papers. These intervals exclude training uncertainty and multiple comparisons. Triple references are derived by crossing arg0 and arg1 links to a shared association. This can overgenerate coordinated arguments. A qualified triple additionally requires a qualifier attached to that same association. This test does not verify numerical values, units, causal validity or cross-sentence scope.

## In-domain application

[Summary](domain/summary.json) · [Offset index](domain/index.jsonl)

The pipeline processed 607 distinct sentences from the same 100 papers. It recorded 258 candidate triples, 22 with a bound qualifier. Each of 860 original predicates retains its own UID and sentence pointer. We attach triples to an occurrence only where the predicate offsets overlap. Sentence-level alternatives remain available. There are 58 matched occurrences, seven with a qualifier, including 45 matched occurrences in the original 743 unknowns overall. These 45 may overlap earlier tentative findings. They are unreviewed, and subtraction from 743 would overstate progress. Use the original blinded review to verify scope, role and missing evidence. Offsets are half-open character positions in the original abstract.

## Source support and method transfer

[Ranking audit](grading/evidence.json) · [All 546 candidates](grading/ledger.jsonl) · [Separate reference checks](grading/reference.json)

Source token hashes, text slices and donor version hashes were checked. The 500 routed suggestions include 232 whose source USED-FOR edge matches SciERC in the stated direction. Nine match in reverse. Absence from the annotations cannot disprove a claim. Requiring shared words on both endpoints would retain 366 suggestions, only 159 with an annotated source match. Preserve every candidate.

Rank the same 500 using extractor vote count, then predicted Method role, then the original lexical score. Top 25/50/100/200 contain 17/35/73/120 exact directed source matches, compared with 17/28/50/98 for lexical ranking. The score measures only support for the starting relationship. Source support, donor relevance and success of a transfer are distinct. The ledger keeps transfer unverified by default and the experimental receipt below records the specific intervention.

**Negative control.** Rows 190 and 196 both have annotated source relationships in N04-1022. Alien assignment 64027 from zvCSNsoyKW describes candidate consensus for minimum Bayes risk decoding. Assignment 81076 from g6nn2AijDp discusses a different mechanism, dynamic restriction for contrastive decoding. Shared decoding vocabulary failed to distinguish them. This is a developer-inspected contrast, not a blind donor evaluation. Released Alien conceptualizations are secondary descriptions and were not independently verified against full papers.

**Executed transfer.** [Results](experiment/results.json). We selected the first mechanism manually and adapted its average candidate agreement objective to extraction. Five bootstrap-trained hybrid models each produce one set of edges per record. Choose the set with greatest mean pairwise edge F1, with empty-empty agreement one and deterministic first tie. Compare against the full-data hybrid, first bootstrap, edge majority and a shuffled choice of model index using the same five outputs. Shuffling preserves each record's own candidates. The full-data single model costs less. No test labels are supplied to the selector.

|Outcome|Single|First bootstrap|Vote|Consensus|Shuffled|
|---|---:|---:|---:|---:|---:|
|Triple F1|.337|.322|.310|.320|.257|
|Qualified triple F1|.235|.269|.140|.204|.078|

Consensus minus single for triples was −.017 with paired interval −.090 to +.047. This adaptation does not justify replacing the simpler model. Keep it as an alternative. The original translation mechanism itself has not been evaluated here.

## Replay

Use a new output directory. Python 3.12, python-crfsuite 0.9.11, spaCy 3.7.5 with en_core_web_sm 3.7.1, NumPy 1.26.4, scikit-learn 1.8.0. CODE points to this binding directory. Use the [SciClaim PubMed files](https://github.com/siftech/SciClaim/tree/main/PubMed) train_pos_pubmed_238.json, val_pos_pubmed_23.json and test_pubmed_100.json copied as train.json, val.json and claims.json. See [parent run instructions](../RUN.md) for the fixed design, SciERC test, full_frames.json and Alien clusters. Use a filesystem path for each input variable.

```sh
export PYTHONPATH="$CODE:$CODE/..:$CODE/../../interfaces:$PYTHONPATH"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python "$CODE/parse.py" train.json val.json claims.json
python "$CODE/evaluate.py" train.json val.json dev_replay
python "$CODE/evaluate.py" train.json claims.json audit
python "$CODE/apply.py" "$PROPOSITIONS" "$DESIGN" train.json audit/models domain
python "$CODE/evidence.py" "$FULL_FRAMES" "$SCIERC_TEST" "$CLUSTERS" grading
python "$CODE/transfer.py" train.json claims.json experiment
python "$CODE/compact.py" domain/index.json domain/index.jsonl
python "$CODE/compact.py" grading/ledger.json grading/ledger.jsonl
python -m pytest -q "$CODE/test_binding.py" "$CODE/../test_m1.py" "$CODE/../../interfaces/test_interfaces.py"
```

23 tests passed. The final extraction evaluation replay matched the saved metrics and prediction fingerprint byte for byte. Model binaries, source texts and full third-party datasets are excluded. Inspect the 27 missed qualified triples and cases where two different associations have similar arguments before expanding the data pool.
