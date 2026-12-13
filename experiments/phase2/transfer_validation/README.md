# Does the word-vector transfer help paraphrase detection?

[Design fixed before scoring](PLAN.md) · [Transfer code](transfer.py) · [First run](transfer_results.json) · [PDF audit](audit.json) · [Preceding interface study](../method_evidence/README.md)

**Decision. Keep the word-overlap baseline.** In this small implementation, joint training on list-derived pairs did not demonstrate an improvement over ordinary CBOW or the same updates with shuffled pairings. This result applies to this corpus, objective and two-feature classifier. It does not settle the value of joint embeddings in general.

## What ran

The transfer takes [Chen and de Melo](https://aclanthology.org/W15-1523/) §§3–5 into [Kenter and de Rijke](https://staff.fnwi.uva.nl/m.derijke/wp-content/papercite-data/pdf/kenter-short-2015.pdf) §3.2.1 and their supervised evaluation. No manual vectors, test-label tuning or paid inference. This is a reduced implementation. It is not a reproduction of either full paper.

* Training text came from 3,019 deduplicated [CSFCube](https://github.com/iesl/CSFCube/tree/7ffe012c1d92c470f185fc086086caf5b8e05ef3) abstracts dated through 2016 in the earlier development snapshot. 486,527 tokens, 10,823 words with count at least two. No normalized sentence duplicated a benchmark sentence. The dates are source metadata, not a historical prediction design.
* Train Gensim CBOW for three passes, window 8, 50 dimensions, 10 negatives and one worker. Same seeded initialization and training sentences per arm. After each pass, apply the paper-inspired pair objective to the shared input matrix using sigmoid dot products, uniform negatives, simultaneous endpoint gradients, mini-batches of 32 and rate 0.025. The authors used asynchronous threads, much larger corpora and different resources. The auxiliary controls share update counts, negative samples and permutations. Plain CBOW gets no additional updates.
* Collect simple English comma enumerations ending with “and” or “or” using single-word items, excluding stop words. This omits POS filtering and multiword groups. Pair pools have 2,159 list pairs, 254,456 adjacent content-word pairs and 5,677 in-vocabulary WordNet synonym pairs. Use 2,159 auxiliary pairs per pass in each augmented arm. Shuffle the second list endpoints for the primary control. The dictionary arm uses an external lexical resource in place of GCIDE. It is a separate resource condition.
* Lowercase alphanumeric tokens. CBOW covers 78.31% of test token occurrences. Assign each missing word a consistent seeded Gaussian vector shared across arms. Compute cosine and Euclidean distance between sentence means, then standardize on train and fit the same radial-basis SVC, C=1, gamma=scale. No weighting, bins or other features from the full system. Jaccard uses the same classifier with a single token-set overlap feature. The majority label is positive.
* Public [MSR Paraphrase Corpus](https://www.microsoft.com/en-us/download/details.aspx?id=52398), 4,076 training and 1,725 test pairs, 1,147 positives in test. Evaluate the five embedding arms for seeds 13–17, averaging metrics. The training task is binary paraphrase detection. No independently labeled ambiguity strata were available, so a stronger claim about word senses remains untested.

|Arm|Accuracy %|Positive F1 %|
|---|---:|---:|
|Training majority|66.49|79.87|
|Jaccard + SVC|73.16|81.58|
|Plain CBOW|67.37|80.12|
|CBOW + list pairs|67.27|80.01|
|CBOW + shuffled pairs|67.23|79.98|
|CBOW + local pairs|67.37|80.04|
|CBOW + dictionary synonyms|67.26|80.01|

List minus shuffled accuracy was +0.035 percentage points (paired 95% interval −0.023 to +0.093). List minus plain was −0.104 points (−0.313 to +0.104). Percentile intervals use 2,000 bootstrap draws of paired test rows shared across seeds. They condition on fitted models and ignore dependencies among repeated test sentences. There are 11 shared normalized unordered pairs and 279 distinct shared normalized sentences across the standard splits. These are normalized-text matches, not necessarily original duplicate IDs. See the sensitivity analysis below. The high positive F1 of the majority baseline makes accuracy especially informative.

## PDF extraction without hand-selected sections

Run [inspect_methods.py](inspect_methods.py) on text-bearing PDFs. It uses headings, page boundaries, sentence cues, units, inference conditions, model names and counts. It outputs private JSONL records with text, PDF hash, page, evidence hash, context cues, uncertainty, ranges and a provisional owner or unresolved status. It also [applies the existing vector rules](bridge.py) without the previous per-paper line ranges. On the four development papers the [automatic replay](bridge_results.json) finds all 20 previously authored checklist fields. Earlier rules are reused and abstract matches are allowed. This is regression coverage only. No OCR, table reconstruction or general coreference resolution. A heading label can still be a running header or a fragment of body text.

### Fresh papers and failures

Frozen [first pass](automatic.py) before opening the new paper texts. I chose [ten anchors](anchors.json) from raw text before scoring the extractor. A hit requires the literal target in a candidate with the requested role. Hits count passage retrieval, not correctness of the entire record. All six PDFs were new to this extractor. No assertion of pretraining isolation. Three of the first four are physical sciences, limiting disciplinary breadth.

|Paper|First pass|After examining misses|
|---|---:|---:|
|[Gravitational-wave detection](https://arxiv.org/abs/1602.03837)|1/2|2/2|
|[Transformer](https://arxiv.org/abs/1706.03762v7)|3/3|3/3|
|[Planck cosmology](https://arxiv.org/abs/1807.06209v4)|2/2|2/2|
|[Materials simulation](https://arxiv.org/abs/2004.04759v1)|1/3|3/3|

Of the first two candidates per populated role and paper, I judged 23/35 role assignments supported across 28 passages. Assumptions 6/7, measurements 4/7, parameters 4/7, inputs 5/8, outputs 4/6. This convenience sample is neither random nor independent. A label requires the indicated role, and for measurements a usable value and unit. [Review labels](audit_labels.json) bind to passage hashes. Errors included a table of contents, treating a photodetector name as an output, partial units and stripped superscripts. This is not document-wide recall.

[Second pass](scoped.py) recognizes visualization filters, mesh and cutoff settings and model variants. It distinguishes the Transformer base 100,000 steps from the big model's 300,000. It marks 35–350 Hz as a plotting filter and leaves the Planck 0.06 eV ownership unresolved where the same sentence lacks an identifiable model. Suspicious notation triggers review and suppresses numeric interpretation. This can also suppress valid measurements. Use the original PDF for quantities.

After freezing the second pass, I selected [four more anchors](extra.json). It found 1/2 in [algorithmic fairness](https://arxiv.org/abs/1609.07236v1) and 1/2 in [treatment-effect econometrics](https://arxiv.org/abs/1608.00060v7). A paragraph-wide ellipsis rule hid the bijection assumption. A count of 1,000 trees was missed. The final CLI checks ellipses at sentence scope and adds count candidates with owner cues. It recovers both examples in local replay, a post-hoc fix only. Keep all outputs subject to review.

The NBER link initially sought for economics returned HTTP 403. I did not retry that restricted source. The public econometrics preprint replaced it. The temporary Gensim install needed the existing wrapt dependency. During cleanup an edit to paragraph buffering caused a hash mismatch and a test failure. Passing the current buffer explicitly restored byte-identical audit and bridge outputs.

## Sensitivity analysis after identifying overlap

The [repeat run](sensitivity.json) reproduced every original metric and hash before filtering. Excluding test pairs containing either normalized training sentence left 1,450 pairs, 987 positive. No classifier was refit on the filtered test data. Accuracy was 72.90% for Jaccard, 69.05% for plain CBOW, 68.90% for list, 68.87% for shuffled, 68.99% for local, 68.94% for dictionary and 68.07% for majority. The list-minus-shuffled accuracy interval again spans zero. This is post-hoc sensitivity, not a new holdout. The lexical lead merits a baseline role here, not a universal conclusion about scientific retrieval.

[Replay instructions and inputs](REPLAY.md). 118 tests passed including the existing audit and GRAPH integration, with one dependency warning. Additional qualification should focus on manual independent role labels, publisher-layout variation, calibrated abstention on numerical notation and a separately labeled ambiguity interaction before considering a larger training run.
