# Reverse evidence tracing with a mismatched control: is the graph-path signal more than semantic similarity?

2 December 2026. This is a development diagnostic, not a benchmark outcome: CPU only, $0, and no LLM. It was suggested by the Biomed handoff (`docs/BIOMED_METHODOLOGY_HANDOFF.md`). Script: `trace.py`. Raw rows: `results.json` (seed 20261202).

## Setup
- **Pairs:** the 77 adjudicated positive-control pairs of the Amendment 5 **selection** set (`data/units_v2_selection.json`): 42 pre-2020 and 35 post-2019. The spent holdout v2 was not read. All 77 pairs are nodes in the frozen pre-2020 graph.
- **Pair types.**
  - **Post-2019 positives** have no co-mention in the corpus by construction. A later (2020–24) paper explicitly studies the link, and two model adjudicators agreed on it.
  - **Pre-2020 positives** have a corpus source paper (the landmark).
- **Control:** a seeded derangement of the b concepts within each window, giving mismatched pairs. Post-2019 controls are restricted to novel pairs, so they are comparable.
- **Signals compared, all computed from the pre-2020 corpus only:**

  | Signal | What it is | Method it represents |
  |---|---|---|
  | Path score | G's 2/3-hop path score (`graph.path_score`) | G |
  | Cosine | Cosine similarity of the two concepts' LSA centroids | none: G and P both multiply by **dis**similarity (1 − cosine), so they favour the opposite |
  | Popularity | Product of document frequencies | B |

  For post-2019 pairs, each signal's percentile is taken among 200 seeded novel partners of the same concept a. This asks how highly the signal would have ranked the pair that was later studied.
- **Bridges:** strict 2-hop bridges. A bridge concept m counts only if one paper links a–m without b and a *different* paper links m–b without a.

## Results

| | Pre-2020 (n = 42 vs 42) | Post-2019 (n = 35 vs 30) |
|---|---|---|
| Share with ≥ 1 bridge: positives / mismatched | 100% / 83% | 97% / 73% |
| Median strict bridges: positives / mismatched | 20.5 / 10 | 14 / 6 |
| AUC, bridge count | 0.66 | 0.67 |
| **AUC, path score (G)** | **0.90** | **0.77** |
| **AUC, cosine similarity** | **0.89** | **0.84** |
| AUC, popularity (B) | 0.51 | 0.55 |
| AUC(path) − AUC(cosine), bootstrap 95% CI | −0.07 to +0.07 | −0.17 to +0.03 |
| Median percentile among 200 novel partners: path / cosine / popularity | n/a | 0.97 / 0.97 / 0.88 |
| Pairs where path beats cosine / cosine beats path (partner percentile) | n/a | 13 / 18 of 35 |

**Landmark removal (pre-2020, 24 pairs with the source paper in the corpus).** Half still have a direct co-mention without the landmark, and all still have at least one strict bridge.

## Reading
1. **Later-studied pairs are traceable in the earlier graph.** 97% of post-2019 positives had at least one strict 2-hop bridge before 2020, and G's path score ranks the realised partner at the 97th percentile.
2. **The path signal does not beat plain semantic similarity.** Concept-centroid cosine separates positives from mismatched pairs at least as well:
   - Post-2019: AUC 0.84 vs 0.77, with a CI on the difference that includes zero and leans towards cosine.
   - Partner percentiles: identical medians, and cosine wins more pairs (18 vs 13).

   So, on this evidence, the path score mostly recovers topical relatedness and adds no measurable predictive information. This matches Biomed's finding that larger graph reach gave no gain over simpler rankers.
3. **Popularity is uninformative here (AUC ≈ 0.5).** This differs from Biomed, where popularity was strong. Our controls were not selected by frequency.
4. **Caveats.**
   - These are small samples: 35 post-2019 pairs.
   - Positives were constructed from OpenAlex keyword co-tagging, which may itself favour topically close pairs, so cosine is partly advantaged by construction.
   - The labels are model-referenced (two same-family adjudicators), not human.
   - This measures traceability **with the endpoints supplied**. It is not hidden-endpoint discovery.

## Implications
- **G and P reward the opposite of what predicts a later study.** Both multiply their score by concept *dissimilarity* (`candidates.direct_score`), by design, to favour non-obvious pairs. Here, later-studied pairs are the *more* similar ones.
  - Under a retrospective match outcome, that design choice works against G and P relative to R/RN, which brainstorm freely.
  - So a low G or P match rate in the main run may reflect the novelty preference rather than poor discovery. The two are confounded in this outcome.
  - This is a known tension: a match outcome rewards predictable ideas. It should be stated as an interpretation caveat, not acted on mid-run.
- **The path component adds no measurable signal beyond relatedness** in this diagnostic. A G-vs-P difference in the main run should therefore not be read as evidence about paths specifically.
- **Phase 2 / Alien-lite:** any new selector (coherence, availability) must be compared against **cosine similarity as well as rarity and popularity**. "Beats random or mismatched" is not enough.
- **This changes no preregistered outcome or protocol.**
