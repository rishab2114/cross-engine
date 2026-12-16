# Atom pilot (Phase 2A): report, 16 Dec 2026

All labels here are model-referenced (one model family extracted the atoms and judged the pairs). No independent reviewer has seen any of it.

## 1. Extraction (120 frozen papers, 60 economics + 60 transport, pre-2020)
- 12 jobs, all written. 241 atoms proposed for 114 of 120 papers (6 papers got none, because the abstract states no goal, method or mechanism).
- **Provenance check (mechanical):** 240 of 241 spans are verbatim in the abstract (99.6%). The one failure is a method span that ends in a trailing space (`W3116948978`).
- 46 papers carry a mechanism atom; 28 carry all three types. So a mechanism facet exists for about 38% of abstracts, and the rest have none to index.
- Verbatim is a faithfulness check only. It does not show that a label is the right facet.

## 2. Retrieval comparison (exploratory)
- Queries: 30 seeded papers with a mechanism atom. Retrievers: BM25 on title+abstract, BM25 on atom text (labels + spans), and reciprocal-rank fusion of the two.
- Pool: top 3 of each retriever, 169 pairs, judged blind to retriever from abstracts only ("same underlying mechanism, not just topic").

| Retriever | same-mechanism in top 3 (of 90 slots) | queries with at least one hit (of 30) |
|---|---|---|
| abstract BM25 | 4 (0.044) | 4 |
| facet BM25 | 7 (0.078) | 5 |
| union (RRF) | 6 (0.067) | 6 |

Judge labels over all 169 pairs: 8 same_mechanism, 79 same_topic_only, 82 unrelated.

## 3. What this does and does not show
- **Inconclusive.** There are only 8 positive pairs in the whole pool. A difference of 3 hits (4 vs 7) is well inside noise; no interval was computed because the count is too small to support one.
- Mechanism overlap between random abstracts in two small fields is rare, so 30 queries cannot test the facet idea. The direction (facet at least as good as abstract) is compatible with the hypothesis but is not evidence for it.
- Pooling uses these three retrievers only, so recall is not measured, only precision within the pool.
- The judge saw abstracts, not facets, and is the same model family as the extractor.
- Cross-field hits: 2 of 10 for abstract BM25, 2 of 26 for facet BM25. The facet retriever fills more cross-field slots but converts them no better.

## 4. Decision implied
A meaningful test needs a pool with many more true mechanism pairs (planted or independently curated cross-topic pairs) and independent reviewers. Scaling to 500-1,000 papers by the same route would mostly add more same-topic pairs. I would not scale extraction before the test case set exists.

Files: `papers.json`, `atoms.json`, `verify_report.json`, `retrieval_pool.py`, `retrieval_results.json`.
