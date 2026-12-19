# Direct evidence references • 19 December 2026 UTC

Follow-up to the [composition recheck](README.md). Development questions only. All 202 extracted atoms from 100 works have distinct IDs. The 20 base packets expose 173 complete atoms. The 60 reference requests cover those questions, unchanged repeats and first-work swaps. Only six generations ran, on the first question in each field. No main results or external services were used.

## Implementation

Each atom identity hashes the work ID, abstract digest, Unicode character start, verbatim text, type and label. The abstract digest identifies this text snapshot only. It cannot establish publication version history. Ambiguous or missing spans stop inventory construction. Each request uses compact aliases such as A2 (first work, second original atom). Only visible aliases can be selected by the grammar. A swap can change the meaning of A2. The resolver compares stable IDs, checks the request identifier and returns the original quote with half-open offsets, work and version. The request digest binds the variant, annotated prompt and seed. These identifiers are provenance aids, not authentication of model output.

The same whole-quote selections as v2 were used. Inline identifiers add characters. The prompt, grammar and generation cap changed too, so this pilot cannot isolate a treatment effect. The model may abstain, select the same work twice or propose an unconventional bridge. The review retains every answer including failures. Only selected atom pointers are constrained. Free text remains unverified.

## Results and manual review

All six responses parsed and all twelve pointers resolved by construction. Three responses used distinct works. Four selected the first two available atoms in order. Always selecting the first two would give one distinct-work pair. Uniform sampling without replacement over ordered visible atom pairs yields 5.2 expected distinct-work pairs across the six packets. These controls measure source diversity only. The sampler excludes identical atom pairs, which the generator is allowed to choose. The base and repeat selected the same stable pair for inflation and different pairs for transport. Both swaps changed the pair, as expected because both base selections used the replaced work.

I inspected the resolved quotes and answers. I looked for an explicitly supported donor output, a target input it could supply, and a prediction with a refuting observation. No response met all three requirements. This is a developer assessment. Independent scientific ratings remain pending.

| Question and condition | IDs | Passage-level assessment |
|---|---|---|
| Inflation base | A1 → A2 | A1 gives the aim. The result attributed to A1 appears in A2. A3 alone leaves the bridge unspecified. |
| Inflation repeat | A1 → A2 | Same paper again. The result is repeated as its own falsifier. |
| Inflation swap | A1 → B1 | Eight fields consist entirely of identifiers. Neither a transfer nor a test is described. |
| Traffic base | A1 → A2 | A1 proposes a congestion criterion. A2 describes the Beijing data. The cost model introduced in the bridge is in C2. The falsifier says “no”. |
| Traffic repeat | A2 → B2 | A2 identifies the data source. B2 does not specify Beijing data as input. The proposed falsifier repeats the data description. |
| Traffic swap | B2 → C2 | The two methods concern evaluation and costs. The model names C2 as the bridge without specifying which measured output would enter the cost calculation. |

## Replay and independent review

Run from this directory with the dependencies in README. The saved answers are in [ref_responses.json](ref_responses.json). Offline replay requires no model. The pilot used the same local GGUF as v2, fresh ChatML contexts, 384 tokens, temperature 0.3 and llama-cpp-python 0.3.38. Its weight digest is in every response.

```sh
python ref_controls.py
python -m pytest -q
# Optional regeneration with compatible local weights and fresh output paths
python atom_refs.py /path/to/model.gguf /tmp/refs
python ref_review.py /tmp/refs /tmp/ref-review
```

Fourteen focused tests passed. The export retains raw responses and a private mapping. Give independent reviewers only review.json, which hides the arm and condition labels. Rate each role against its quote and abstract separately from plausibility and falsifiability. Record uncertainties and disagreements. Never infer compatibility from a valid pointer. A useful next control is to randomize display order while preserving stable IDs, then compare selections across orders. Evaluate role extraction separately before scaling generation.
