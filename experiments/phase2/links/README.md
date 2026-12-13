# Can Cross Engine identify a working connection between papers?

[Plan](PLAN.md) · [Initial pass](initial.json) · [Revised run](results.json) · [Every 0.80 proposal with sources and review](reviewed.json)

On the two previously explored development problems, **no proposed three-source workflow survived inspection**. The best use of the next development cycle is to extract concrete inputs, outputs and evaluation protocols from methods sections and check whether one implementation can actually consume another's output. Increasing search depth would multiply unverified links.

## What ran

We reused the earlier [self-development](../idea_lab/self_sources.json) and [urban heat](../idea_lab/heat_sources.json) SciSpace snapshots and questions. No curated relations or equations in the input. Deduplication by URL, normalized title or first 250 cleaned characters removed five records. It can merge distinct versions or miss paraphrases. No registered results, holdouts or Claude jobs were modified.

|Problem|Documents|Proposed relations|Available for joins|Exact paths|Pairs at 0.80|Three-source paths at 0.80|Pairs at 0.85|
|---|---:|---:|---:|---:|---:|---:|---:|
|Cross Engine|57|56|39|0|5|2|0|
|Heat|38|46|37|0|2|0|1|

At 0.90 no paths remained. Neither setting yielded a four-source path. Retention excludes uncertainty, conditional, negation and truncation flags for these searches only. Raw local outputs retain the flagged relations. The question sorts paths by average sentence relevance. It does not enforce topical eligibility. No claim of discovery or improvement over the older sentence rankings.

### The self-run

The leading pair maps a task definition from SciRIGOR onto a process for acquiring multi-source evidence. The two are different kinds of things despite cosine 0.836. Both three-source proposals route a hypothesis to “scientific progress” and an unspecified benchmark. Progress is an abstraction, and describing a benchmark limitation supplies no executable evaluation.

A separate post hoc operator found a three-source comparison between “scientific AI system” and “autonomous research agent” over hypothesis generation. These are overlapping categories. There is no basis here to treat them as distinct implementations. A useful follow-up is to demand two named implementations, an input schema and an executable, independently scored task before scheduling a comparison. Retain weaker ideas for exploration.

### The heat run

One pair links arranging trees to reducing an urban heat island and links urban overheating to higher building energy consumption. The first paper describes a possible effect. The second attributes overheating to both local and global drivers. Cosine 0.851 cannot identify the contribution of trees. The model's implied direction is conditional on both effects, comparable scales and consistent definitions. A possible test is to compare matched blocks with equal canopy area and different arrangements, measure air temperature and building cooling electricity separately, and control for weather, occupancy and direct shade. The second pair predicts increased “need” without an operational endpoint. Neither proposal establishes new science.

## Engineering and failure analysis

- [Extraction](extract.py) combines a pretrained dependency parser with a small explicit verb vocabulary. It resolves some active/passive forms, coordinated objects and prepositional modifiers. It retains URLs, raw input hashes, context and offsets into cleaned text. A title replacing a pronoun is marked. Ambiguous phrases, missed actors, causal overstatement and poor scope remain likely. “Improve” is assigned a positive direction, which can be wrong for a lower-is-better measure. This is a development heuristic.
- The initial [16 authored cases](before.json) produced 10 exact matches. Gerund preservation, passive handling, uncertainty scope and conjunction fixes gave [16/16](after.json) on the same cases. This is regression coverage after tuning. A unit test also originally penalized a different reverse edge in the deliberately identical-vector fixture. It now tests the intended direction. No independent scientific annotations or hidden benchmark.
- [Search](link.py) distinguishes signed effect chains from a producer connected to several users or checks. An adjustable maximum depth (four here) and 10,000-result budget bound enumeration. At five sources only a constructed test demonstrates traversal. Numeric and unit token mismatches block some mappings. No full unit analysis, mathematical proof, or causal validation. Direct counterexamples require an identical normalized pair with opposite direction. Absent conflicts give no reassurance. BGE-small uses the [existing encoder](../facets/dense.py) on standalone endpoint phrases, so context is available for review but absent from the endpoint cosine.
- [Advisory memory](ledger.json) contains seven pair reviews by the coding assistant after inspection. [Replay](link_review.py) checks relation IDs and both input hashes. The same notices follow both larger workflows without suppressing them. All nine proposals received notices by construction. These are in-sample reviews, not independently predicted failures. Changed sources need fresh review. Hashes bind raw abstracts, not model revisions.
- The study uses truncated abstracts, a reused development set and heuristic directionality. Independent blind evaluation, matched LLM/RAG arms and field experiments remain open.

## Reproduction

Use Python 3.12 with spaCy 3.8.21 and en_core_web_sm 3.8.0 plus the [existing BGE environment](../pilot/README.md). From this directory use a fresh local output directory containing authorized self.json and heat.json arrays in the preceding idea_lab format. Input hashes and provider URLs allow inspection of specific paths. Raw provider snippets and model files are excluded. Search results may change. The study and review scripts write intermediate JSON in the input directory.

```bash
python challenge.py
python study.py /path/to/snapshot /path/to/bge.onnx /path/to/bge.json
python link_review.py /path/to/snapshot
python -m pytest -q test_links.py
```

Initial receipts predate the parser fixes and use shorter IDs. Current IDs encode provider row, sentence, verb token and object token, zero-based. reviewed.json omits raw quotes and neighboring sentences from the local output.
