# Methods and reuse review · 12 December 2026

[arXiv inventory](literature.json) contains 11 HTML snapshots including 2504.18765v3 and 2605.27905v2. Resolve each key at https://arxiv.org/html/ followed by the key. The script counts 521 bibliography entries before deduplication and lists one-based positions of selected literal strings. It is a screen, not a systematic review. Initial markup matching missed classes with additional attributes and was corrected. HTML for 2111.08366 and 2405.08742 returned 404 and is excluded. No citation counts inferred from missing strings. Public implementation HEADs and README and LICENSE hashes are in [upstream.json](upstream.json). Null means unverified, including the unresolved eaglew/clbd lookup. No external pipeline was copied or trained. Treat unavailable model, resource and licence terms as unresolved.

### Backward and forward checks

Auto Research references 2–4 and 8 inform review typology and systematic mapping. References 5–7 motivate survey retrieval controls. Reference 9 studies user trust on everyday tasks. References 10–12 and 16 are orchestration background. References 13–15 and 17 motivate deliberation, role assignment and automated heuristic proposals. References 1 and 18–21 are peripheral examples or venue context. The method planner should record its rejected alternatives and test its selected heuristic on unseen tasks before any adaptive strategy is trusted. The public paper does not establish how NTU AIR operates.

Within this bounded corpus, Scideator cites SOLVENT, SciMON and ResearchAgent. Graph2Idea mentions ResearchAgent. The Alien bibliography mentions Scideator, SciMON and ResearchAgent. ResearchBench mentions SciMON. This seed-limited forward check leaves external citing works open. The zero literal hits for selected discovery terms in Auto Research are not evidence of independent invention.

### Reuse decisions

|Component|Current evidence and constraints|Next discriminating test|
|---|---|---|
|Alien idea sets and separate availability estimates|MIT repository, CPU or CUDA inference. Research-specific learned scores have no calibration here.|Compare cognitive availability and topical rarity separately under blinded review.|
|ASPIRE sentence alignment|README located. Model and licence need verification. Extra span comparisons cost more than one vector.|Compare aligned sentences against max pooling on equivalent evidence.|
|ResearchBench inspiration decomposition|MIT repo with optional OpenAI integration. Dataset rights separate.|Hide one inspiration and compare BM25 and BGE at fixed candidate count.|
|Methodology Inspiration Retrieval|Original dataset contributions CC BY 4.0 with separate source rights.|Check overlap, domain shift and transferable-method recall before using splits.|
|AutoSurvey, SurveyForge, SurveyX|Retrieval, outline and survey coverage controls. AutoSurvey documents GPU and model calls. SurveyX requires Python 3.10+. No deployment rights inferred.|Measure missed citations per fixed read budget rather than prose fluency.|
|Tree of Thoughts and Agent-Oriented Planning|MIT verified for the former. Branching increases model calls. Role planner costs unmeasured.|Compare equal-token search versus fixed single pass on held-out scheduling problems.|
|AutoHD|Propose and evolve heuristics with search feedback. No imported code.|Use independent solver checks and family splits to control selection bias.|
|Scideator, ResearchAgent, Graph2Idea and GoAI|Facet recombination, iterative feedback, graph contexts and education-oriented paths address different tasks.|Keep inputs identical across graph-free, typed and shuffled-edge arms. No inference about experts from student engagement.|
|Idea-Catalyst and exploration narrowing study|Abstract reformulation and exploration breadth motivate a separate diversity endpoint.|Audit field coverage, semantic concentration and lost low-ranked proposals at fixed generation budget.|

### Independent search channel

[SciSpace search](search.json) records first eight hits for each of three queries. Twenty-four records before deduplication, including likely duplicate scheduling titles. Abstract-level follow-up on the first, third and fourth analogy results, sixth novelty result and first scheduling result. Same Problem, Different Field proposes computational fingerprints. TCA-SIR proposes target-conditioned abstraction. Compare these against BM25 on masked terminology with matched negatives, after checking implementation and data rights. SOLVENT uses human facet annotations, unlike the weak cue proxy here. On the Limits of LLM-as-Judge raises a specific overestimation concern for novelty. Keep the ranker advisory. Project scheduling with calendars is background and does not establish the Kreter assumptions.

Remaining gaps include exhaustive citation traversal, SciMuse and SciMON framework execution, full source and dependency checks, expert judgments, direct A–I proposal comparisons and independent confirmation. No whole-system discovery claim follows.
