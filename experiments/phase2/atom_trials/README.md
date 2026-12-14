# From a question and abstracts to proposed experiments

## Default discovery, 14 December 2026

[Current comparison](../../audit_dec14/REPAIRS.md) uses paired seeds. Inspect scoring, sampling_seed and query_overlap on each proposal. The typed arm name is retained for compatibility and uses adjacent cosine on guided triples. Transfer and serendipity draw the same paths across arms. Change the seed to explore another portfolio.

Run `python cli.py papers.json "your research question"` with authorized records. No limitation, compatibility check, topic overlap or prior evidence of interaction is required. [Generation](explore.py) uses a bounded search. Eight role-guided strategies can use matching terms to rank triples. Independent query-anchored and random strategies can use any atom, including negative findings and passages with no role cues. These create speculative questions and can suggest indirect paths. Missing links remain unresolved. Several atoms can come from one work. Source count tracks that distinction.

- Use `--size 2` for pairs or `--size 4` and above for longer paths. Size is bounded by the number of distinct atoms. Only the open strategies operate outside triples. Default size is three or two if only two atoms exist.
- Use `--seed 17` to explore another sample and `--width 8` to raise the per-strategy budget. This is not exhaustive enumeration. Order is by strategy and rank within that strategy. Each output carries an ID based on the question, arm, operator and ordered source versions and positions.
- Use `--direction` for optional annotations on complementary paths. Missing dependencies leave the proposal available with a diagnostic. The preflight cost tool remains separate. `--chains` is a standalone exact-match search, never required for discovery.
- Use `--replay-dec13` to reproduce the restricted historical CLI. The study scripts deliberately retain the earlier strategy. No historical results were overwritten.

[Earlier offset-seed replay](open_run.json). On the 59-work self corpus both default and direction-annotated runs returned 80 IDs in identical order across 71 distinct ordered atom paths. All eight unresolved complementary proposals remained visible. Seventeen records had no lexical bridge on either edge. Body fields matched except direction and evidence annotations. This verifies retention only. No evidence of improved scientific quality. The 61 historical proposals reproduced byte-for-byte using the original environment. The parser environment with a different NumPy version changed some legacy ordering.

## Historical benchmark

Development run, 13 December 2026. [Plan](PLAN.md) · [Run record](receipt.json) · [Masked review forms](review.json) · [Self-improvement experiment](SELF.md) · [Diagnostics](metrics.json)

## What worked and what failed

A question and a collection of papers are the only required inputs. No case-specific equations, expected answers or hand-selected bridges. The program builds a portfolio, including weak and contradictory paths. **No demonstrated discovery advantage.** A repeated title phrase, a citation or a new combination of IDs does not constitute a recovered relationship.

- On machine translation the graph connected resource scarcity to a translation generator and pre-translation. Generating a translation does not supply a missing bilingual training resource. The decoder shifted objectives to information retrieval. The simpler RAG suggestion of neural language models plus supervised attention was more concrete in my reading.
- On sentiment classification both composition arms proposed combining lexicons with machine learning for tweets. The middle excerpt already describes that approach. This is a failure of novelty at the relationship level.
- For relation extraction, a shared “model” connected an out-of-domain performance problem, argument evaluation and Java completion. Inspecting a post-hoc restriction to less frequent non-query words on both edges replaced it with minimum spanning tree algorithms, which lost the objective. [All paths and decisions](specificity.json). This diagnostic uses a 5% sentence-frequency threshold and the three highest-weight shared features per edge. It is not a selection rule.
- On [Cross Engine itself](SELF.md) the top output restated the question. A lower-ranked path motivated a small conflict-checking prototype. This required human interpretation.

### A candidate worth examining

