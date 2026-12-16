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

## Correction, 16 December 2026 (eligibility asymmetry)
Codex's recheck (`experiments/recheck/README.md`, accepted in the ledger on 15 Dec) found that **13 of the 35 post-2019 positives already had co-mention edges in the pre-2020 graph**, while the 500 distractors were filtered to novel partners. Positives and distractors were therefore not drawn from the same population, which favours any rule that uses edges (path and fusion).
- **On the 22 eligible cases** (no prior edge), the recheck reports fusion − cosine = **+0.051 MRR, CI including zero**. I have not re-derived this number here; it is Codex's.
- **Effect on the readings above:** reading 2 (paths add nothing measurable beyond cosine on novel pairs) stands and is, if anything, less favourable to paths once the 13 cases are removed. The headline table (n=35) should be read as inflated for path-using rules. The dissimilarity result (reading 1) does not depend on edges and is unaffected in direction.
- **Open:** rerun `factorial.py` on the 22 eligible cases only and replace the table. Not done yet.
