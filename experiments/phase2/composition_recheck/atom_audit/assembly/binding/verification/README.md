# M1 verification • 21 December 2026, 12:29 SGT

Development evidence only. Frozen [review and plan](PLAN.md) at 5391a6b before comparing the predicted pairs. No registered study changed, no new research papers added. All scores below retain the prior data splits.

## Qualified relationships

[Per-tuple audit](misses.json) · [scope groups](groups.json) · [sensitivity experiment](sensitivity/results.json)

Six of 33 qualified tuples matched exactly. Each of the remaining 27 is traced to the record and half-open token offsets of both arguments, predicate and qualifier. A boundary error means an overlapping span of the correct type existed. An absent span has no such overlap. Binding failures count only when both necessary endpoints were present.

|Error class|Tuples|
|---|---:|
|Missing or misbounded spans only|21|
|Spans and incorrect binding among available endpoints|5|
|Binding only|1|

19 lacked any qualifier overlap, two had qualifier boundary errors. Arg0 was missing or misbounded 19 times, arg1 13 times and the predicate 12 times. These overlap. No modifier attachment was missing when both correct endpoints were present in this set. Post-hoc manual grouping found 18 distinct qualifier spans in 17 records. 13 failed tuples concerned population or condition, 11 time or stage, three place. Repeated coordinated arguments make tuples dependent.

We retrained only the qualifier CRF, giving each qualifier-positive training record three times the weight of a negative one. On 23 validation records exact qualifier F1 fell from .364 to .333. On the previously inspected 100 records the correct count stayed 17, predictions rose from 28 to 31, F1 fell from .447 to .430 and qualified tuple recovery remained 6/33. Keep the prior weights. Next test an explicit time, population and location span proposer with shared scope across coordinated findings. Use fresh labels before claiming generalization.

## Review of 45 provisional relationships

[Source reference](blind.psv) · [All comparisons](review.json) · [Separate model outputs](nli.json)

