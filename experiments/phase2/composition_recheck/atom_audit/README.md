# Phase 2B atom audit • 20 December 2026 UTC

[Paper and implementation comparison](PAPERS.md) · [Original-record diagnostics](build/audit.json) · [Expanded inventory](build/inventory.json) · [Order and ranking results](results.json)

## Findings

The earlier four altered selections warranted a larger comparison. I tested all 20 existing economics and transport questions using one base generation and one deterministic paper derangement per question. All five works move, while their letter identifiers, quote text, grammar enumeration, seed and model remain fixed. The base order is the archived whole-quote packet. This is 40 new **selection prefixes**, not 40 complete hypotheses. Generation stops once the two pointers have been produced, with a 24-token ceiling. All 40 were readable. The four earlier comparisons used two of these questions, so do not pool the counts.

* The ordered pair changed in 20/20 cases, a descriptive Wilson interval of 84–100%. The donor changed in 18/20 and the recipient in 16/20. Twelve pairs had no atom in common.
* The donor came from the first displayed paper 15/20 times originally and 13/20 after moving it. Ten selections in each condition crossed papers. Two base responses and one moved response picked the exact same atom twice.
* This is evidence of sensitivity to serialized context in this model and prompt. It cannot identify atom quality as its cause. There was one permutation per question, no new identical-input noise arm, and no counterbalancing of alias names. The earlier repeat results remain relevant. [All model prefixes](paired.json).

## What was wrong with the records?

I checked every original span and abstract digest over 100 papers. The 202 original spans are recoverable in the supplied abstracts. They have just one label each, with 95 purposes, 74 methods and 33 mechanisms. They covered 99 works. Ninety-nine records contain textual cues for additional roles. Boundary checks flag 44 open left edges and 44 open right edges. The sets overlap. Some fragments are legitimate. Two quotations cut through possessives. Fifteen labels omit a modal cue from the quote and seven omit a negation cue. These heuristic flags are review leads, not counts of proven scientific errors.

| Source | Problem | Consequence |
|---|---|---|
| W2153072042 | The quotation stops at “depending on a person” before “’s walking attitudes”. | The modifier identifying the relevant condition disappears. |
| W2595090433 | One original quote begins “his paper” because the initial T is separated by line breaks. Another ends at Iran before a possessive. | Verbatim substring checks can pass broken boundaries. Keep offsets and full parent context. |
| W2093689735 | The GARCH-M statement reports a result as well as a method. | A single role hides a useful relation. The source also discusses both directions, relevant to prior art. |
| Australian Medicare expenditure abstract | The claim about proximity to death is introduced as “they argue” after a discussion of earlier work. | Converting it to an unconditional finding loses attribution. |
| Walking and mobility examples | “Would cause”, “may remodel” and “should lead” convey different uncertainty. | A compressed label should not silently upgrade these to observed causal effects. |

## What changed

The existing inventory remains intact. The separate [occurrence index](occurrences.json) contains **860 predicate candidates from 607 parent sentences across 100 works**. They are a finer-grained representation and overlap the original inventory. Do not add 860 to 202. Of the new predicate anchors, 649 fall outside all earlier quotes for the same paper. Records retain the abstract hash, character offsets, local sentence and neighboring bounds, grammatical arguments and passive voice, plus multiple facet, scope, negation, attribution and uncertainty cues. The compact file stores indices; replay reconstructs text from the original records. These are abstract snapshots, not verified full publication versions. A sentence can contain multiple propositions. Condition and modality cues are deliberately broad, not resolved logical scope.

Of the 860 interpretations, 47 suggest influences, 43 inputs and 27 outputs. The other 743 have unknown interfaces. I reviewed all 27 output candidates against their parent sentences. Six refer to measured or modeled results, including predicted firm growth and calculated administrative costs. Eleven are generic or incomplete, six are other outcomes or aims, three describe associations, and one concerns data acquisition. These are developer judgments, recorded by unique occurrence prefix in evaluate.py. Even the six require input, units, population and scope checks before a transfer can be justified.

Applied BGE-small to compact arguments with cues and reused the hybrid port of Alien's UMAP/HDBSCAN helpers. The [vocabulary](vocabulary.json) contains 62 provisional multi-work groups and 191 unclustered occurrences. Every occurrence is retained once. Forty-six groups mix role hints. For example, the congestion group combines “lags behind primary congestion” with generic reporting clauses. The central occurrence is a pointer, not a canonical scientific definition. With clustering parameters changed from (5,3) to (8,4) on the same reduction, noise increased to 211, adjusted Rand index .505 including noise. Group stability and semantic purity remain open. This does not reproduce Alien's distillation and naming stages.

## What the order fix does

The new optional path enumerates 30,366 ordered cross-work pairs within the original five-paper pools. It ranks them by query context and separately by lexical overlap of proposed output and input, with explicit roles and query similarity as tie-breakers. Canonical occurrence IDs determine order on equal scores. Both complete rankings reproduced exactly for reversed input on all 20 questions. All 120 paper orders per question yielded the same sorted input IDs. The full ranking was computed for the original and reversal only. Four first-ranked role pairs had positive lexical overlap versus zero in the context view. This is expected from the ranking formula and earns no scientific credit. No minimum overlap or plausibility threshold was imposed.

The packet exporter gives the generator one ordered pair at a time with fixed identities, full quotations and surrounding context. It preserves uncertainty and marks unresolved connections. It does not force scientific approval. The new path has not yet been compared for blinded proposal quality and does not make the original LLM invariant. The archived generator and registered tasks are untouched.

## Replay

Run from this directory in a fresh environment with Python 3.12, spaCy 3.7.5, en_core_web_sm 3.7.1, NumPy 1.26.4, scikit-learn 1.8.0 and pytest. Six tests passed. The replay regenerated the two inventory receipts, the occurrence index and paired and ranking results exactly, checked all vocabulary memberships and emitted 120 single-pair cards (three ranks per view per question). The script uses saved selection prefixes and vocabulary memberships by default.

```sh
python -m pytest -q test_atoms.py
bash replay.sh /tmp/new-atom-run
# Optional regeneration in compatible model environments with existing weights
python prefix.py /path/to/qwen.gguf /tmp/new-prefixes
python vocabulary.py /tmp/new-atom-run/propositions.json /path/to/bge.onnx /path/to/bge.json /tmp/new-vocabulary.json
```

For the prefix replay, each request uses a fresh llama-cpp-python 0.3.38 context, temperature .3 and the saved GGUF hash. Concatenate the sorted per-request JSON objects into a JSON array for evaluate.py. For vocabulary generation use the prior M1 ONNX encoder and tokenizer whose hashes are in vocabulary.json, umap-learn 0.6.0, NumPy 2.3.5, scikit-learn 1.8.0, tokenizers and onnxruntime, with single-threaded Numba and OpenBLAS. Use a separate environment from spaCy. The first clustering launch lacked tqdm and the next lacked the snapshot encoder in the temporary checkout. I restored those dependencies before the successful run. No weights, private credentials or external full texts are included.
