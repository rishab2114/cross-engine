# Does composition help? • 21 December 2026

**Decision: retain simple controls.** No evidence of a consistent discovery advantage in this pilot. Keep the current systems isolated. The [protocol](PLAN.md) was committed at 520bf88 before computing scores. [Historical results](OPEN.md) · [Replay](RUN.md) · [Cache losses](cache.json) · [Packing losses](pack.json) · [Model outputs](decisions.json) · [Checks](checks.json).

## Unprompted recovery

Of 1,411 later triplets absent even as subsets in 2017–2024, the filtered top 1,000 recovered 59 for Alien coherence, 45 for combined graph and SVD, 42 for SVD, 33 for graph, 24 for frequency and one for a random draw. At 100, Alien and the combination tied at ten. Of 45 combined hits, 42 had all three pairs already recorded. This measures recombination. It gives no credit for, or evidence of, a new mechanism. See [definition and score checks](OPEN.md) for the unfiltered results and the unverified availability arm.

## Held-out execution

Lower totals are better. NASA scores count misses over 61,440 requests. Packing scores count bins over 15 OR-Library instances. Each column is a separate task. Each selector got three choices and used the first five cases to pick one. No further optimization. The fixed controls do not consume that budget.

|Selector|NASA misses|Bins|
|---|---:|---:|
|Pairwise composition|23,740|789|
|Primitives only|21,008|791|
|Random three-option portfolio, exact expectation|22,776.1|788.26|
|Qwen2.5 0.5B standalone|23,963|789|
|Same model with retrieval|23,963|791|
|CAR / best fit|22,612|784|
|ARC / first fit|22,910|791|
|LRU / offline first fit decreasing|27,075|750|

Offline first fit decreasing sees the entire input. The OR-Library reference totals 741. The cache programs retain per-object history and do not have equal metadata budgets. ARC and CAR are the prior project's local implementations. NASA windows come from one log. Do not infer performance on all traffic.

**Cache.** Frequency alone beat frequency plus decayed frequency on all 15 windows. The latter added 182.13 misses per window, paired 95% bootstrap interval +167.0 to +195.13. It had already lost to frequency in every practice window. A portfolio restricted to combinations cannot select a winning primitive. Both local model arms selected recency plus frequency.

**Packing.** Least residual space combined with earliest bin saved one bin on each of two cases versus first fit, tying the rest. Mean difference −0.133, interval −0.333 to 0. Best fit alone beat the combination by five bins overall. Thirteen of 35 equally sized random portfolios beat composition on packing, 15 on cache. The expected random totals are averages over all portfolios, never a tuned best draw.

## What the experiment actually tests

The graph and SVD arms are adaptations of earlier components. The executable comparison tests the previous additive composition rule with a new packing adapter. All seven programs, choice grammar, benchmarks and scoring were human specified. Three singles, three pairs and one triple span the search space. The composition arm gets the three pairs. The model arms use raw next-token logits averaged across seven label rotations to nominate three programs. Retrieval uses three TF-IDF passages from the prior mixed knowledge index, clipped to 310 characters each. The model receives names, not held-out inputs. This small-model selection test does not compare open-ended code generation or strong general LLMs. No experiments here establish independent originality, expert value, autonomous problem identification or superiority of the full engines.

**Audit trail.** The first scorer ran before choices were written and stopped. The first two model readers then returned constant zeros from an unused logits buffer. Those nominations are invalid and excluded. The corrected reader uses the active llama.cpp logits pointer, reuses the unchanged prompt prefix and rejects flat or nonfinite scores. It reran all four arms using the unchanged prompts after other arm outcomes had been seen. Corrected choices were applied to the original program loss matrices. The audit recomputed the selected IDs and losses and checked random expectations. The final scripts replay in order. Three tests passed. All comparisons remain development evidence.

**Next decision.** Test whether adding composition to a portfolio that can retain strong primitives improves on an equally sized simple portfolio. Freeze new independent cases, stronger matched model access and blinded human review before making a discovery claim. These exposed cases now belong to development.
