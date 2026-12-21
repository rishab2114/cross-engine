# Can the system find later combinations without a prompt?

[Protocol](PLAN.md) · [All cutoffs](temporal_results.json) · [Alien](alien_results.json) · [Pair audit](matched.json)

We enumerated 1,143,135 possible triples among 191 Alien clusters. We treated each of 7,637 papers once despite repeated coherence permutations. Metadata spans 2017–2024. No paper IDs overlap with later targets. The default Cross Engine path scoring routine ran over the entire cluster vocabulary with frequency pruning disabled. This is an adapted graph component. The hybrid comparator is the low-rank operation from the temporal benchmark applied to the same pair counts. Neither is a full generative engine.

|Ranking|All hits @1,000|Strict hits @1,000 before filtering|Strict hits @100 after filtering|Strict hits @1,000 after filtering|Clusters covered after filtering @1,000|
|---|---:|---:|---:|---:|---:|
|Random, one seed|4|1|0|1|191|
|Frequency|69|15|5|24|76|
|Original graph paths|111|19|8|33|89|
|Rank-8 SVD|141|29|7|42|190|
|Graph + SVD reciprocal ranks|129|26|10|45|191|
|Alien coherence|160|0|10|59|160|
|Alien beta .7, provisional|1|0|0|0|188|

**Definition matters.** The [taxonomy audit](taxonomy.json) reconciles all 2,424 later target labels. 299 appeared before as exact three-cluster papers. Another 714 occurred within larger papers. The remaining 1,411 were absent even as subsets. The historical_disagreements field counts the 714 differences between these definitions. For the filtered runs we exclude all 22,793 known three-cluster subsets before taking the top K. Unmatched proposals are unobserved, not necessarily invalid.

**What was recovered?** In 42 of 45 filtered fusion hits all constituent pairs were already present. Only three contained a new pair. None had two new pairs. For example, rank 299 was [81,187,189], projected onto paper BdO4R6XxUH. The supplied later atom summaries describe visual concept bottlenecks, user pruning and naming concepts with CLIP. The ranker emitted only IDs. It did not predict those operations, how to combine them or the resulting performance. This illustrates the gap between combinatorial and hypothesis-level recovery.

**Verification.** [Checkpoint audit](alignment.json) recomputed 21 evenly spaced lexicographic triplets before scoring. Coherence matched in ordering and correlation (.99999996). Unavailability differed (correlation .999747, maximum absolute error .00747) and missed the .9999 diagnostic cutoff. The original scoring script therefore skipped both Alien outputs. We separated verified coherence from the provisional combination in alien_audit.py without changing weights. The latter uses the published arrays but is excluded from comparative claims. A [follow-up check](cleanmedian.json) with boundary tokens removed found neither middle order statistic explained the discrepancy. An initial ancillary check mistakenly included boundary tokens and was discarded.

This compares recovery on a public dataset tied to Alien's own training procedure. It provides no independent human assessment of originality, scientific validity or utility. The coherence result is a reason to retain this comparator. The three-hit advantage of fusion over SVD does not establish superiority.
