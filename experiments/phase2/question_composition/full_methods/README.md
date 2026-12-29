# Question generation from four published methods

[Pre-generation protocol](PLAN.md) · [All nine prompts and outputs](full/results.json) · [Reviewer packet](full/review-packet.json)

This pilot uses the same model, source pairs, common output schema and input caps across three representations. We selected excerpts from four public PDF methods sections and manually checked the standalone fields against those excerpts. The MSDNet excerpt comes from the problem setup in section 3. Publication familiarity, selected excerpts and author-written atom fields limit inference. The quote arm uses exact excerpts and role labels, approximating the project's earlier format.

| Representation | Valid structured responses | Specific, grounded two-source transfers in initial author inspection |
|---|---:|---:|
| Raw methods excerpts | 2/3 | 0/3 |
| Exact quote units | 2/3 | 0/3 |
| Standalone atoms with role and evaluation fields | 1/3 | 0/3 |

The matched model was Qwen2.5 0.5B. Four outputs could not be parsed. Two reached the 160-token cap, and two ended with invalid JSON. The PDF-derived BOHB excerpt includes a control character. At least one stopped output copied it into a JSON string. The frozen outputs preserve these failures. Before the next freeze, clean PDF control characters with explicit offset mapping and verify that generation constraints enforce JSON escaping. Do not recount the old failures using a corrected validator.

The five parsed responses also show content failures. Given Adam and DMD, the raw response asked how gradient-moment initialization affects DMD without defining how gradients enter its least-squares estimator. The quoted and atom responses stayed within Adam. Given DMD and BOHB, the raw response repeated the same BOHB question in every field. Given BOHB and budgeted prediction, the quoted response mixed the anytime objective with batch classification and supplied no BOHB intervention. This is an unblinded author reading. Independent reviewers have yet to return ratings. Table counts describe this small set of outputs and cannot rank the representations.

## Research methods actually used

| Method | Implementation and result |
|---|---|
| Alien | Manually distilled complete, source-checked units from methods excerpts and asked the same decoder to reconstruct a joint experiment. Alien's published two-stage atomizer and learned sampler are separate work. |
| SOLVENT | Separated purpose, operation, output and conditions, with distinct source anchors. This is a manual role-labeled pilot. |
| ASPIRE | Ran released tsASPIRE computer-science weights on the four excerpts and standalone views. Contextual means over tokens represent each sentence. Scored all 12 ordered pairs using minimum sentence Euclidean distance and an additional role-constrained assignment over atom embeddings. |
| Scideator | Used a common output schema with explicit comparator, metric and assumption. |
| SciMON | Performed exploratory external near-neighbor searches for two attempted transfers. Keep near-neighbor findings advisory and retain every generated question. |

[ASPIRE scores](aspire.checked.json) · [Lexical and role-assignment control](alignment.results.json) · [Worked comparison and prior-art leads](PRIOR_ART.md)

The raw ASPIRE distance placed Adam–MSDNet and BOHB–MSDNet close at 10.65 and 10.74 respectively. The role-aware assignment put BOHB → MSDNet ahead of Adam → MSDNet (.717 vs .667). This shows that typed facets change the scoring on these examples. The assignment uses a local cosine measure with unmatched roles and is not ASPIRE's original transport implementation. These arms use different similarity scales, and the probe supplies neither independent pair labels nor a measured gain in downstream quality. The question comparison holds the pairs fixed.

## Running and reviewing

Use Python 3.12, pdftotext, llama-cpp-python 0.3.38 and pytest. Download the pinned arXiv PDFs named in source_specs.json. The prepare script checks every PDF digest. Supply a compatible ChatML model. The encoder requires torch 2.8, transformers 4.57, tokenizers and the released local [ASPIRE weights](https://huggingface.co/allenai/aspire-contextualsentence-singlem-compsci), SHA-256 `1b1698557ff51f257412cc664b90dd43d8c32595653cb5b0ec8ff98815575be0`.

```sh
python prepare.py /path/to/pdfs sources.replay.json
python run.py /path/to/qwen.gguf sources.replay.json fresh-run
python alignment.py sources.v1.json
python aspire_probe.py sources.v1.json /path/to/aspire
python -m pytest -q test_pilot.py
```

When the workspace became read-only, we resumed the unfinished trials in cloud memory. The merger verified the same model hash, exact expected prompt, parsed responses and one trial for each pair and arm. Four tests passed. The 1.5B download timed out and failed its checksum. A stronger-model evaluation remains open. Actual evidence lengths range from 58 to 213 tokens per source under the common 240-token cap.

Share only the reviewer packet with reviewers. Give each the criteria below and keep the matching key private until ratings are returned. The packet shows word-for-word methods excerpts for both sources. It omits the assigned representation, though an output can still reveal clues about its input or formatting. The older 100-item retrospective packet is a separate study. [Retrospective review protocol](https://github.com/rishab2114/cross-engine/blob/461ee05c3f3c6ebd958b325241cd7118b09c93f3/experiments/human_check/README.md)

- **Donor grounded:** The proposed reusable operation is represented correctly in Source A.
- **Target grounded:** The question addresses the stated target outcome or task in Source B.
- **Coherent transfer:** Both source ideas have roles in the proposed new experiment.
- **Measurable comparison:** The proposed comparator and metric permit a clear head-to-head test.

Use yes, no or unsure and record evidence notes. Do not penalize an unconventional proposal solely because its mechanism is unexplained. Send completed files to the study organizer. Run `python score_reviews.py full/review-key.json reviewer1.json reviewer2.json` to count ratings and agreement. Keep adjudicated notes separate.
