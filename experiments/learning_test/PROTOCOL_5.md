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
