# Hidden-endpoint factorial: which part of G and P's scoring finds later-studied partners?

10 December 2026. This is a development diagnostic: CPU only, $0, no LLM. Script: `factorial.py`. Raw ranks: `results.json` (seed 20261210). Units: the 77 adjudicated positives of the Amendment 5 **selection** set; holdout v2 was never read. All 77 pairs are graph nodes.

**Task.** For each later-studied pair (a, b), hide b and rank it among 500 seeded alternative partners of a, using only the pre-2020 corpus.
- **Post-2019 pairs** (no co-mention before 2020) use a pool of *novel* partners of a, which is what G sees. This is the main test.
- **Pre-2020 pairs** use any partner.

The scoring rules are G and P's components, separated.

| Rule | Post-2019 MRR (n=35) | Post recall@10 | Pre-2020 MRR (n=42) | Pre recall@10 |
|---|---|---|---|---|
| Positive cosine (relatedness) | 0.186 | 0.34 | 0.312 | 0.50 |
| **Dissimilarity (1 − cosine; what G and P reward)** | **0.003** | **0.00** | **0.002** | **0.00** |
| Path score (G) | 0.137 | 0.34 | 0.371 | 0.64 |
| Path × dissimilarity (G's ranking without question relevance) | 0.100 | 0.29 | 0.261 | 0.52 |
| Fusion (cosine and path midranks) | 0.194 | 0.46 | 0.385 | 0.64 |
| Popularity (B-like) | 0.127 | 0.31 | 0.127 | 0.31 |
| Random | 0.022 | 0.03 | 0.006 | 0.00 |

**Paired bootstrap 95% CIs for (rule MRR − cosine MRR):**

| Rule | Post-2019 | Pre-2020 |
|---|---|---|
| Dissimilarity | [−0.29, −0.09] | [−0.43, −0.20] |
| Path | [−0.15, +0.05] | [−0.04, +0.15] |
| Path × dissimilarity | [−0.20, +0.02] | — |
| Fusion | [−0.07, +0.08] | **[+0.03, +0.12]** |

## Reading
1. **Rewarding dissimilarity is actively harmful for finding pairs that get studied later.** It ranks the true partner near the bottom: MRR 0.003, worse than random (0.022), with the CI clearly below cosine.
   - G and P both multiply by this term. In G it is partly rescued by the path score: path × dissimilarity reaches 0.10, versus 0.14 for path alone.
   - This matches the trace diagnostic. The pairs later studied are the *related* ones.
2. **On novel pairs (post-2019), paths add nothing measurable beyond cosine:** 0.14 vs 0.19, CI including zero. Fusion ≈ cosine.
3. **On pairs that already co-occur (pre-2020), path and fusion help:** fusion beats cosine with a CI above zero. That is expected, since co-occurrence is already in the graph. It is not evidence of discovery value.
4. **Popularity is weaker than cosine,** but far above random.

## Implications (development evidence, not a change to the registered study)
- For Phase 2, the strongest simple baseline to freeze is **positive cosine, or cosine–path fusion**. Relevance × dissimilarity should not be carried forward as a candidate-ranking rule.
- Retrospective "later studied" is the wrong target for novelty. A dissimilarity term may still serve *portfolio diversity*, but as a separate, reported dimension, never multiplied into the ranking.
- **Caveats:**
  - These are small, keyword-derived positives with same-family model labels.
  - The 500-partner pools are random rather than topic-matched, so cosine is partly advantaged by topical selection.
  - The next version should use topic- and frequency-matched hard-negative pools, as roadmap E4 proposes.
  - Evidence-selection variants (lowest-id support paper vs query-relevant passage) are **not yet tested**.

## Correction, 16 December 2026 (eligibility asymmetry), now re-derived
Codex's recheck (`experiments/recheck/README.md`) found that **13 of the 35 post-2019 positives already had co-mention edges** in the pre-2020 graph, while the 500 distractors were filtered to novel partners. Positives and distractors were not drawn from the same population, which favours edge-using rules. `eligible.py` keeps the saved ranks (same pools and seed) and drops those 13; output in `results_eligible.json`.

| Rule (22 eligible post-2019 pairs) | MRR [95% CI] | recall@10 | MRR − cosine [95% CI] |
|---|---|---|---|
| cosine | 0.073 [0.034, 0.123] | 0.32 | |
| dissimilarity | 0.003 [0.002, 0.004] | 0.00 | −0.124 to −0.032 |
| path | 0.069 [0.039, 0.106] | 0.27 | −0.060 to +0.045 |
| path × dissimilarity | 0.049 [0.028, 0.074] | 0.18 | −0.080 to +0.022 |
| fusion | 0.124 [0.051, 0.225] | 0.32 | −0.009 to +0.139 |
| popularity | 0.119 [0.042, 0.227] | 0.32 | −0.049 to +0.165 |
| random | 0.032 [0.006, 0.080] | 0.05 | −0.108 to +0.028 |

- **Matches Codex's number:** fusion − cosine = +0.051 with a CI that includes zero.
- **What changes in the readings above:** the dissimilarity result (reading 1) holds, with a CI clearly below cosine. Path adds nothing over cosine (reading 2 holds). On these 22 pairs **popularity is as good as fusion**, so a popularity baseline, not just cosine, has to be beaten before any path or fusion claim. The earlier n=35 table overstated path-using rules.
- **Limits:** n=22, wide intervals, one seed, development units only, and the pair set is the same adjudicated sample used for judge selection.
