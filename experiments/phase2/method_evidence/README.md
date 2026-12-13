# Can one paper's output actually be used by another method?

[Prior Cross Engine lead S1](../atom_trials/RESOURCE_TRANSFER.md) · [Plan](plan.md) · [PDF sources and section boundaries](sources.json) · [Extracted evidence](evidence.json) · [Executable check](probe.json)

**Recommendation.** Test the text-only variant of the proposed word vectors first. Keep dictionary-assisted training in a separate arm. Record what each system is allowed to know before comparing scores. Different vector widths alone do not invalidate the transfer.

## Research translated into code

Three SciSpace searches returned 60 records including duplicates. [Search receipt](search.json). I inspected the relevant methods passages of six public PDFs including the four test papers. No paper text or pretrained weights are bundled.

- [SciREX](https://aclanthology.org/2020.acl-main.670/), Fig. 2 and relation extraction section, links dataset, metric, task and method across a document using mention clusters. We retain section-level evidence for multiple fields per paper. No SciREX model or coreference reproduction.
- [AxCell](https://aclanthology.org/2020.emnlp-main.692/) separates table classification, cell roles and result linking. This motivates keeping local scope. Nearby names are review prompts only. This prototype does not parse tables or assign a result to a model.
- [APE](https://scispace.com/papers/workflow-discovery-with-semantic-constraints-the-sat-based-3vz8g0jt0z), abstract-level lead on constraint-based workflow synthesis. We separate the artifact type from experimental constraints. No SAT solver or APE reproduction.

## Full-method audit

The earlier matcher saw “word embeddings” on both sides. [Kenter and de Rijke](https://staff.fnwi.uva.nl/m.derijke/wp-content/papercite-data/pdf/kenter-short-2015.pdf) §3 explicitly allow multiple spaces with different dimensions. Each space generates its own features. Do not take a dot product between spaces. §3 and §4 require labeled pairs for learning, mean-vector and other features, and an SVC in the reported setup. §4.2 maps unseen words consistently to random vectors. §4.5 describes matched baselines without external structured semantic knowledge. The 300-dimensional auxiliary setting in §4.2.3 is an experiment setting, not a universal input requirement.

|Candidate source|Interface decision|Evidence and qualification|
|---|---|---|
|[GloVe](https://aclanthology.org/D14-1162/), §§3, 4.2|Documented positive control|Co-occurrence statistics produce word vectors. Kenter §4.2 explicitly uses GloVe. The detected window of 10 in GloVe's comparison paragraph belongs to the word2vec comparison. Ignore that hit as a GloVe specification.|
|[Chen and de Melo](https://aclanthology.org/W15-1523/), §§3–5.2|Candidate requiring an experiment|Joint CBOW plus extracted word pairs. Window 8 and three Wikipedia passes. Their assumption about finding definitions in broad Web corpora is distinct from their actual dictionary use. The GCIDE definition/synonym variant brings additional resources. Review list provenance separately. No released compatible artifact or gain verified.|
|[SBERT](https://aclanthology.org/D19-1410/), §§3–3.1|Different interface|The pooled sentence output does not directly supply the original per-word lookup. A sentence similarity baseline is feasible. MEAN pooling, batch size 16 and SNLI are method details, not transfer requirements.|

[methods.py](methods.py) uses rules specific to vector research and manually selected section ranges. The same rules recovered 4 of 20 checklist entries from abstracts and 20 of 20 from the longer sections. The checklist and patterns were written after reading these papers. This measures in-sample evidence coverage only. It gives no estimate of precision, generalization or discovery. Other hits outside the checklist include comparator settings, and “nearby” can include the next paragraph. No automatic variant resolution. Missing evidence remains unknown. Evidence spans are zero-based, end-exclusive in the whitespace-normalized section. Text hashes guard against shifted PDF line numbers.

## Executable interface trial

[probe.py](probe.py) implements the mean-vector cosine and Euclidean features from §3.2.1. Used [Gensim's 76-key GloVe-format test fixture](https://github.com/piskvorky/gensim/blob/4.3.3/gensim/test/test_data/test_glove.txt), Git blob 6f6477fbc9d2fe6780f47dab914c784ec3e3ae10, width 50. These are not the authors' benchmark vectors. Reordering “one year after” preserved cosine 1 up to rounding. “two people said” scored 0.845 against that phrase. This tiny vocabulary cannot estimate accuracy. Missing words deliberately raise an error, unlike the paper's random-vector policy. No classifier, original training or paraphrase evaluation was run.

## Decisive follow-up

Compare matched CBOW, CBOW plus text-derived pairs, shuffled pairs, and a separately disclosed dictionary-assisted arm. Match training tokens, updates, vocabulary, dimension, split and missing-word policy. Freeze the similarity features and classifier tuning budget. Record coverage, accuracy and F1 for binary paraphrase labels, plus paired differences on independently annotated ambiguous versus unambiguous pairs. Cluster resampling by ambiguous word. Withhold a gain claim if shuffled pairs perform as well. Verify rights to the corpora and labels first. This test remains unexecuted.

## Replay

Use Python 3.12, NumPy and Poppler pdftotext 25.03.0. Place the four PDFs at the paths named by the keys of sources.json, e.g. chen.pdf, and the linked test_glove.txt in a local folder. No paid services required. Use fresh outputs.

```sh
python methods.py /tmp/cemethod | cmp - evidence.json
python probe.py /tmp/cemethod/test_glove.txt | cmp - probe.json
python -m pytest -q test_methods.py
```

111 tests passed across the project, Phase 2 and audit suites with GRAPH integration and one dependency deprecation warning.
