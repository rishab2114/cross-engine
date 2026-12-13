# Can semantic matching recover usable three-paper transfers?

**Keep semantic similarity for suggesting candidates. Require separate evidence for compatibility.** The earlier [exact scan](DIRECTION.md) produced no complete chains. Allowing a semantic first link produced many candidates, but none of the reviewed passages established a working transfer. This internal review is a development diagnosis. It cannot rule out valid proposals elsewhere in the corpus.

[Plan](RESOURCE_PLAN.md) · [Full rankings and hashes](resource_results.json) · [Ten stress cases](resource_pairs.json) · [Prior-art search](resource_prior.json)

## What changed

Keep the 27 historical resource keys with an exact producer–consumer match between distinct works. For each explicit need from a third work, compare it with the producer using either phrase TF-IDF, phrase BGE-small or BGE-small over the original sentences. Context here is one sentence per endpoint. Keep the best positive cosine per need and break ties by sentence IDs. The consumer cannot affect similarity and is selected by ID on ties. This is a limitation for downstream feasibility. All 12,131 candidate triples use pre-2017 source metadata. No later paper, label or previous reviewer decision participates. No valid producer–consumer key existed in the separate 177-sentence self corpus, so relaxing only the first edge could not help there.

|Ranker|Needs with a suggestion out of 102|Top five with enough evidence to implement unchanged|
|---|---:|---:|
|Lexical phrase|30|0|
|BGE phrase|102|0|
|BGE sentence|102|0|

The 15 slots represent 13 distinct triples. Similarity above zero is a ranking convenience. It carries no scientific threshold. All 15 had unmatched words in the requirement. A synonym can explain such a difference. The new [private review export](resource_review.py) highlights missing terms, possible attribution to another provider and hypothesis language without rejecting any proposal.

## Review of each selected chain

L, P and S denote lexical, phrase embedding and sentence embedding ranks. Numbers in parentheses are zero-based atom IDs in history.bound. I inspected the selected sentences and neighboring context where useful. My criterion was whether the original passages demonstrate a producer supplying the required resource in a form usable by the third work. No original implementations were run.

|Rank|Need → producer → consumer|Unresolved issue|
|---|---|---|
|L1 P2|11860 → 17169 → 6201|Writing errors by genre, convolution over sentence trees and bilingual alignment all invoke structure. No common feature definition.|
|L2|1423 → 2838 → 20075|Associated text supplies image semantics. The image model is not shown to supply the word representations used for topic modeling.|
|L3 P3|11409 → 1813 → 3771|Cell imaging, dialogue acts and entity rules need different labels and observation units.|
|L4|14161 → 1813 → 3771|Dialogue labels do not establish sentiment supervision for a target domain.|
|L5|11933 → 18798 → 17308|Graph community quality, entity similarity and painting similarity use different targets.|
|P1|1423 → 11305 → 1899|Single-word lexical features do not establish parser dependency probabilities or lexicalized grammar rules.|
|P4|13049 → 2838 → 20075|Data integration is underspecified. The image collection model uses text as input.|
|P5|5177 → 1813 → 3771|NER supervision requires entity annotations. Dialogue acts alone cannot supply them.|
|S1|10647 → 17102 → 17187|A useful lead below. Resolving ambiguity is a task, not an embedding format.|
|S2|18785 → 19477 → 17187|A hypothesis about embeddings does not demonstrate deep semantic understanding.|
|S3|16286 → 18160 → 12196|Low annotation effort is a cost constraint. A benchmark attributed to an external provider does not establish that cost.|
|S4|1423 → 19477 → 17187|Local language-model vectors are discussed as a comparator. Supplying a compatible lexical resource remains unverified.|
|S5|16908 → 17169 → 6201|Stronger supervision and extracted tree features are different requirements.|

## One testable lead, reconstructed by the reviewer

S1 suggests asking whether joint relation-and-context embeddings improve short-text similarity most when a shared word has different senses. [Chen and de Melo](https://doi.org/10.3115/v1/W15-1523) already describe joint training. [The consumer](https://doi.org/10.1145/2806416.2806475) uses embeddings for short-text similarity. The need came from CSFCube work 1796933. A separate SciSpace query returned 20 leads including duplicates, the producer itself, work on knowledge augmentation and Abdalgader's 2016 work on sense identification for short texts. The broad idea has precedents. No claim of novelty.

Proposed follow-up only. Hold vocabulary, dimension, training corpus, token budget and scorer fixed. Compare context alone, context plus extracted relations and context plus shuffled relations. Prelabel same-sense and different-sense pairs independently. Test the difference in correlation gains across strata, with paired resampling by ambiguous word. An upper confidence bound at or below zero contradicts the predicted interaction. Check coverage and parser error rates. This experiment has not run.

## Stress test and reproduction

The lexical ranker preferred the intended paraphrase over a misleading near match in 0/10 authored cases. Phrase BGE did so in 3/10. There were no ties. For daily rainfall totals it scored the daily paraphrase 0.875 and monthly totals 0.925. These are intentionally difficult lexical traps. They cannot estimate field accuracy. The sentence arm was not included because these fixtures contain phrases only.

Use the [atom trial inputs and encoder](README.md) and [parser environment](DIRECTION.md). Keep source text and local review exports private. Use a fresh local folder populated with the original history.bound and self.bound files.

```sh
python resource_transfer.py extract /tmp/trial
python resource_transfer.py compare /tmp/trial model.onnx tokenizer.json > /tmp/transfer.json
cmp /tmp/transfer.json resource_results.json
python resource_review.py /tmp/trial > /tmp/private-transfer-review.jsonl
```

The export checks source hashes and sentence IDs against the published results. Local replay reproduced the result and all 234 review rows byte for byte. CPU floating point and model versions may affect reproduction elsewhere. 106 automated tests passed with one dependency deprecation warning. The new tests and replay also passed after formatting.
