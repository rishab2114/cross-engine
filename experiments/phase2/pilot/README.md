# Cross Engine development pilot · 12 December 2026

Based on 11f143f. No changes to registered measurement, prompts, historical data, original factorial or Claude jobs. [Scale guard branch](https://github.com/rishab2114/cross-engine/tree/codex/scale-guards-dec12/experiments/phase1_final_200k). [Literature decisions](REVIEW.md).

## Does a dense encoder improve source recovery?

Keep BM25 over titles and abstracts as the inexpensive baseline. The gain from including titles in BM25 is larger here than any observed advantage of the pretrained encoder over matched BM25. No evidence of equivalence or of scientific discovery. Both endpoints were supplied. Paper selection may favor exact lexical matches. Compare on independently authored cross-vocabulary queries before deployment.

|Input and scoring|MRR|Recall@5|nDCG|
|---|---:|---:|---:|
|TF-IDF abstract|.733|.870|.793|
|BM25 abstract|.792|.883|.836|
|TF-IDF title and abstract|.810|.961|.857|
|BM25 title and abstract|.892|.987|.920|
|BGE title and abstract|.891|.974|.918|
|BGE title|.824|.909|.865|
|BGE abstract|.808|.909|.851|
|BGE best sentence|.767|.870|.819|
|BGE best context|.838|.909|.874|
|BGE mechanism cue with fallback|.725|.857|.768|
|BM25 abstract and BGE context rank fusion|.849|.909|.881|

77 selection pairs, 77 distinct source papers, 70 unique query strings. One marked target each, other papers unjudged. The paired BGE minus BM25 MRR difference on matched text is −.001 with 95% percentile interval [−.055,+.052] across 10,000 bootstrap draws clustered by query. Descriptive, post hoc, no multiple-testing correction. No temporal interpretation. One relevant item per query means nDCG uses full ranks. Average metrics across exact ties. Dense scores use L2-normalized CLS dot products, so Euclidean distance would give identical order. No ANN needed at this size.

[Receipt](benchmark.json) includes all arms, paired intervals and 342 sentence offsets with abstract hashes. Context includes one adjacent sentence each side. Cue rules identified only 15 mechanism spans. Facet scores use the best matching cue sentence or the abstract when absent. Cue terms miss synonyms and confuse causal claims with incidental descriptions. These spans are candidates for annotation. They cannot certify mechanisms. Max pooling gives longer abstracts extra opportunities. No section or full-text data, no independent passage judgments. BGE truncates at 512 tokens, BM25 sees full text. Warm run reproduced all shared cold metrics exactly. [Cold timing](cold.json) covers the original run before adding matched lexical arms. Three CPU threads for ONNX, 76.2 seconds whole run, peak RSS 842,200 KiB. Cached run about one second. No paid APIs. Python emitted a telemetry device ID persistence warning and continued.

## Hidden target repair

[hidden.py](hidden.py) isolates a proposed future rerun. Both target and alternatives must satisfy the same historical eligibility. Remove known positives from alternatives, deduplicate ordered pairs, shuffle, preserve complete pools and ties, log exclusions. Compare three seeds in random and frequency-within-factor-two plus home-field matched pools. Field is a coarse proxy, not topic matching. No pooling across seeds as independent observations. The real rerun is blocked on the exact frozen corpus. Three local fixtures cover pool construction, ties and portfolio retention. No stored historical rank was changed.

## Composition and falsification

[Composition](composition.json) preserves title spans, source hash, proposed roles and assumptions. Its two orderings retain the same four possible groups of two or three elements. Typed ordering prefers more annotated relations by construction. This deliberately simple example gives no independent quality comparison. No advisory LLM was run. The maintenance transfer is speculative. Kreter et al. DOI 10.1016/j.ejor.2015.11.021 supports broad terminology in the title. The scheduling conventions, maximum lag, interruption and release behavior still require primary-source verification.

[Interaction](interaction.json) uses independent enumeration on the six-task E01 model. Vary first break day 0–6 and B-to-D maximum start separation 4–9 with all else fixed. For each of 42 settings solve all four cases. The interaction equals joint makespan minus calendar-only minus lag-only plus neither. All 168 were feasible. The original value +3 occurred in six settings. Overall 22 positive, 18 zero, 2 negative. Negative interaction means less delay than the additive estimate, not an improvement from imposing constraints. This is a deterministic sensitivity grid with a shared instance, not 42 independent projects or proof about actual outages. The proposed universal positive effect would fail. Test the conditional prediction on disjoint projects before transfer.

[Symbolic fixtures](symbolic.json) distinguish structural equivalence from context compatibility in six hand-specified logistic examples. Positive variables, explicit bijective role mappings, fixed scope tags. Unknown roles or missing conditions abstain. No automated extraction or dimensional inference.

## Reproduce

Python 3.12, numpy 2.3.5, scikit-learn 1.8.0, scipy 1.17.0, rank-bm25 0.2.2, sympy 1.14.0, onnxruntime 1.32.0 and tokenizers 0.23.3. Obtain [BAAI BGE-small-en-v1.5](https://huggingface.co/BAAI/bge-small-en-v1.5) onnx/model.onnx and tokenizer.json, compare SHA256 with benchmark.json. No model files redistributed. Use a private cache. From this directory each script emits JSON to stdout except hidden.py which streams JSONL.

```sh
python benchmark.py /path/model.onnx /path/tokenizer.json /path/cache
python composition.py
python interaction.py
python symbolic.py
python literature.py /path/to/saved/arxiv/*.html
```

At repository root run `python -m pytest -q tests experiments/phase2/pilot/test_pilot.py` (55 passed with one plugin deprecation warning). After the frozen file is restored, `PYTHONPATH=src python experiments/phase2/pilot/hidden.py` rebuilds in memory. Do not replace it with a current re-fetch.

## AIR pilot addendum

Extend the [unsent concept note](../../recheck/AIR.md) with a concrete question. Can experts predict the sign of the deadline–calendar interaction after seeing a retrieved mechanism? Compare matched BM25 and BGE packets with and without typed conditions. Blind source labels, randomize order, report abstention and per-condition errors, and reserve unseen project families. Request source verification and a separate practitioner feasibility assessment. Keep discovery interest scores separate from formal correctness. No outside contact, confirmation set or expert scoring has occurred.
