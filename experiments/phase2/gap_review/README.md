# Where Cross Engine loses scientific connections

Development audit on two separate lines of work. The published semantic-links branch af07e56 contains idea_lab and links. The more recent M1 reader was present in the separate local hybrid checkout at a13a3220e770f218d8d65b252c85a436c8738b9d. Its independent audit was active during this review. No edits to it, Claude jobs or registered experiments. No assumption that its results apply to the GitHub branch. No fresh confirmation data.

## Using Cross Engine on its own weaknesses

The three [search questions](questions.json) covered span and relation extraction, scientific claim verification and distant analogy. I pooled the first 20 SciSpace records per query and retained provider order. [Manifest](manifest.json) includes URLs and snippet hashes. The engines received the same 60 records, subject to their own deduplication. The same problem domain supplied all three questions. This is a tiny test of question sensitivity. The questions and interpretations were written by the assistant. No manual choice of endpoints.

* [Semantic links](results.json) retained 47 records and extracted 39 relations. Twelve had uncertainty or other flags. No exact path, one pair at cosine 0.80 and none at 0.85. The same pair surfaced for all three questions because candidate generation is independent of the question and ranking had only one choice. It connected [a paper discussing entity extraction](https://scispace.com/papers/attention-weight-is-indispensable-in-joint-entity-and-29jo95au) to [boundary assembling](https://scispace.com/papers/boundary-assembling-method-for-joint-entity-and-relation-3m2638ot). Cosine 0.822 linked “entity” to “entity pair”. The former does not supply both arguments. The first statement describes prior methods. Neither statement demonstrates an executable connection.
* [Idea Lab](alternative.json) generated 803, 592 and 587 typed paths. These are overlapping counts. Its first extraction proposal referenced span methods and negative examples, but “advantages entity” is not a measurement. The first verification and analogy paths paired 2-7 with 2-2, two descriptions of MedDiscovery. Different titles do not establish independent mechanisms. Preserve both versions and flag common lineage.
* These runs suggest **pair construction** as a tractable research question. The following diagnostic is the assistant's experiment. The engine did not author it. A universal compatibility gate would hide potentially useful bridges. Retain proposals and label whether an argument is absent, disputed, inferred or verified. Generate separate repair questions. Compare an unrestricted exploration queue with a queue of experimentally supported mappings at equal budget.

## Test of the apparent extraction bottleneck

The existing M1 CONTEXT_RESULTS report recorded 14/533 directed USED-FOR relations with 149 guesses on 100 already spent SciERC test abstracts. Supplying gold spans and types gave only 98 correct. Exact entity F1 was 0.282, metric F1 0.220 versus the dictionary's 0.281. Those are extraction results. They cannot measure scientific originality.

I retrained the existing reader on 350 training abstracts and replayed 50 development abstracts. The scorer predicts which ordered pairs express a use relationship. I counted the reference edges that could even be proposed before thresholding. Next I added dictionary spans, preferring neural types on identical boundaries, and scored the enlarged pool with the unchanged classifier. The matched arm uses the original number of accepted predictions separately for each document. All arms use the same train/dev files and model hashes.

|Arm|Ordered pairs considered|Reachable gold edges of 214|Predicted|Correct|F1|
|---|---:|---:|---:|---:|---:|
|M1 reader|3,888|45|91|10|0.0656|
|Union, original threshold|11,262|58|194|12|0.0588|
|Union, original output budget|11,262|58|91|9|0.0590|

This recovers the archived development baseline. A separate [environment run](diagnostic.json) with NumPy 2.3.5 gave 12/92 versus 8/92 at matched counts. Environment differences were not individually isolated. Only the pinned baseline should be compared to the archived score. This small post hoc comparison does not establish inferiority. It does show that brute-force expansion has no demonstrated benefit at fixed budget here.

### What to fix first

[Boundary audit](bounds.json) decomposes all 214 gold edges. For 45, both endpoint spans were exact. For 122 more, at least one predicted span overlapped each endpoint but the boundaries were wrong on one (85) or both (37). For 47, at least one endpoint had no overlap. A single long prediction can overlap both endpoints. These are diagnostics, never partial credit. Just three reference edges involved a gold endpoint overlapping another annotated entity. Nested entity support alone is unlikely to solve most errors in this sample. The 35 reachable edges missed at the decision stage still require work.

|Priority and weakness|Relevant work or product|Smallest informative test|
|---|---|---|
|1. Imprecise entity boundaries and direction|[PURE code and SciERC checkpoints](https://github.com/princeton-nlp/PURE), [paper](https://aclanthology.org/2021.naacl-main.5/), [boundary assembling](https://scispace.com/papers/boundary-assembling-method-for-joint-entity-and-relation-3m2638ot)|Propose limited left and right boundary alternatives around existing mentions. Compare with PURE on new labeled documents. Keep the scorer fixed first, then swap the scorer at fixed spans. Measure exact-pair coverage, direction reversals, F1 and compute. Published checkpoints can have training overlap.|
|2. A related sentence gets treated as evidence|[MultiVerS](https://arxiv.org/abs/2112.01670), [SciFact](https://aclanthology.org/2020.emnlp-main.609/), [scite](https://scite.ai/)|Annotate each premise separately as supported, disputed or unresolved with passage and attribution. Swap conditions and signs. Compare against lexical matching. Citation context is a lead, not a truth label.|
|3. Exploration narrows too early or produces duplicates|[SOLVENT](https://pmc.ncbi.nlm.nih.gov/articles/PMC6369801/), [CrossBridge](https://scispace.com/papers/crossbridge-finding-analogies-using-dimensionality-reduction-nqxmmw9f4l)|Retrieve by purpose and mechanism independently. Compare structural mapping versus cosine. Keep low-similarity paths, label missing links, group versions. Blind reviewers to strategy and count distinct defensible transfers under equal budgets.|
|4. No evidence that combinations beat single components|[Earlier composer](../composer/README.md), [prior memory replay](../idea_lab/README.md)|Against the strongest single component, run ablations and attempted falsifications. Compare to standalone LLM and RAG on the same hidden problems. Use passage-level review, testability, distinctness and success separately. Keep negative results.|

These are proposed comparisons. The literature pass used search snippets and a PURE repository check. I did not reproduce the outside systems, assess licensing for deployment or run paid services. The existing M1 papers and our new searches do not constitute a blind benchmark. The most useful loop is to ask Cross Engine for possible repairs, require a discriminating test for each, and keep its evaluator independent.

## Replay notes

Run the Python scripts in a scratch directory. For evaluate.py and alternative.py supply docs.json as an array of id, title, url and authorized abstract snippets in manifest order and copy questions.json there. SciSpace results may change. Use the parent [links environment](../links/README.md). The raw snippets are excluded. For diagnostic.py use the separate hybrid discovery_lab checkout, not the older published links reader. Required reader.py SHA256 daa6ad1fa07b143443f0b3dfb6849fc1094ab2a4bb5924d059ebf9f86d88c267 and contextual_vectors.py 9305a494ef5614275a81062990e3710253098d8c479db1dfecad4262eca4af98. Use its requirements-context.txt and the [SciERC data](https://nlp.cs.washington.edu/sciIE/). Set OPENBLAS_NUM_THREADS=1. The initial NumPy 2.3.5 run predates the extra boundary counts. Use the NumPy 1.26.4 run for the primary comparison.

```bash
python evaluate.py "$CROSS_ENGINE" "$MODEL" "$TOKENIZER"
python alternative.py "$CROSS_ENGINE"
python diagnostic.py "$DISCOVERY_LAB" "$TRAIN" "$DEV" "$MODEL" "$TOKENIZER" "$CACHE" > bounds.json
```
