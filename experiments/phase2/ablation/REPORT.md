# Depth vs corpus-size ablation of G's shortlists

2 December 2026. This is a development diagnostic: CPU only, $0, no LLM. It was suggested by the Biomed handoff. Script: `ablation.py`. Raw results: `results.json` (seed 20261202, run time 37 min). No frozen main-run artifact was changed.

**Setup.**
- **Questions:** the 40 main-run questions.
- **Baseline:** G (and P) shortlists of 10 pairs each, recomputed in memory. Their pair sets equal the frozen main-run candidates for **40/40 G and 40/40 P**, so the recomputation reproduces what the main run used.
- **Variants:** each variant changes one thing and is compared with the baseline by the Jaccard overlap of the shortlisted pairs.

| Variant | What changes | G pair overlap, mean (min) | P pair overlap |
|---|---|---|---|
| `max_mid` 25 (baseline 50) | 3-hop search width | 0.69 (0.43) | n/a (no paths) |
| `max_mid` 100 | 3-hop search width | 0.67 (0.33) | n/a |
| 2-hop paths only | path depth | 0.56 (0.18) | n/a |
| 50% corpus (30k papers, seeded) | corpus | 0.09 (0.00) | 0.05 |
| 25% corpus (15k papers) | corpus | 0.02 (0.00) | 0.01 |

**Reading.**
1. **Depth matters moderately.** Changing the path search keeps about two-thirds of G's shortlist; dropping 3-hop paths keeps about half. This differs from Biomed, where depth changed nothing, probably because our path score *sums* over all paths, so extra paths shift the ranking.
2. **The corpus matters almost completely.** On half the corpus, G keeps 9% of its shortlist and P keeps 5%. Both methods move together, so the cause is the vocabulary and question-relevance ranking (which concepts exist and which are "relevant"), not paths specifically.
3. **Implication:**
   - G's and P's candidate lists are properties of this particular snapshot (60k papers, OpenAlex keywords as of 19 Nov 2026), not stable features of the method.
   - Main-run results for G and P should be read as "this method on this corpus".
   - Any claim about the method needs a replication on another corpus or snapshot.
   - It is a stated limitation, not a change to the run.
