# Can Cross Engine find a repair for missed scientific relations?

[Initial decisions](PLAN.md) · [Real outputs and literature IDs](suggestions.json) · [Implementation](repair.py) · [SciERC](outcomes.json) · [SciER](external.json) · [First gain and loss](cases.json)

## What came from the engine

The specific problem was that only 45 of 214 scientific use relationships had both required phrases available in the [previous dev replay](../gap_review/README.md). Two targeted SciSpace searches returned 40 records. We supplied all results to the existing Idea Lab operator without supplying combinations. It kept 33 works and identified 142 sentence atoms. The questions reflect the earlier diagnostic. This is guided problem solving, not a blind test of independent problem identification.

* The boundary question produced 921 candidate paths. The first suggested substituting [SEPT](https://scispace.com/papers/sept-improving-scientific-named-entity-recognition-with-span-2alzvkdqkd) for the approach discussed in [Full-span NER with boundary regression](https://scispace.com/papers/full-span-named-entity-recognition-with-boundary-regression-2nw4pwge). The first alternative from reopening the evaluation slot paired [boundary offsets](https://scispace.com/papers/a-boundary-offset-prediction-network-for-named-entity-1wpv9ov3qf) and SEPT. Source snippets discuss shifting boundaries and sampling fewer negative examples. The generated check “different scientific” was unusable.
* The noisy relation question produced 840 paths. The first connected [boundary assembling](https://scispace.com/papers/boundary-assembling-method-for-joint-entity-and-relation-3m2638ot) with [noise-robust joint extraction](https://scispace.com/papers/distantly-supervised-joint-entity-and-relation-extraction-5cho4qemkp). It gave no usable learning rule. I interpreted it as motivation for a secondary comparison of ranking with both endpoint and relation scores.

I designed the following experiment using the retrieved mechanisms. The local search, classifier, sampling policy and ranking formula are engineering choices. No reproduction of SEPT or the neural offset models. No evidence this sourcing strategy beats direct literature search.

## What changed

For each predicted scientific phrase, explore overlapping variants within two total token edits at the ends, respecting sentence boundaries. Train a logistic classifier on 350 SciERC training abstracts with one nearby incorrect span per annotated span where available. Features use the frozen contextual token vectors at both ends, adjacent words, average over the span and length indicators. No development annotations enter prediction.

Compare replacing each phrase with its best variant against retaining both and multiplying the existing relation score by both span scores. Multiplication is a ranking heuristic. It gives no calibrated probability. Preserve original outputs alongside these variants. Keep the existing scientific type, resolve identical spans by first insertion, freeze the relation classifier and match the original number of outputs on each document. Candidate compute varies. Correct directed USED-FOR edges require exact endpoint boundaries and order. This is a reading test, not a claim of new science.

## SciERC development results

50 previously explored abstracts, 214 gold edges. All arms issue 91 predictions. The primary replacement procedure uses up to one sampled negative.

|Procedure|Pairs scored|Reachable gold|Correct|F1|
|---|---:|---:|---:|---:|
|Original|3,888|45|10|0.066|
|Replace|2,984|88|17|0.111|
|Keep both|8,010|101|17|0.111|
|Keep both and rank jointly|8,010|101|19|0.125|

Replacement gained seven correct edges. Paired 95% document bootstrap interval +1 to +14. Joint ranking gained nine, interval +3 to +15. Sampling up to four negatives gave 18 and 19 respectively. Intervals use 5,000 draws and fixed fits. No adjustment for exploratory comparisons. No SciERC test labels used in this experiment.

First gain in document order, P84-1047, joins “entity-oriented” and “parser” into the required phrase. First loss, H05-1041, drops “single-snippet” from “single-snippet answers”. This motivates retaining competing readings rather than forcing a replacement globally.

## SciER transfer

I ran the one-negative model unchanged across 106 previously audited papers from the four [SciER PLM partitions](https://github.com/edzq/SciER/tree/db347813de379eb200e0813bbfee350d67e7c701/SciER/PLM). None entered training. These are annotated sentences and the schema differs. This is a transfer diagnostic, not an untouched confirmation sample. Each arm outputs 1,935 predictions for 3,451 annotated relations.

|Procedure|Pairs scored|Reachable gold|Correct|F1|Paired difference, 95% interval|
|---|---:|---:|---:|---:|---|
|Original|355,030|757|104|0.0386|Reference|
|Replace|300,162|986|97|0.0360|−7 [−26, 13]|
|Keep both|739,334|1,397|91|0.0338|−13 [−28, 2]|
|Keep both and rank jointly|739,334|1,397|99|0.0368|−5 [−22, 12]|

More of the required phrase pairs enter consideration but the global ranker selects fewer correct relations. All three intervals include zero. These data do not justify promoting a new default. A use relationship also does not establish a causal claim.

## Reproduction

Use Python 3.12, NumPy 1.26.4, scikit-learn 1.8.0, scipy 1.17.0, onnxruntime 1.32.0, tokenizers 0.23.3 and pytest. The three files in m1 are unchanged snapshots from this project's independent hybrid checkout at ff7a952fa4e5af4f95a4913d20abf7b66372ecae. Only the contextual reader, cache and input adapter are used. The optional legacy procedure function in reader.py requires the original hybrid environment. Use [SciERC](https://nlp.cs.washington.edu/sciIE/) train and dev only. BGE-small English ONNX and tokenizer hashes are in outcomes.json. Training and external data, raw search snippets, model and caches are excluded. Use authorized copies.

In a scratch copy of this directory, supply q0.json and q1.json in a separate search directory. Each contains query and docs, an array of id, title, url, abstract with the provider snippets in the order and hashes in suggestions.json. Exact replay requires the same search snapshots. The sibling idea_lab and facets folders must remain available. The reader experiment can run without search inputs. Use private scratch paths and load only the pickle generated locally by fit.py. Scripts overwrite their own result files in the working directory.

```bash
export PYTHONPATH="$PWD/m1:$PYTHONPATH" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python discover.py "$SEARCH" > suggestions.json
python fit.py "$TRAIN" "$MODEL" "$TOK" "$CACHE" "$PRIVATE/reader.pkl"
python repair.py "$TRAIN" "$DEV" "$MODEL" "$TOK" "$CACHE" "$PRIVATE/reader.pkl"
python inspect_cases.py "$TRAIN" "$DEV" "$MODEL" "$TOK" "$CACHE" "$PRIVATE/reader.pkl" > cases.json
python external.py "$TRAIN" "$EXT" "$MODEL" "$TOK" "$CACHE" "$PRIVATE/reader.pkl"
python local_only.py "$TRAIN" "$DEV" "$MODEL" "$TOK" "$CACHE" "$PRIVATE/reader.pkl" "$EXT"
python -m pytest -q test_repair.py
```

## Can we fix only selected relationships?

[Post hoc replay](restricted.json) preserves the original set of selected pairs as anchors. Move the ends of their two phrases independently with the one-negative model. Fall back to the original if a change would overlap the two arguments or duplicate another output. The original predictions remain available alongside the alternative readings.

|Data|Changed|Gained|Lost|Original correct|Repaired correct|95% interval on difference|
|---|---:|---:|---:|---:|---:|---|
|SciERC dev|46 of 91|9|1|10|18|+2 to +15|
|SciER|1,068 of 1,935|29|34|104|99|−22 to +13|

**Decision.** Retain original predictions. Offer shifted spans as optional readings when reviewing a connection. Showing every alternate on SciER would require inspecting 1,068 changes to encounter 29 new annotated matches. This is not established as cost-effective. The next useful comparison is a low-budget selector trained on incorrect spans from out-of-fold reader predictions, with the original reader and random alternate selection as controls. Measure rescued relations and damaged ones separately, including changed qualifiers. Avoid tuning further on these papers.
