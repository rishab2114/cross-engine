# Finding testable questions across papers

[Frozen plan](PLAN.md) · [Source-linked output](results.json) · [Worked questions and failure examples](WORKED_EXAMPLES.md)

## Recount of the historical study

Recounted the 2,000 stored primary labels from revision `1fe694f`. “Earlier match” and “no match found” describe the registered model-judged search, with uncertainty about actual prior art.

| Method | Earlier match | Neither early nor later match found | Registered hit |
|---|---:|---:|---:|
| Graph paths | 339 | 46 | 15 |
| Retrieval and brainstorming | 360 | 29 | 11 |
| Pairwise graph without paths | 200 | 158 | 42 |
| Retrieval with a novelty filter | 242 | 113 | 45 |

Graph paths vs retrieval was +1.0 percentage point, paired 95% interval −2.0 to +3.75, p=.433. Under the stricter same-paper verified-quote rule, graph paths went from 15 to 81 hits and ordinary retrieval from 11 to 82. Graph paths and pairwise graph also reversed, from 15 vs 42 to 81 vs 52. Favoring paths could concentrate familiar relationships. The label sensitivity prevents a definitive conclusion. The corpus enforced zero co-occurrence for the graph arms. The later judging search used wider literature and found many earlier relationships outside that filter. The registered target was a later paper studying a pair, and human adjudication of these labels remains pending. [Registered results](https://github.com/rishab2114/cross-engine/blob/1fe694fdcd72a4a924125bfa19959328336e77ae/results/MAIN_RESULTS.md)

## What ran

All four arms used the same 100 archived abstracts in 20 packets. Donor candidates came from the other field. Each arm returned 60 pairs and carried character offsets for each piece of evidence. The shared question scaffold asks for a transfer, comparator, measurement and assumptions. The final arm returned two ranked pairs and one random exploration pair per packet. We preserved weak pairs. Counts below measure visible cues in passages, separate from whether they support a novel or even useful question.

| Representation or ranking | Donor method and target outcome cues | Evaluation cue | Pairs with extraction qualifier offsets | Distinct source papers | Mean evidence characters |
|---|---:|---:|---:|---:|---:|
| Plain sentence | 14/60 | 4 | 34 | 57 | 348 |
| Existing quote | 10/60 | 1 | 27 | 51 | 275 |
| Contextualized quote | 6/60 | 5 | 32 | 55 | 334 |
| Context with role ranking and exploration | 21/60 | 8 | 34 | 63 | 348 |

Forty ranked pairs yielded 19 method/outcome cue matches. Twenty exploration pairs yielded two. The ranker rewards these cues, so the increase confirms that the rule changes exposure. It does not measure independent quality. Contextualizing the quote changed the chosen pairs and lowered the method/outcome count under the same lexical ranking. It increased the exposed evaluation and qualifier cues. Both arms shared 42 of 60 ordered pairs. The first three arms isolated a representation change under a common lexical score. The last arm also changed selection and reserved one slot, so the reported total is not a pure role-ranking ablation. All records stayed below the same character cap, though actual lengths vary.

## What was used from each research line

| Research | Used here | Gap |
|---|---|---|
| Alien | Source-aligned contextual units and reconstruction from an ordered pair into a question. | Full-method distillation, learned coherence on our corpus and independent reconstruction scoring. |
| SOLVENT / analogical search | Purpose and method cues are represented separately. A donor method can be sought for a target with a different field. | Validated purpose/mechanism labels and role mapping without broad lexical shortcuts. |
| ASPIRE | Multi-aspect comparison inspired the separate facets. This implementation uses lexical similarity plus simple role preferences. | Actual pretrained ASPIRE inference and transport-style matching in the matched comparison. |
| Scideator | Explicit evaluation cue, comparator and measurement slots in the question scaffold. | Full paper selection and purpose/mechanism/evaluation generation pipeline. |
| SciMON | Retrieve a nearby historical hypothesis for inspection and perform a wider exploratory search for a worked example. | Iterative novelty comparison on external literature for every output and validated labels. |
| SciClaim, SciREX and extraction experiments | Use existing source-offset qualifier and argument candidates to preserve nearby evidence. | Validate complete roles and scope independently before treating the fields as premises. |

HACO, ResearchAgent, SciAgents, ResearchBench, and Lacuna remain separate comparators or sources of design ideas. This run does not fill the full implementation inventory. The [prior implementation audit](../composition_recheck/atom_audit/PAPERS.md) distinguishes what was studied, ported and left open.

## Replay and what remains

Use Node.js 20 or newer from the repository root. Obtain the registered labels from `1fe694f` in a separate checkout or file and supply its path as `ARCHIVE`. No model or external service is required for the deterministic diagnostic.

```sh
node experiments/phase2/question_composition/diagnose.mjs \
  experiments/phase2/composition_2b/design.json \
  experiments/phase2/composition_2b/atoms_2b.json \
  experiments/phase2/composition_recheck/atom_audit/assembly/binding/scope/final/records.jsonl \
  "$ARCHIVE" /tmp/question-compose.json
```

The JavaScript function ran twice with identical serialized outputs. It checks selected spans against the source and enforces the per-span limit. The cloud execution environment was unavailable. The diagnostic ran using the available JavaScript tool. It emits review records and requests. The worked questions are assistant-written examples after inspection. They are neither blinded nor scores for a matched model. Before judging question quality, run the four arms in isolated contexts with the same strong model and matched input budgets on fresh full methods sections. Freeze independent reviewers and a prior-art search protocol. Compare actual questions and preserve unconventional proposals regardless of a plausibility score.