One assistant read the highlighted predicates in source sentences with abstract context available. It had prior project knowledge. The source readings were frozen before printing the new candidate pairs. The sample was selected using predictions, so it cannot estimate recall. A second check used a separately trained [MiniLM natural language inference model](https://huggingface.co/cross-encoder/nli-MiniLM2-L6-H768/tree/b95119ce93d3e065de6214e38cd4a97b0f2f2c6d). No independent human adjudication was available. Neither check establishes scientific truth.

45 occurrences in 31 abstracts generated 60 pair predictions. Best pair per occurrence after article and punctuation normalization, allowing symmetric association and one of the listed alternatives:

|Source check|Occurrences|
|---|---:|
|Exact endpoint pair|16|
|Partial phrase overlap|2|
|Wrong argument|2|
|Context, aim, eligibility or reporting|18|
|Unclear|7|

An exact pair can still omit sign, timing, modality or a coordinated alternative. Four exact occurrences are explicitly modal (3, 8, 9, 36). Row 23 has opposite directions for different walking purposes. Row 25 has two exposures with opposite effects. Row 26 loses the negative sign if read as an isolated extracted triple. Row 35 refers back to purposes in nearby text. Row 36 includes an erroneous self-link alongside the exact one. Counting all pairs rather than best-of-row gives 18 exact, three partial, four wrong, 26 context and nine unclear. Row 16 has a non-English noun mistaken for a predicate. A context classification describes relevance to a two-argument claim, not the value of the passage.

The NLI check concatenated argument, predicate and argument. It accepted 55/60 against the source sentence, 56/60 with arguments reversed and 0/60 against the next different paper. It accepted all four wrong argument pairs and 24/26 context pairs. Some predicates are symmetric and raw triples may be ungrammatical, so reversal is a stress test. NLI is unsafe as an acceptance rule here. Preserve all candidates and obtain independent readings on the existing blinded cards. Do not count 16 as independently confirmed discoveries.

## Cross-sentence reasoning

[Antecedent results](coref/results.json) · [Joint source and reference checks](chain/stats.json) · [In-domain suggestions](contextual.json)

Inspired by [DyGIE++](https://aclanthology.org/D19-1585/), we implemented a lightweight separate reference linker, without claiming model parity. Fit a logistic pair scorer on SciERC's 350 training documents using mention overlap, heads, acronym cues, types, sentence proximity and pronoun features. Only prior sentences are eligible. Each query counts once if any earlier mention belongs to the same annotated cluster. Oracle mentions combine annotated entity and cluster spans. The selective ranking reports positive margins separately. All suggestions remain available.

|Split and mentions|Exact string correct / proposed|Positive margin correct / proposed|Reference queries|
|---|---:|---:|---:|
|50 development papers, annotated mentions|47 / 75|62 / 90|153|
|100 previously inspected papers, released PL-Marker mentions|83 / 173|87 / 163|287|

The latter run improved precision from 48.0% to 53.4% and recall from 28.9% to 30.3%. Only 237 references were reachable with released spans. Always choosing a prior mention found 184 true matches among 1,387 suggestions. Nearest alone found 43. No claim of statistical superiority.

Attach one earlier reference to either endpoint of each existing USED-FOR prediction. Require both the starting link and earlier mention to match independent annotations. Exact matching yielded 32/86, positive margins 36/98 and unrestricted ranking 77/811. The positive-margin set added four correct chains at slightly lower precision. These checks validate two links, not inferred causation. No source spans are replaced.

Across the 45 in-domain occurrences, a noun-phrase adapter proposed 110 antecedents for 41 occurrences. Only one scored above zero, linking foreign direct investments to the broader term foreign investments. Subset and identity differ. Treat this as unresolved. Domain shift and missing scientific entity types limit portability.

## Transfer experiments

[SciREX results](portfolio.json). Same 66 papers and 251 hidden task references as the prior diagnostic. Leave one paper out, disclose method, material and metric, generate the same candidate pool from other papers and select five. The benchmark uses annotated mentions and identities. This is a retrieval proxy for mechanism transfer.

|Arm|Recovered at five|Distinct tasks proposed|
|---|---:|---:|
|Popularity|43|7|
|Material only|78|21|
|Metric only|139|20|
|Shared roles|144|24|
|Reciprocal rank fusion|134|21|
|Maximal marginal relevance|137|22|

[RRF](https://doi.org/10.1145/1571941.1572114) adds reciprocal ranks with offset 60 across shared roles, metric and material. [MMR](https://doi.org/10.1145/290941.291025) trades reciprocal shared-role rank against maximum token Jaccard similarity to previous choices with relevance weight .7. Diversity here is unique task IDs across the portfolio. Neither transfer improved recovery or portfolio coverage. Paired 2,000 work bootstrap intervals for recall differences vs shared roles were [−.086, −.008] and [−.078, 0] respectively. Shared training folds, spent labels and name shortcuts limit inference. Keep the shared-role baseline.

## Reproduction

Run in an empty directory using absolute paths. CODE is this directory. BASE is the original atom_audit with build/propositions.json and the sibling design at ../../composition_2b/design.json. B is the prior binding run containing domain/index.json, audit/metrics.json, audit/predictions.json and train.syntax, val.syntax, claims.syntax, val.json. Its parent contains train.json, claims.json and full_frames.json. See [earlier setup](../README.md). TRAIN, DEV, TEST are SciERC JSONL, PL is released PL-Marker test mentions, REX is SciREX dev.jsonl. NLI contains config.json, tokenizer.json and model_quint8_avx2.onnx at the pinned revision. Use the previous Python stack with ONNX Runtime 1.32.0 and tokenizers 0.22.2. No source abstracts or model weights are republished.

```sh
export PYTHONPATH="$CODE:$CODE/..:$CODE/../..:$CODE/../../../interfaces:$PYTHONPATH"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python "$CODE/packet.py" "$BASE" "$B"
python "$CODE/audit.py" "$B"
python "$CODE/group_errors.py" misses.json groups.json
python "$CODE/nli_check.py" "$NLI" "$B/domain/index.json" nli.json
python "$CODE/context.py" "$TRAIN" "$DEV" "$PL" "$TEST" coref
python "$CODE/propagate.py" "$B/../full_frames.json" coref/links.json "$TEST" chain
python "$CODE/contextualize.py" "$TRAIN" "$B/domain/index.json" contextual.json
python "$CODE/reweight.py" "$B" sensitivity
python "$CODE/portfolio.py" "$REX" portfolio.json
python -m pytest -q "$CODE/test_verification.py" "$CODE/../test_binding.py" "$CODE/../../test_m1.py" "$CODE/../../../interfaces/test_interfaces.py"
```

29 focused tests passed. The source comparison, exact failure audit, reference predictions and reference metrics matched byte for byte on a second run.
