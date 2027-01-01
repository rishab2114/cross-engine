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
