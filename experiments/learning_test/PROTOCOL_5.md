# Learning test 5: can the engine rebuild real 2020 papers from papers up to 2008?
Owner's request, 1 January 2027: take real 2020 papers, work back to their idea, and see whether the engine, limited to papers up to 2008, finds it. **First check the current engine. Change it only if it fails.**

## Step 1: check the current engine (fixed before any result)
- **Cases:** real 2020 English papers whose own **title** names two topics, A from the paper's field and B from a different field, where no work in any field carried both tags up to 2019. One pair per paper, at most two papers per topic.
- **Engine:** the unchanged Study 1 code (`Engine`, methods G and P), filled with 600 random English articles per field per year, 1995–2008, all 26 fields. It sees original titles and tags. **Abstracts are missing** (the free copy would need about 250 GB for them), so this is a weaker diet than the engine was designed for.
- **Question given:** the engine's own standard question about topic A. The engine never sees the 2020 paper, B, or anything after 2008.
- **Check set:** up to 200 cases from topic group 7. Groups 8 and 9 are kept aside, unscored, for testing any changed engine.

**What is measured**
1. Does the engine's top 10 contain the paper's exact link?
2. Does G's score prefer the real partner B over a random partner of about the same popularity? Chance is 50%.
3. Of the pairs G suggests, how many were new in 2008 and combined by at least 2 works in 2009–2020?

**Verdict rule.** The current engine "gets it right" only if, on measure 2, G's interval is above 50% **and** G is not below the simple shared-neighbours rule. Otherwise step 2 begins: modify it.

One exact partner among thousands is a very hard target, so a low count on measure 1 alone is not a failure.

## Running log
- **1 Jan, step 1 result: the current engine does NOT get it right.** 200 check cases (group 7), unchanged code.

| | G (main method) | Shared-neighbours rule | Popularity |
|---|---:|---:|---:|
| Real partner beats a random one (chance 50%) | 51.0% (50.0 to 52.3) | 60.8% (54.8 to 66.5) | 49.8% |

  - Exact link in the top 10: 0 of 200 (G and P).
  - **Cause 1:** the engine considers only the 1,000 concepts most similar to the question. The real partner was among them in 2.5% of cases. With that limit removed, G's own score reaches 64.0% (57.5 to 70.5), and its path part alone 66.0%.
  - **Cause 2:** it checks newness only in its own collection. 70.8% of G's 2,000 suggestions were already linked somewhere by 2008. 15.8% were new and combined by 2020.
  - Method P: 3.1% already linked, but only 0.3% new and combined by 2020.
  - One pair per paper here can rest on a single 2020 paper, so this is a harder target than test 4's.

## Step 2: modification
Development uses only papers and cases up to 2008 (stand in 2003, papers of 2008). Groups 8 and 9 of the 2020 cases stay unscored until the new method is fixed and committed.

### The new method, "L" (fixed before the reserved cases are scored)
- **No similarity limit:** every concept from another field is considered.
- **Newness** is checked in the whole OpenAlex copy up to the cut-off, not only the engine's own collection.
- **Ranking** is learned from which links formed later, using two views of the literature: all tags on 780,000 sampled papers, and, for every English article since 1989, only the tags **named in the paper's own title**.
- Model: logistic regression on the test 2 features from both views (`both_logistic`).

### Development (papers to 2003, 109 real papers of 2008; `test5/dev.json`)
| Method | Real partner beats similar random ones | Top 10 combined in 2004–2008 | Partner in top 1,000 of about 30,000 |
|---|---:|---:|---:|
| shared | 82.1% | 17.9% | 30.3% |
| spread | 81.2% | 16.5% | 27.5% |
| title_shared | 82.0% | 13.9% | 36.7% |
| tags_logistic | 86.5% | 20.6% | 36.7% |
| titles_logistic | 85.1% | 19.9% | 36.7% |
| both_logistic | 88.4% | 26.0% | 41.3% |
| both_trees | 89.0% | 24.0% | 41.3% |

Four model versions were tried. `both_logistic` was chosen: simpler than the trees and best on the top 10. The title-only model does nearly as well as the tag model, which suggests the signal is not only hindsight in today's tags.

### Final test (405 reserved 2020 cases, groups 8 and 9; scored once)
Passes only if all three hold, with 95% intervals above zero, resampling topics:
1. **Beats the current engine** (unchanged G) at preferring the real partner over random ones of similar popularity.
2. **Beats all 12 simple rules** (six rules, each on both views) on the same measure.
3. **Beats all 12 simple rules** on the share of its top 10 combined in 2009–2020.

Also reported: the title-only version on its own, and G without its similarity limit. A partner the method cannot reach counts as a coin flip (0.5) in the first two marks, for every method.