Sentiment path 8 was the first survivor in the specificity diagnostic. Its [first source](https://doi.org/10.1145/2487788.2487993) describes a scarcity of non-English lexicons, the [second](https://doi.org/10.1109/ICDM.2015.68) uses lexicon knowledge to train a classifier, and the [third](https://arxiv.org/abs/1612.00584) discusses overfitting on words with multiple meanings. The third has a 2016 preprint and a 2017 publication DOI. This path is a useful failure. The second source **consumes** a lexicon even though the extractor read “extracted from” as producing one. Reject that direction. The first paper's neighboring sentence suggests a way to collect the lexicon.

**Human reconstruction after reviewing the path** — test whether discounting transferred labels when word senses disagree improves macro-F1 for ambiguous words in a low-resource language. Compare with no lexicon, unweighted transfer and randomly removing the same number of entries. Use the same training data, classifier, language split and tuning budget. Predefine the ambiguity test independently of sentiment labels. Report full-set F1 and coverage too. Reject a benefit if the upper paired confidence bound is nonpositive. Loss of coverage or poor sense inventories could explain failure. [Prior-art leads](sentiment_prior.json) include Uçan et al. (2016) on ambiguity in transferred sentiment lexicons and Su and Markert (2010) on sense subjectivity for cross-lingual substitution. This is neither a novel claim nor an executed classifier experiment.

## Implementation boundaries

1. The existing [facet extractor](../facets/index.py) plus lexical cues yields sentence-sized candidate atoms. Preserve immediate neighbors, year, source, content hash, raw variable and relation mentions, uncertainty, input/output and requirement phrases. No canonical entity resolution, formal equation equivalence, unit conversion or reliable causal parser. An atom may contain multiple claims. Exact normalized ID, title, abstract and DOI checks suppress duplicates without resolving publication families.
2. Separate exact TF-IDF searches for concept (title), context (neighbors), problem, method, mechanism, finding, theory, assumption, constraint, structure, equation, design, limitation, gap, complement, contradiction and applicability. Last three are cues for investigation. Cross-disciplinary applicability is unverified. No topic gate. A single encoder serves the BGE title baseline.
3. Eight role triples cover analogy, complement, substitution, constraint, mathematical structure, contradiction, multi-atom composition and gap targeting. A beam of four paths per operator uses three distinct works, one atom each. Graph-free uses query cosine, graph adds adjacent cosine and requires overlap. For complement the graph instead matches requirement to output and output to input. Same work excluded. Author independence not guaranteed. Edge weights reward lexical overlap by construction. The graph score has more terms than graph-free, so absolute scores cannot be compared. Mathematical and contradiction paths are search suggestions, not proofs.
4. Local portfolio export preserves all retained paths, assumptions, experiment templates, possible counterevidence and prior-art queries. Counterevidence is a preliminary cue match, not an adjudication. No exhaustive search outside the beam. One highest-scoring packet per arm goes to a small greedy decoder, with no rejection gate. It sees the selected spans and strategy, not all context. Review the local portfolio before using any draft.
5. First self run misread inability to generate as capability. Added barrier checks and directional slot overlap, reran both composition arms using the original retrieval results via revise.py. All code in run.py now uses these checks directly. Original selection timings in receipt include the initial cues. Revised composition times are attached per arm. This development correction saw the self corpus. No frozen protocol changed.

## Evaluation and rerun

Use a JSON array of authorized records with string id, title, abstract (string or array of sentences), optional year, doi and url. Keep original text and local exports private. Run from this directory with the project dependencies installed.

```sh
python cli.py papers.json "How can scientific proposals be tested?" --facet method
python cli.py papers.json "How can scientific proposals be tested?" > local.jsonl
```

Full benchmark dependencies follow [the BGE pilot](../pilot/README.md) with the existing local ONNX encoder. Decoder [Qwen2.5 0.5B Instruct GGUF](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF), q4_k_m via llama-cpp-python 0.3.38 CPU. Model hashes in receipt. Two threads, 1536 context, temperature zero, seed 13, up to 128 generated tokens. Input cap per source is 95 title and 215 sentence characters. Actual token counts vary. Standalone sees only the question and instructions. Keyword counts title unigram/bigram overlap, RAG uses title plus abstract TF-IDF, BGE ranks titles by exact cosine. All three and the random arm select the most query-similar sentence per chosen paper. [Alien code](https://github.com/alejandrohdez00/alien-space-of-science/blob/a55d660de75c99afe9e0948781cdb828fe3798eb/generation/baselines/selection.py) random_subset_selection reused verbatim with license and seed 13 on work indices instead of clusters. This is a random control only. The trained Alien coherence and author models use a different atom vocabulary. No claim of reproducing that system.

[CSFCube](https://github.com/iesl/CSFCube/tree/7ffe012c1d92c470f185fc086086caf5b8e05ef3), CC BY-NC 4.0, noncommercial research. 4,207 records to 3,019 earlier and 1,167 later, 21 excluded. No relevance judgments or predicted roles used for selection. [Verification](verification.json) shows all 20,858 early sentences matched. Only 4,157/9,252 method, 1,880/3,333 finding and 451/1,840 problem cues matched external method, result and objective labels. Classifier disagreement is not human validation. Twenty DOI strings contain a year-like number after cutoff, sometimes a serial number. None selected at rank one. Version dates remain unverified. No independent evaluation of discovery recovery. All 54 title phrase pairs failed to produce later-only on-topic matches. These rarest IDF bigrams are overly specific, and co-occurrence would not establish recovery anyway.

[Self search](search.json) used three SciSpace queries on Dec 13, 60 records, 59 retained, 177 sentences. Use provider IDs as id, reported years, title, URL without tracking and the first Abstract line, dropping text after the last punctuation mark when the snippet ends in an ellipsis. Results can change. Check input hashes. No TLDR as source, no full abstracts redistributed. Self and sentiment prior-art searches covered 20 results each and were reviewed selectively. Other candidates have no external novelty check.

```sh
python run.py abstracts-csfcube-preds.jsonl self.json model.onnx tokenizer.json /tmp/trial
python decode.py model.gguf /tmp/trial self history
python portfolio.py /tmp/trial > local-portfolio.jsonl
python report.py /tmp/trial
python metrics.py /tmp/trial
python verify.py abstracts-csfcube-preds.jsonl /tmp/trial
python specificity.py /tmp/trial
python adjudicate.py
```

Use fresh output folders. report.py overwrites receipt.json and review.json in the working directory. The review form omits arm names, but prompts can leak strategy. Give reviewers original passages, ask them to identify unsupported bridges, missing controls and exact prior work, and resolve disagreement before revealing arms. All reviewer fields intentionally blank. No experts contacted or paid.

## Decoder audit

28 local completions, 8,639 total input plus output tokens. 17 reached the common 128-token limit and may be incomplete. Do not score these as finished experiments. Latency includes contention on the shared CPU. No paid API charges. A six-word match to an input excerpt measures wording reuse only, without judging accuracy.

|Arm|Drafts|Reached limit|Any six-word reuse|Total decode seconds|
|---|---:|---:|---:|---:|
|Standalone|4|4|0|25.6|
|Keyword|4|3|3|50.2|
|TF-IDF RAG|4|2|1|41.3|
|BGE titles|4|2|2|33.3|
|Alien random|4|3|1|36.3|
|Graph-free|4|1|2|28.9|
|Typed|4|2|1|49.1|

253 retained three-source templates across the two composition arms. Replaying the ad hoc CLI for the self question reproduced all 61 self templates byte for byte. 98 automated tests passed with one pytest dependency warning across tests, Phase 2 and audit suites with GRAPH/src available. No model-based significance test on four prompts. The next comparison should hold out full paper families, validate output versus input roles, and budget enough tokens for complete proposals.
