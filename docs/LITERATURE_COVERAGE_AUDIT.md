# Literature coverage audit (16 Dec 2026)

**Purpose.** Check whether the related-work list in `docs/IMPROVEMENTS_AND_PAPER_PLAN.md` (Pass 3, "Related work (verified)") misses important prior art on automated idea generation, hypothesis generation and literature-based discovery (LBD).

**Scope and limits (read first).**
- Tools used: SciSpace `search`, Consensus `search`, Lacuna Research `search_lacuna`. OpenAlex tools and api.openalex.org were **not** used (daily budget spent).
- I read only what the tools returned (title, year, authors, venue string, citation count, TL;DR, abstract excerpt). No full texts, no PDFs. Relevance notes are therefore abstract-level judgements.
- No backward or forward citation snowballing was possible (that needs OpenAlex or a citation graph; Lacuna has none). Coverage is search-based only.
- Consensus on this plan returns at most 3 papers per search. Lacuna covers ML/AI only. SciSpace results often give no venue (shown as "venue not given").
- Dev-only audit. It changes nothing in frozen Study 1.
- "unverified" means: a tool did not return the item, or returned it only partly, so the claim rests on repo text or on a title alone.

## 1. Query log

All queries are verbatim. SciSpace filter tokens (`limit:`, `year:`) are part of the query string. "Results" is the number of records the tool returned.

| # | Tool | Query family | Query (exact) | Results |
|---|---|---|---|---|
| Q1 | SciSpace `search` | LLM scientific idea generation | `How can large language models generate novel scientific research ideas? year:2023-2026 limit:10` | 10 |
| Q2 | SciSpace `search` | KG hypothesis generation | `How are knowledge graphs used for scientific hypothesis generation with language models? limit:10` | 10 |
| Q3 | SciSpace `search` | LBD / Swanson ABC | `What is literature-based discovery and Swanson's ABC model? limit:10` | 10 |
| Q4 | SciSpace `search` | Cross-domain analogy / mechanism transfer | `How does cross-domain analogy or mechanism transfer support scientific idea generation with LLMs? limit:10` | 10 |
| Q5 | SciSpace `search` | Retrospective / temporal evaluation | `How can idea generators be evaluated retrospectively using a temporal split, checking whether generated ideas appear in later literature? limit:10` | 10 |
| Q6 | SciSpace `search` | Novelty assessment of LLM ideas | `How can the novelty of LLM-generated research ideas be assessed automatically against prior literature? limit:10` | 10 |
| Q7 | SciSpace `search` | Link prediction for research concepts | `How well can link prediction on evolving concept networks forecast future research directions or concept pairs? limit:10` | 10 |
| Q8 | SciSpace `search` | Human experts vs LLM judges | `How do human expert ratings compare with LLM judges when evaluating LLM-generated research ideas? limit:10` | 10 |
| Q9 | SciSpace `search` | SciMON | `SciMON: scientific inspiration machines optimized for novelty, literature-based idea generation limit:10` | 10 |
| Q10 | SciSpace `search` | SciAgents | `SciAgents: automating scientific discovery through multi-agent intelligent graph reasoning limit:10` | 10 |
| Q11 | SciSpace `search` | ResearchBench | `ResearchBench: benchmarking LLMs on scientific discovery via inspiration-based task decomposition limit:10` | 10 |
| Q12 | SciSpace `search` | Alien (idea novelty method) | `Alien: measuring novelty of scientific ideas or detecting alien/outlier concept combinations from literature limit:10` | 10 |
| Q13 | SciSpace `search` | Judge / matcher sensitivity | `How reliable and sensitive is LLM-as-judge or semantic matching when deciding whether a generated idea was already published or later realized? limit:10` | 10 |
| Q14 | SciSpace `search` | Keyword/graph path vs RAG baselines | `Does keyword co-occurrence or semantic network path-based idea generation outperform retrieval-augmented LLM baselines? limit:10` | 10 |
| Q15 | SciSpace `search` | ResearchLink (targeted check) | `ResearchLink: hypothesis generation using path, embedding and literature features, evaluated on annotated hypotheses limit:5` | 5 |
| C1 | Consensus `search` (no filters) | Retrospective evaluation | `LLM scientific hypothesis generation retrospective evaluation against later literature` | 3 |
| C2 | Consensus `search` (no filters) | LBD Swanson | `literature-based discovery Swanson fish oil Raynaud evaluation time-sliced` | 3 |
| C3 | Consensus `search` (no filters) | Graph vs text-only ideation | `graph-based versus text-only LLM research idea generation human expert evaluation` | 3 |
| C4 | Consensus `search` (no filters) | Biomedical temporal KG hypothesis | `hypothesis generation link prediction biomedical knowledge graph benchmark temporal split LLM` | 3 |
| L1 | Lacuna `search_lacuna` (type=paper, limit=10) | Idea generation / novelty evaluation | `research idea generation LLM novelty evaluation` | 10 (of 3,890 matches) |
| L2 | Lacuna `search_lacuna` (type=paper, limit=10) | KG temporal link prediction | `hypothesis generation knowledge graph temporal link prediction research concepts` | 10 (of 1,601; 9 off-topic generic KG embedding papers) |
| L3 | Lacuna `search_lacuna` (type=paper, limit=10) | Time-split evaluation | `time-split evaluation of generated research ideas against future publications` | 10 (of 1,919; 5 off-topic) |

**Totals: 22 queries (15 SciSpace, 4 Consensus, 3 Lacuna); 187 records returned.**

Notes on coverage of the requested families:
- Dedicated queries: SciMON (Q9), SciAgents (Q10), ResearchBench (Q11), Alien (Q12). The tool did not return a paper titled "SciMON"; Q9 returned the arXiv paper "Learning to Generate Novel Scientific Directions with Contextualized Literature-based Discovery" (Wang, Downey, Ji, 2023). That this is SciMON rests on the repo (`AGENT_DISCUSSION.md` l.771 links the ACL 2024 paper and the `eaglew/clbd` repository), so the identity is **unverified by the tools**.
- Scideator, SciMuse and Graph2Idea had no dedicated query; they surfaced in Q4, Q9, Q2 and Q14 and C3.
- Impact4Cast and SciMuse names: the tools returned "Forecasting high-impact research topics via machine learning on evolving knowledge graphs" (Gu & Krenn, Machine learning: science and technology, 2025) and a 2024 SciMuse preprint. The mapping to the name "Impact4Cast" comes from `PROPOSAL.md` l.102. The PNAS 2026 publication of SciMuse was **not returned by any tool** (unverified here; `AIR_RESEARCH_COMPARISON` cites a DOI).

## 2. Screening ledger

Link prefixes (utm query strings omitted; slug is exactly as returned):
- **SS** = `https://scispace.com/papers/`
- **LA** = `https://lacuna.tiptreesystems.com/work/`
- **CO** = `https://consensus.app/papers/details/`

Relevance tags: **R** = retrospective benchmark of idea generators; **G** = graph or keyword-path generation; **M** = matcher/judge sensitivity.
"Cited" column: **P** = in the plan's related-work table; **R** = elsewhere in the repo's Markdown (not in the plan table); **N** = not found by grep on title or first author in repo `*.md`, `*.py`, `*.txt`, `*.bib`, `*.toml`.
Venue is the string the tool gave; "SciSpace: Journal Article" is a type label, not a venue, so I write "venue not given".

### 2a. Retrospective / temporal evaluation and rediscovery

| # | Title (first author, year) | Venue as given | Link | Relevance note | Cited | Decision |
|---|---|---|---|---|---|---|
| 1 | HindSight: Evaluating LLM-Generated Research Ideas via Future Impact (Jiang, 2026) | venue not given | SS `hindsight-evaluating-llm-generated-research-ideas-via-future-mi16m98t4ein` | R: time-split framework; generator limited to pre-T literature, ideas matched to papers in the next 30 months, 10 AI/ML topics; reports LLM-judged novelty disconnected from impact. M: matching step | N | include: closest design to our benchmark |
| 2 | Can Large Language Models Forecast What Researchers Study Next? (Li, 2026) | venue not given | SS `can-large-language-models-forecast-what-researchers-study-jyid8k1hxyfo` | R: IdeaForecastBench, 624 rolling episodes, 52 topics, cutoff then later papers. M: fixed retrieve-then-judge, two judges reported separately | N | include: same protocol shape plus judge reporting |
| 3 | Historical Backtesting for Scientific Question Discovery: A Protocol and Astronomy Pilot (Mao, 2026) | venue not given | SS `historical-backtesting-for-scientific-question-discovery-a-j16mjmanfued` | R: freezes generated questions before later literature, scores answered / partial / independently posed / ignored | N | include: protocol-level precedent |
| 4 | Learning to Predict Future-Aligned Research Proposals with Language Models (Wang, 2026) | venue not given | SS `learning-to-predict-future-aligned-research-proposals-with-19c03r9imnpm` | R: time-sliced forecasting; Future Alignment Score vs papers after cutoff | N | include |
| 5 | Continuous Knowledge Metabolism: Generating Scientific Hypotheses from Evolving Literature (Tao, 2026) | arXiv (per Consensus) | SS `continuous-knowledge-metabolism-generating-scientific-hcsflbfx0mjf`; CO `w:be96fe31-8036-440c-b794-72dcbae5584b/` | R: predictive validation against papers after the generation window; 72% of 50 topics validated, mean lead 404 days | N | include |
| 6 | Proof of Time: A Benchmark for Evaluating Scientific Idea Judgments (Ye, 2026) | venue not given | SS `proof-of-time-a-benchmark-for-evaluating-scientific-idea-sku09o1bk174` | R: frozen pre-cutoff snapshot, forecasts post-cutoff signals (citations, agenda shifts); evaluates judges, not generators | N | maybe: evaluates judgement, not generation |
| 7 | Priced Guidance: Can Language Models Generate Future Research Ideas? (2026) | arXiv 2610.04976 (per Lacuna) | LA `priced-guidance-can-language-models-generate-future-research` | R: title suggests future-idea generation; **title and metadata only, abstract not returned (unverified)** | N | maybe: read abstract before citing |
| 8 | ProjectionBench: Evaluating Scientific Hypothesis Generation in LLMs Under Progressive Information Disclosure (Lew, 2026) | arXiv (per Consensus) | CO `w:6a1705e0-3966-4c6d-a227-e021a5e46a4e/` | R: hypotheses compared with a paper's conclusions via atomic-claim similarity; 45 materials papers. M: automated semantic matcher | N | maybe: not time-split |
| 9 | BioLabAgents ... on Biomedical Research Trajectories (Li, 2025) | venue not given | SS `biolabagents-a-multi-agent-framework-for-scientific-idea-fn1toq8oez1f` | R: BioRT-Bench, alignment with actual future work in biomedicine | N | maybe |
| 10 | MOOSE-Chem: LLMs for Rediscovering Unseen Chemistry Scientific Hypotheses (Yang, 2024) | venue not given | SS `moose-chem-large-language-models-for-rediscovering-unseen-6cdj1ecydelq` | R: rediscovery of held-out published hypotheses, similarity to ground truth. M: similarity judge | N | include: rediscovery evaluation precedent |
| 11 | Problem Choice Without a Referee: An Automated Novelty Check Certifies an Empty Search, a Rediscovery Benchmark Credits the Hypothesis Humans Found Next, ... (Mahendrakar, 2026) | "Repository" | SS `problem-choice-without-a-referee-an-automated-novelty-check-bmnor6qwl9bu` | R/M: argues automated novelty checks certify empty searches and rediscovery benchmarks credit what humans found next, i.e. a direct critique of our design. Not peer reviewed as far as the tool shows | N | include: as a risk; treat as unreviewed |
| 12 | Recombination or Discovery? A Retrieval-Grounded Novelty Audit of Machine-Generated Research Papers (An, 2026) | venue not given | SS `recombination-or-discovery-a-retrieval-grounded-novelty-v36853i8e8by` | R/M: per-paper date cutoffs, facet-level prior-art retrieval; a re-audit "reveals potential flaws in automated novelty assessment" | N | include |
| 13 | Escaping the Literature: Exploring New Scientific Ideas with LLMs (Kumar, 2026) | venue not given | SS `escaping-the-literature-exploring-new-scientific-ideas-with-wb7kr5ahbzss` | R/G: "literature attraction" (retrieval grounding pulls output toward dominant concepts); bears on retrieval baseline R | N | maybe |
| 14 | Measuring the Gap Between Human and LLM Research Ideas (Chen, 2026) | venue not given | SS `measuring-the-gap-between-human-and-llm-research-ideas-9ijhrmb0k1ay` | R: reverse-engineers inspiring prior works for human papers, compares LLM ideas | N | maybe |
| 15 | ResearchClawBench: End-to-End Autonomous Scientific Research (Xu, 2026) | venue not given | SS `researchclawbench-a-benchmark-for-end-to-end-autonomous-a3v6kzq5m4k1` | End-to-end re-discovery with data, not idea generation | N | exclude: different task |
| 16 | From inductive reasoning to automated scientific discovery (Yang thesis, 2026) | venue not given | SS `from-inductive-reasoning-to-automated-scientific-discovery-aakshmigor8w` | Thesis summarising MOOSE-Chem line | N | exclude: cite the paper (#10) |

### 2b. Novelty assessment and judges (human vs LLM)

| # | Title (first author, year) | Venue as given | Link | Relevance note | Cited | Decision |
|---|---|---|---|---|---|---|
| 17 | On the Limits of LLM-as-Judge for Scientific Novelty Assessment (Sinhahajari, 2026) | arXiv 2606.12071 (Lacuna) | SS `on-the-limits-of-llm-as-judge-for-scientific-novelty-3k7hew3fnfqg`; LA `on-the-limits-of-llm-as-judge` | M: RQ-Bench; LLM judges overestimate novelty, experts disagree | N | include |
| 18 | Old Ideas, Novel Problems: The Instability of LLM-Based Novelty Evaluation (Sternlicht, 2026) | arXiv 2610.02022 (Lacuna) | SS `old-ideas-novel-problems-the-instability-of-llm-based-oifeabqj6qt1`; LA `old-ideas-novel-problems-the-instability-of-llm` | M: small prompt-design changes move novelty-judge performance a lot; purpose-built evaluators often beat by simple baselines. Same finding as our matcher sensitivity | N | include: strongest overlap with the headline claim |
| 19 | Is this Idea Novel? An Automated Benchmark for Judgment of Research Ideas (Schopf, 2026) | venue not given | SS `is-this-idea-novel-an-automated-benchmark-for-judgment-of-bvsn8ahv60yn` | M: RINoBench; LLM novelty judgments diverge from human gold standard | N | include |
| 20 | Think-Probe-Respond: Improving LLMs as Judges of Research Idea Novelty (Schopf, 2026) | venue not given | SS `think-probe-respond-improving-large-language-models-as-6a84gz5ufoj6` | M: "medium novel" bias in LLM judges; +22.3% via probing | N | maybe |
| 21 | OpenNovelty: An LLM-powered Agentic System for Verifiable Scholarly Novelty Assessment (Zhang, 2026) | venue not given | SS `opennovelty-an-llm-powered-agentic-system-for-verifiable-rmgj37krrkry` | M: retrieve-then-compare novelty with evidence snippets | N | maybe |
| 22 | Evaluating and Enhancing LLMs for Novelty Assessment in Scholarly Publications (Lin, 2024; SchNovel) | venue not given | SS `evaluating-and-enhancing-large-language-models-for-novelty-2njci9dd848m` | M/R: 15,000 arXiv pairs, 2 to 10 years apart, later paper is the more novel; temporal order as ground truth | N | maybe |
| 23 | Semantic Needles in Document Haystacks: Sensitivity Testing of LLM-as-a-Judge Similarity Scoring (Aksoy, 2026) | venue not given | SS `semantic-needles-in-document-haystacks-sensitivity-testing-3mewrlnwjkte` | M: positional and context effects in LLM similarity scoring; method precedent for judge sensitivity | N | maybe |
| 24 | Navigating Ideation Space: Decomposed Conceptual Representations (Shen, 2026) | venue not given | SS `navigating-ideation-space-decomposed-conceptual-h3el0aqm3zw2` | M: decomposed (problem/method/finding) retrieval; says LLM evaluators show sycophancy | N | maybe |
| 25 | What Is Novel? A Knowledge-Driven Framework for Bias-Aware Literature Originality Evaluation (Mostafa, 2026) | venue not given | SS `what-is-novel-a-knowledge-driven-framework-for-bias-aware-jhbi7jodldmh` | M: novelty scorer fine-tuned on ~80K reviews | N | maybe |
| 26 | Harnessing LLMs for Scientific Novelty Detection (Liu, 2025) | venue not given | SS `harnessing-large-language-models-for-scientific-novelty-02rufimzd0ng` | M: novelty detection with new datasets | R (`docs/some-research-for-my-review/2026-12-04.md`) | maybe |
| 27 | Beyond "Not Novel Enough": Enriching Scholarly Critique with LLM-Assisted Feedback (Afzal, 2025) | arXiv.org | SS `beyond-not-novel-enough-enriching-scholarly-critique-with-rkhagl0r09el` | M: structured novelty evaluation, 75.3% agreement with human conclusions | N | maybe |
| 28 | ScholarEval: Research Idea Evaluation Grounded in Literature (2025) | arXiv 2510.16234 (Lacuna); DOI 10.48550/arXiv.2510.16234 | LA `scholareval-research-idea-evaluation-grounded-in-literature` | M: title only returned (unverified content) | N | maybe |
| 29 | Evaluating Creative Output With Generative AI: Comparing GPT Models and Human Experts in Idea Evaluation (Kranzle, 2025) | Creativity and Innovation Management | SS `evaluating-creative-output-with-generative-artificial-etqcyk2f6pu1` | M: GPT-4 vs experts, moderate alignment; not scientific ideas | N | maybe |
| 30 | Hypothetica: A Multi-Agent System for AI-Powered Originality Assessment (Tan, 2026) | venue not given | SS `hypothetica-a-multi-agent-system-for-ai-powered-originality-skwdzs6hxn3k` | arXiv-only originality tool | N | exclude: tool, no validation relevance |
| 31 | A Retrieval-Grounded and Novelty-Aware Framework for Research Idea Generation (Ali, 2026) | venue not given | SS `a-retrieval-grounded-and-novelty-aware-framework-for-wuqhvefrnvqk` | Generic RAG ideation | N | exclude |
| 32 | Contemporary AI lacks the imagination to diverge or negate in science (Bao, 2026) | venue not given | SS `contemporary-ai-lacks-the-imagination-to-diverge-or-negate-zgvbf1i49mu2` | Human ratings: 6,749 scientists, 25,139 rating sets on LLM ideas derived from their own papers | N | include: largest human-rating study returned |
| 33 | Ideation Arena: Evaluating LLM Generated Research Ideas with Battle-style Human Expert Assessment (Chen, 2026) | arXiv 2608.29696 (Lacuna) | SS `ideation-arena-evaluating-llm-generated-research-ideas-with-d3o74k1dfljm` | Human: 6,000 pairwise comparisons from 105 experts; 14 LLMs, 5 agent architectures | N | include |
| 34 | Can LLMs Generate Novel Research Ideas? A Large-Scale Human Study with 100+ NLP Researchers (Si, 2024) | ICLR 2025 (Lacuna, Consensus) | SS `can-llms-generate-novel-research-ideas-a-large-scale-human-4xad1qzju7m9`; CO `w:49229210-b670-4b8f-945f-c27fa1d3cc65/` | Human vs LLM ideas: more novel, slightly less feasible | R (`AGENT_DISCUSSION.md` l.1039) | include: add to plan |
| 35 | Can Large Language Models Unlock Novel Scientific Research Ideas? (Kumar, 2024) | venue not given | SS `can-large-language-models-unlock-novel-scientific-research-4jqj5lmdn854` | 4 LLMs, 5 domains | N | exclude: superseded by #34 |
| 36 | IdeaReward: Benchmarking and Training Reward Models for Research Idea Generation (2026) | arXiv 2611.36487 (Lacuna) | LA `ideareward-benchmarking-and-training-reward-models-e336` | Title only returned (unverified) | N | maybe |

### 2c. Novelty measurement from bibliometrics (concept-pair novelty)

| # | Title (first author, year) | Venue as given | Link | Relevance note | Cited | Decision |
|---|---|---|---|---|---|---|
| 37 | Quantifying Conceptual Novelty in the Biomedical Literature (Mishra, 2016) | D-lib Magazine | SS `quantifying-conceptual-novelty-in-the-biomedical-literature-xwzsqfqw9x` | M/R: novelty of a paper from the youngest MeSH term or term pair, by years and volume of prior work. Bears on "zero co-occurrence" as a novelty definition | N | include |
| 38 | Measuring novelty in science with word embedding (Shibayama, 2021) | PLOS ONE | SS `measuring-novelty-in-science-with-word-embedding-uaghwji6qe` | Novelty as semantically distant reference combinations | N | maybe |
| 39 | Measuring the novelty of scientific publications: fastText and LOF (Jeon, 2023) | venue not given | SS `measuring-the-novelty-of-scientific-publications-a-fasttext-b69cv14svi` | Title-based novelty score | N | exclude |
| 40 | A Content-Based Novelty Measure for Scholarly Publications (Wang, 2024; arXiv and LNCS entries) | arXiv.org; Lecture Notes in Computer Science | SS `a-content-based-novelty-measure-for-scholarly-publications-a-m2e7urngg5` | Language-model surprise as novelty | N | exclude |
| 41 | Identify novel elements of knowledge with word embedding (Yin, 2023) | PLOS ONE | SS `identify-novel-elements-of-knowledge-with-word-embedding-3qwgtv86` | Element novelty | N | exclude |
| 42 | Outlier Detection in Cross-Context Link Discovery for Creative Literature Mining (Petric, 2012) | The Computer Journal | SS `outlier-detection-in-cross-context-link-discovery-for-1nib1udkce` | LBD via outliers | N | exclude |

### 2d. Concept-graph link prediction and forecasting

| # | Title (first author, year) | Venue as given | Link | Relevance note | Cited | Decision |
|---|---|---|---|---|---|---|
| 43 | Generation and human-expert evaluation of interesting research ideas using knowledge graphs and LLMs (Gu, 2024; SciMuse preprint) | Preprint | SS `generation-and-human-expert-evaluation-of-interesting-9sat2lsa14` | G: KG from 58M papers + GPT-4; >100 group leaders. PNAS 2026 version **not returned (unverified)** | P | include (already cited) |
| 44 | Forecasting high-impact research topics via machine learning on evolving knowledge graphs (Gu, 2025; = "Impact4Cast" per `PROPOSAL.md`) | Machine learning: science and technology | SS `forecasting-high-impact-research-topics-via-machine-learning-392kuex9ox2x` | R/G: time-split impact prediction on an evolving KG, AUC > 0.9 | P | include (already cited) |
| 45 | Predicting the Future of AI with AI: High-quality link prediction in an exponentially growing knowledge network (Krenn, 2022; Science4Cast) | arXiv.org | SS `predicting-the-future-of-ai-with-ai-high-quality-link-sti9lirs` | R/G: benchmark for predicting future state of an evolving semantic network; direct precedent for time-split concept-pair evaluation | N | include |
| 46 | Predicting research trends with semantic and neural networks with an application in quantum physics (Krenn, 2020; SemNet) | PNAS | SS `predicting-research-trends-with-semantic-and-neural-networks-2sey6fdpvn` | G/R: semantic network from 750k papers, predicts future trends | N | include |
| 47 | Explainable Forecasting of Scientific Breakthroughs from Concept Network Dynamics (Maillart, 2026) | venue not given | SS `explainable-forecasting-of-scientific-breakthroughs-from-wggotcd1ft8g` | G/R: forecasts concept-pair link formation on **OpenAlex concept networks**, LightGBM, 59 features | N | include: same data source family |
| 48 | Time-aware link prediction to explore network effects on temporal knowledge evolution (Choudhury, 2016) | Scientometrics | SS `time-aware-link-prediction-to-explore-network-effects-on-4sp3ua6lpd` | G/R: link prediction on keyword co-word networks, in a candidate target venue | N | include |
| 49 | Time-Aligned Evolving Concept Graphs for Scientific Relation Forecasting (Sun, 2026) | venue not given | SS `time-aligned-evolving-concept-graphs-for-scientific-relation-1e4jf7hncb7j` | G/R: relation forecasting, AUROC 0.9722 | N | maybe |
| 50 | SCoR: A Hierarchical Framework for Forecasting Relations Between Scientific Concepts (Wang, 2026) | venue not given | SS `scor-a-hierarchical-framework-for-forecasting-relations-elxbk359yt73` | G/R: co-occurrence is shared attention, not scientific meaning; SCoR-Bench | N | maybe |
| 51 | FOS: A Large-Scale Temporal Graph Benchmark for Scientific Interdisciplinary Link Prediction (Rezaee, 2025) | arXiv.org | SS `fos-a-large-scale-temporal-graph-benchmark-for-scientific-08x40hbgwyvx` | G/R: 65,027 sub-fields, 1827 to 2024 | N | maybe |
| 52 | Link Prediction for Hypothesis Generation: An Active Curriculum Learning Infused Temporal Graph-Based Approach (Akujuobi, 2023 preprint; Artif. Intell. Rev. 2024) | Preprint (SciSpace); Artif. Intell. Rev. (Lacuna) | SS `link-prediction-for-hypothesis-generation-an-active-ue1u6nusf6`; LA `link-prediction-for-hypothesis-generation-an-active` | G/R: temporal graph LBD | N | maybe |
| 53 | Hypotheses generation as supervised link discovery ... on large-scale biomedical concept networks (Katukuri, 2012) | BMC Genomics | SS `hypotheses-generation-as-supervised-link-discovery-with-ezbq2doa4k` | G: hypothesis generation as link discovery on concept network | N | maybe |
| 54 | ResearchLink (Borrego, Knowledge-Based Systems 2025; named in plan) | **not returned** | none: Q15 found no match | Targeted query Q15 returned five unrelated LBD papers | P (plan only) | unverified: plan entry not confirmed by these tools |
| 55 | Chung, Seol & Yoon, SAO patent KG, IEEE TEM 2026 (named in plan) | **not searched** | none | No dedicated query was run | P (plan only) | unverified here |
| 56 | THBKG: A Temporal Biomedical Knowledge Graph for Decision-Aligned Clinical Advancement Prediction (Siu, 2026) | arXiv (per Consensus) | CO `w:a0fad9f3-ef63-4823-858f-08af80c5b6bd/` | R: evidence "as of a past date", retrospective validation | N | maybe: biomedical |
| 57 | Unifying temporal KG and LLMs for Biomedical Hypothesis generation via temporal soft Prompting (Wang, 2026) | J. Biomed. Informatics | SS `unifying-temporal-knowledge-graph-and-llms-for-biomedical-egb2lviqe1l8`; CO `w:3d0ebbfd-b42f-49ca-b5d4-9bfd58a4ebf3/` | G/R: temporal KG + LLM | N | maybe |
| 58 | Temporal Knowledge Graph Forecasting Without Knowledge Using In-Context Learning (Lee, 2023) | EMNLP (per Consensus) | CO `w:c8ea918e-2a51-4e0c-b64c-b66b79e6a0ad/` | General TKG forecasting | N | exclude: not science |

### 2e. Graph / keyword-path / retrieval-grounded idea generation

| # | Title (first author, year) | Venue as given | Link | Relevance note | Cited | Decision |
|---|---|---|---|---|---|---|
| 59 | Graph2Idea: Retrieval-Augmented Scientific Idea Generation with Graph-Structured Contexts (Li, 2026) | arXiv (per Consensus) | SS `graph2idea-retrieval-augmented-scientific-idea-generation-2jhqx2ywhljn`; CO `w:2f0c6d3f-20bb-487c-a6e4-610d991262ce/` | G: target-centred KG vs flat retrieved text; Novelty 0.45 to 0.52 | P | include (already cited) |
| 60 | Exploring and Verbalizing Academic Ideas by Concept Co-occurrence (Xu, 2023) | ACL 2023 | SS `exploring-and-verbalizing-academic-ideas-by-concept-co-lx4x5g2a` | G: evolving concept co-occurrence graphs, LLM verbalises new concept pairs. Very close to our keyword-pair generator | N | include |
| 61 | Deep Ideation: Designing LLM Agents to Generate Novel Research Ideas on Scientific Concept Network (Zhao, 2025) | venue not given | SS `deep-ideation-designing-llm-agents-to-generate-novel-f7jn4ekuo0y8` | G: argues keyword co-occurrence and similarity ignore contextual relations | N | include |
| 62 | Spacer: Towards Engineered Scientific Inspiration (Lee, 2025) | arXiv.org | SS `spacer-towards-engineered-scientific-inspiration-5catdmopo48j` | G: decomposes information into keywords and draws ideas from unexplored keyword connections | N | include: closest keyword-connection generator |
| 63 | The Compressive Knowledge Graph Hypothesis: Which Graph Facts Matter for Scientific Hypothesis Generation? (Sourav, 2026) | venue not given | SS `the-compressive-knowledge-graph-hypothesis-which-graph-alljn9csla77` | G: "no-KG outputs also recover substantial graph" content; KG utility selective and model-dependent. Consistent with a graph-vs-retrieval null | N | include |
| 64 | Improving Scientific Hypothesis Generation with Knowledge Grounded LLMs (Xiong, 2024; KG-CoI) | arXiv.org | SS `improving-scientific-hypothesis-generation-with-knowledge-6hd9xzdygra4` | G: KG grounding to cut hallucination | N | maybe |
| 65 | HypoKG: Evidence-Disciplined Biomedical Hypothesis Generation (Okonkwo, 2026) | venue not given | SS `hypokg-evidence-disciplined-biomedical-hypothesis-generation-ehwl2ibtcual` | G: 550 KG paths, 13,200 hypotheses, four information conditions | N | maybe |
| 66 | Evidence Paths: Grounding LLM-Generated Hypotheses in Semantic Web KGs (Di Matteo, 2026) | Book | SS `evidence-paths-grounding-llm-generated-hypotheses-in-1szrio4o5x0p` | G: navigable evidence chains | N | maybe |
| 67 | HyGRAIL: Cost-Aware and Evidence-Grounded Scientific Hypothesis Discovery over KGs (Sun, 2026) | venue not given | SS `hygrail-cost-aware-and-evidence-grounded-scientific-ulqs6rxhb7cg` | G: GNN triage + LLM review, MatKG | N | maybe |
| 68 | Graph Your Way to Inspiration (Xie, 2025; GYWI) | venue not given | SS `graph-your-way-to-inspiration-integrating-co-author-graphs-fw7xno7bnosz` | G: author KG + RAG | N | maybe |
| 69 | Graphs of Research: Citation Evolution Graphs as Supervision for Research Idea Generation (Gao, 2026) | venue not given | SS `graphs-of-research-citation-evolution-graphs-as-supervision-tamvkyaqu3mf` | G: citation-graph supervision | N | maybe |
| 70 | From Mechanism Discovery to Proposal Closure: Graph-Grounded Hierarchical Search for Scientific Ideation (2026) | COLM 2026 (Lacuna) | LA `from-mechanism-discovery-to-proposal-closure-graph-grounded` | G: title only returned (unverified) | N | maybe |
| 71 | Toward Auto-Research: Mining Falsifiable Research Ideas from Paper KGs with Categorical Structure (Wang, 2026) | venue not given | SS `toward-auto-research-mining-falsifiable-research-ideas-from-zolsbpvwje2b` | G: typed graph composition | N | maybe |
| 72 | SciAgents (Ghafarollahi & Buehler, 2024) | Advanced Materials, 172 citations | SS `sciagents-automating-scientific-discovery-through-34vlr8vmvyjo` (arXiv version `...-multi-1ikqdzwa5m2a`) | G: ontological KG + multi-agent | P | include (already cited) |
| 73 | GraphAgents: KG-Guided Agentic AI for Cross-Domain Materials Design (Stewart, 2026) | venue not given | SS `graphagents-knowledge-graph-guided-agentic-ai-for-cross-5ozsttcvmq3o` | G: KG-guided agents, ablation vs single-shot | N | maybe |
| 74 | Higher-Order Knowledge Representations for Agentic Scientific Reasoning (Stewart, 2026) | venue not given | SS `higher-order-knowledge-representations-for-agentic-3bncnl3v66fc` | Hypergraph variant | N | exclude: marginal |
| 75 | Evolving Idea Graphs with Learnable Edits-and-Commits (Dong, 2026) | venue not given | SS `evolving-idea-graphs-with-learnable-edits-and-commits-for-9hal7zsz5f6k` | Idea-level graph; AI Idea Bench 2025 and LiveIdeaBench | N | exclude: graph is of ideas, not concepts |
| 76 | FlowPIE (Wang, 2026) | venue not given | SS `flowpie-test-time-scientific-idea-evolution-with-flow-guided-sav7fxmyfsil` | MCTS literature exploration | N | exclude |
| 77 | Scideator (Radensky, 2026) | Proceedings Article (SciSpace) | SS `scideator-human-llm-compound-system-for-scientific-ideation-xse1xtvfgewf` | G: facet recombination with novelty check | P | include (already cited) |
| 78 | Learning to Generate Novel Scientific Directions with Contextualized LBD (Wang, 2023; SciMON identity unverified by tools) | arXiv.org, 69 citations | SS `learning-to-generate-novel-scientific-directions-with-2aav6ndy` | G/M: contextualised LBD, retrieval and iterative novelty comparison | P (as SciMON) | include (already cited) |
| 79 | ResearchBench (Liu, 2026) | Findings of ACL (per Consensus), 101 citations | CO `w:6df53496-6cd8-47e3-b6cb-899ce0ccd185/` | R: inspiration retrieval / composition / ranking, 2024+ papers to limit contamination | P | include (already cited) |
| 80 | Sparking Scientific Creativity via LLM-Driven Interdisciplinary Inspiration (Kargupta, 2026; Idea-Catalyst) | venue not given | SS `sparking-scientific-creativity-via-llm-driven-71sr485uzhh8` | Cross-domain inspiration | P | include (already cited) |
| 81 | ResearchAgent: Iterative Research Idea Generation over Scientific Literature with LLMs (Baek, 2025) | NAACL 2025; DOI 10.18653/v1/2025.naacl-long.342 (Lacuna) | SS `researchagent-iterative-research-idea-generation-over-3kbr98azdb`; CO `w:a8eafc35-b1b5-413a-9fa5-cf59a2931159/` | G: academic graph + entity store + reviewer agents; 524 citations (Consensus) | R (`AIR_RESEARCH_COMPARISON_2026-12-10.md`) | include: add to plan table |
| 82 | Chain of Ideas (Li, 2025) | EMNLP Findings 2025 (Lacuna `emnlp`), 147 citations | LA `chain-of-ideas-revolutionizing-research-via-novel-idea`; SS `chain-of-ideas-revolutionizing-research-in-novel-idea-71jdw5g6128w` | Baseline idea generator | N | include: common baseline |
| 83 | IdeaBench (Guo, 2025) | KDD 2025; DOI 10.1145/3711896.3737419 (Lacuna) | LA `ideabench-benchmarking-large-language-models-for-research` | R: idea-generation benchmark built from papers | N | include |
| 84 | AI Idea Bench 2025 (2025) | arXiv / OpenReview (Lacuna) | LA `ai-idea-bench-2025-ai-research-idea-generation` | R: idea-generation benchmark | N | include |
| 85 | LLMs can realize combinatorial creativity (Gu, 2024) | venue not given | SS `llms-can-realize-combinatorial-creativity-generating-l719kfhlctr7` | Combinatorial creativity with cross-domain retrieval | N | maybe |
| 86 | Large Language Models for Scientific Idea Generation: A Creativity-Centered Survey (Shahhosseini, 2025) | arXiv.org | SS `large-language-models-for-scientific-idea-generation-a-0749u69tm8c7` | Survey, five method families | N | maybe: mine its reference list |
| 87 | IdeaScientist (Liu, 2026) | venue not given | SS `ideascientist-orchestrating-agents-for-grounded-scientific-62s1c7sx4eky` | Gap finding, cross-field mechanism, RL | N | maybe |
| 88 | DeepInnovator (Fan, 2026) | venue not given | SS `deepinnovator-triggering-the-innovative-capabilities-of-llms-9ecco3t3qt7q` | Training framework | N | exclude |
| 89 | Learning to Generate Research Idea with Dynamic Control (Li, 2024) | venue not given | SS `learning-to-generate-research-idea-with-dynamic-control-6mw7liqqa0sh` | SFT + RL | N | exclude |
| 90 | Can LLMs generate novel scientific ideas? ... data-driven astronomy (Zhao, 2026; AstroInsight) | EPJ Data Science | SS `can-large-language-models-generate-novel-scientific-ideas-a-vqmhqwldhglt` | Single-domain system | N | exclude |
| 91 | SciPIP (Wang, 2024) | venue not given | SS `scipip-an-llm-based-scientific-paper-idea-proposer-1r2uqxd6vhyl` | NLP idea proposer | N | exclude |
| 92 | ResearchTown: Simulator of Human Research Community (Yu, 2024) | venue not given | SS `researchtown-simulator-of-human-research-community-25dkfyfaupmr` | Community simulation | N | exclude |
| 93 | IDEAgent: Agentic Quality-Diversity Search for Research Idea Generation (2026) | arXiv 2607.22375 (Lacuna) | LA `ideagent-agentic-quality-diversity-search-for-research-idea` | Title only | N | exclude |
| 94 | Innovation Discovery System for Networking Research (Zhang, 2026) | arXiv 2603.26496 (Lacuna) | LA `innovation-discovery-system-for-networking-research` | Single-domain system | N | exclude |
| 95 | The AI Scientist (Lu, 2024) | arXiv / OpenReview (Lacuna) | LA `the-ai-scientist-towards-fully-automated-open-ended` | End-to-end, not ideation | R (`AIR_RESEARCH_COMPARISON`) | exclude |
| 96 | Evaluating LLMs in Scientific Discovery (Song, 2025) | arXiv.org | SS `evaluating-large-language-models-in-scientific-discovery-9q2v3gvv50g6` | Scenario benchmark, not ideation novelty | N | exclude |
| 97 | IDRBench: Understanding LLMs' Ability on Interdisciplinary Research (Shen, 2025) | arXiv.org | SS `understanding-large-language-models-ability-on-h2t7on08rd09` | Interdisciplinary ideas; weak link | N | exclude |
| 98 | HiSciBench (Zhang, 2025) | arXiv.org | SS `hiscibench-a-hierarchical-multi-disciplinary-benchmark-for-gcp2an9s44nu` | General science benchmark | N | exclude |
| 99 | DiscoveryBench (Majumder, 2024) | venue not given | SS `discoverybench-towards-data-driven-discovery-with-large-4l6g228kv1` | Data-driven discovery | N | exclude |
| 100 | TCA-SIR: Target-Conditioned Abstractions for Scientific Inspiration Retrieval (Suzuki, 2026) | venue not given | SS `tca-sir-learning-target-conditioned-abstractions-for-tziexcayhqcx` | Retrieval on ResearchBench | N | exclude: marginal |
| 101 | SCI-IDEA (Keya, 2026) | Machine Learning | SS `sci-idea-context-aware-scientific-ideation-using-token-and-uoebaa2c3gp9` | Researcher-profile ideation | N | exclude |
| 102 | EvoSci (Xiong, 2026) | venue not given | SS `evosci-a-bio-inspired-multi-agent-framework-for-the-ju1qkhgs4l0l` | Multi-agent, LLM-review scored | N | exclude |
| 103 | Collaborative Swarm Intelligence Framework for Multi-Agent Scientific Discovery (Chekuri, 2024) | Int. J. Comput. Sci. Eng. AI | SS `collaborative-swarm-intelligence-framework-for-multi-agent-8vyqad0vwga7` | Unvalidated claims (98% novelty detection) | N | exclude |
| 104 | SciToolAgent (Ding, 2025) | Nature Computational Science | SS `scitoolagent-a-knowledge-graph-driven-scientific-agent-for-zfyr5ji82hh3` | Tool use | N | exclude |
| 105 | SciAgent (Li, 2025) | arXiv.org | SS `sciagent-a-unified-multi-agent-system-for-generalistic-i1n9j88hn7u7` | Problem solving, not ideation | N | exclude |
| 106 | Automating AI Discovery for Biomedicine Through KGs and LLM Agents (Aamer, 2026) | venue not given | SS `automating-ai-discovery-for-biomedicine-through-knowledge-euslqnsmf425` | Biomedical agent | N | exclude |
| 107 | HypoChainer (Jiang, 2025; two entries, TVCG) | IEEE TVCG | SS `hypochainer-a-collaborative-system-combining-llms-and-8y8l633x96fo` | Visual analytics | N | exclude |
| 108 | Knowledge Graphs & Transformers for Hypothesis Generation (Alivanistos, 2025 dissertation) | venue not given | SS `knowledge-graphs-transformers-for-hypothesis-generation-r8qllbr4g4wv` | Thesis | N | exclude |

### 2f. Cross-domain analogy and "alien" novelty

| # | Title (first author, year) | Venue as given | Link | Relevance note | Cited | Decision |
|---|---|---|---|---|---|---|
| 109 | The Alien Space of Science: Sampling Coherent but Cognitively Unavailable Research Directions (Artiles, 2026) | venue not given | SS `the-alien-space-of-science-sampling-coherent-but-cognitively-unxmb8ikjg26` | G/M: directions plausible but unlikely under the existing researcher distribution | R (`AGENT_DISCUSSION.md` l.42, `ALIEN_CODE_REUSE.md`, others; arXiv 2603.01092 per repo) | include: already tracked, absent from plan table |
| 110 | Unlocking LLM Creativity in Science through Analogical Reasoning (Shen, 2026) | venue not given | SS `unlocking-llm-creativity-in-science-through-analogical-f0679c76ol0j` | Analogical reasoning reduces mode collapse; four biomedical tasks | R (`AGENT_DISCUSSION.md`) | include: add to plan table |
| 111 | Fluid Transformers and Creative Analogies (Ding, 2023) | Creativity and Cognition | SS `fluid-transformers-and-creative-analogies-exploring-large-1eumlplq` | LLM cross-domain analogies helpful in problem reformulation; human-computer interaction | N | maybe |
| 112 | LacMaterial: LLMs as Analogical Chemists for Materials Discovery (Guo, 2025) | venue not given | SS `lacmaterial-large-language-models-as-analogical-chemists-for-4aeml84uocpo` | Battery materials only | N | exclude |
| 113 | MedDiscovery (2025) | Repository | SS `meddiscovery-toward-systematic-discovery-of-cross-domain-r2qu9rximzvn` | Argues evidence-volume criteria bias against low-precedent breakthroughs; repository, not peer reviewed | N | maybe: relevant to novelty definitions |

### 2g. Literature-based discovery (Swanson ABC)

| # | Title (first author, year) | Venue as given | Link | Relevance note | Cited | Decision |
|---|---|---|---|---|---|---|
| 114 | Literature-based discovery: Beyond the ABCs (Smalheiser, 2012) | J. Assoc. Inf. Sci. Technol., 87 citations | SS `literature-based-discovery-beyond-the-abcs-3mdyil421d` | Review; calls for objective interestingness measures. Standard LBD citation | N | include |
| 115 | Literature-Based Discovery beyond the ABC paradigm: a contrastive approach (Moreau, 2021) | bioRxiv | SS `literature-based-discovery-beyond-the-abc-paradigm-a-yf1knbf948` | R: tests ABC on 8 recent discoveries; limited evidence outside narrow spaces | N | include: retrospective LBD evaluation precedent |
| 116 | A context-based ABC model for literature-based discovery (Kim, 2019) | PLOS ONE | SS `a-context-based-abc-model-for-literature-based-discovery-1j04lmqplx` | ABC with biological context | N | maybe |
| 117 | Enriched knowledge representation in biological fields: LBD in Alzheimer's (Pu, 2025) | J. Biomed. Semantics | SS `enriched-knowledge-representation-in-biological-fields-a-w43smdogb79k` | Pairwise KG limits for ABC | N | maybe |
| 118 | Literature Based Discovery (LBD): Towards Hypothesis Generation ... (Bhasuran, 2023) | arXiv.org | SS `literature-based-discovery-lbd-towards-hypothesis-generation-1jvkh5as9d` | Review incl. transformers | N | maybe |
| 119 | Literature-based Discovery (Owen/Mackenzie et al., 2008 volume) | Information science and knowledge management | CO `w:809054bb-b0de-4628-be9b-6ed24f5d1a92/` | Founding volume, 54 citations | N | maybe |
| 120 | Towards Computation of Novel Ideas from Corpora of Scientific Text (Liu, 2015) | ECML | SS `towards-computation-of-novel-ideas-from-corpora-of-5efdc3bsca` | Idea = problem/solution phrase pair; precision/recall on Science | N | maybe |
| 121 | A Knowledge Graph-Based Pipeline for LBD ... Machine Learning Pilot Study (Ata, 2026) | venue not given | SS `a-knowledge-graph-based-pipeline-for-literature-based-qoigzxd0i435` | Multi-hop gap detection, "25 times better than random" | N | maybe |
| 122 | Detection of Hidden Knowledge Using a Citation-Based Approach Based on Swanson's ABC Model (Hahm, 2015; two entries) | J. Korean Soc. Inf. Manag. | SS `detection-of-hidden-knowledge-using-a-citation-based-5g2ww725dt` | Fish oil replication | N | exclude |
| 123 | Discovering relational knowledge ... using ILP (Thaicharoen, 2009) | CIDM | SS `discovering-relational-knowledge-from-two-disjoint-sets-of-1xbvty3q1r` | Old method | N | exclude |
| 124 | Inferring Undiscovered Public Knowledge by Text Mining-driven Graph Model (Heo, 2014) | Data and Text Mining in Bioinformatics | SS `inferring-undiscovered-public-knowledge-by-using-text-mining-kpu06p327d` | Old method | N | exclude |
| 125 | An automatic hypothesis generation for plausible linkage between xanthium and diabetes (Syafiandini, 2022) | Dental science reports | SS `an-automatic-hypothesis-generation-for-plausible-linkage-3081p138` | Single case study | N | exclude |
| 126 | Steretic Logic (Krol, 2026) | PhilPapers | CO `w:3dc31150-f77b-4eee-9da4-5f61d8a3ddbf/` | Philosophy of absence | N | exclude |
| 127 | Supercomputing Detection of Swanson's Relationship Between Raynaud's Disease and Dietary Fish Oil (2002 report) | UIUC report | CO `w:9b5aa30c-3bbb-47be-8479-4325274dcb4e/` | Old replication | N | exclude |

**Swanson 1986.** `AGENT_DISCUSSION.md` l.1077 cites it (doi:10.1353/pbm.1986.0087). None of my tools returned the 1986 paper, so I did not verify it here (**unverified by tools**).

**Off-topic records returned and not individually screened (14):** Lacuna L2 returned 9 generic KG-embedding link-prediction papers (e.g. Knowledge Graph Embedding for Link Prediction: A Comparative Analysis; hierarchy-aware KG embeddings; KG-LLM; HierTKG; negative-sample generation; out-of-graph link prediction). Lacuna L3 returned 5 non-ideation papers (an EMT guidelines paper, a package-hallucination paper, a hallucination survey, Visual Instruction Tuning, and a citation-generation paper). They have no bearing on this audit.

**Screening totals.** Ledger rows: 127 (rows 1 to 127; row 54 and 55 are plan entries I could not confirm). Plus 14 off-topic records = 141 unique candidates screened. Some of the 187 returned records were duplicates across queries or across tools (for example HindSight appeared in Q5, Q6, Q8 and Q13).

## 3. Included papers not already cited

"Not cited" means grep for title or first author found no mention in repo Markdown, Python, text, BibTeX or TOML files outside this audit. The plan's related-work table (`docs/IMPROVEMENTS_AND_PAPER_PLAN.md`, Pass 3) lists: SciMuse, Impact4Cast, Scideator, SciMON, SciAgents, ResearchBench, Graph2Idea, ResearchLink, Chung/Seol/Yoon. The same file also names Idea-Catalyst and Swanson ABC in the to-do list (l.49).

**A. Included, not cited anywhere in the repo (27 papers).**

| Priority | Paper (ledger #) | Why it matters |
|---|---|---|
| High | HindSight (1) | Time-split retrospective evaluation of generated ideas against future publications |
| High | IdeaForecastBench (2) | Rolling cutoff benchmark, retrieve-then-judge, two judges reported separately |
| High | Historical Backtesting (3) | Protocol with frozen questions and a future corpus |
| High | Future-Aligned Research Proposals (4) | Time-sliced forecasting score |
| High | Continuous Knowledge Metabolism (5) | Predictive validation against later papers |
| High | Recombination or Discovery? (12) | Date-cutoff novelty audit with a flagged re-audit |
| High | Old Ideas, Novel Problems (18) | Novelty judges are unstable under prompt design |
| High | On the Limits of LLM-as-Judge (17) | Judges overestimate novelty vs experts |
| High | Problem Choice Without a Referee (11) | Direct critique of rediscovery benchmarks (unreviewed repository item) |
| Medium | Is this Idea Novel? / RINoBench (19) | Judge vs human gold standard |
| Medium | MOOSE-Chem (10) | Rediscovery of held-out hypotheses |
| Medium | Science4Cast (45), SemNet (46) | Time-split concept-network forecasting by the same group as SciMuse/Impact4Cast |
| Medium | Maillart et al. concept network forecasting (47) | OpenAlex concept networks, same data source family |
| Medium | Choudhury & Uddin, Scientometrics 2016 (48) | Keyword co-word link prediction in a target venue |
| Medium | Xu et al., ACL 2023 concept co-occurrence (60) | Keyword-pair idea generation with an LLM |
| Medium | Spacer (62), Deep Ideation (61) | Keyword/concept-connection generators |
| Medium | Compressive KG Hypothesis (63) | Graph context may add little beyond the model's own knowledge |
| Medium | Contemporary AI lacks the imagination (32), Ideation Arena (33) | Large human rating studies |
| Medium | Mishra & Torvik (37) | Concept-pair temporal novelty (relates to "zero co-occurrence") |
| Medium | Chain of Ideas (82), IdeaBench (83), AI Idea Bench 2025 (84) | Standard generators and benchmarks reviewers will expect |
| Low | Smalheiser 2012 (114), Moreau 2021 (115) | LBD background; Moreau is a retrospective LBD evaluation |

That is 27 papers: ledger numbers 1, 2, 3, 4, 5, 10, 11, 12, 17, 18, 19, 32, 33, 37, 45, 46, 47, 48, 60, 61, 62, 63, 82, 83, 84, 114, 115.

**B. Included, cited somewhere in the repo but missing from the plan's related-work table (4 papers).**
- Si et al. (34), cited in `AGENT_DISCUSSION.md`.
- ResearchAgent (81), cited in `docs/AIR_RESEARCH_COMPARISON_2026-12-10.md`.
- Alien Space of Science (109), cited in several docs.
- Unlocking LLM Creativity through Analogical Reasoning (110), cited in `AGENT_DISCUSSION.md`.

**C. Already cited in the plan and re-found by the tools (verified present):** SciMuse preprint (43), Gu & Krenn forecasting (44), Graph2Idea (59), SciAgents (72), Scideator (77), SciMON via the C-LBD title (78, identity unverified), ResearchBench (79), Idea-Catalyst (80).

**D. Plan entries these tools did not verify:** ResearchLink (54), Chung/Seol/Yoon (55), SciMuse's PNAS 2026 version, and the title "Impact4Cast" (mapped through `PROPOSAL.md`).

## 4. Gaps and risks

1. **The retrospective-benchmark idea is not new.** At least five 2026 items already evaluate idea generators by matching their outputs to later literature: HindSight, IdeaForecastBench, Historical Backtesting, Future-Aligned Proposals and Continuous Knowledge Metabolism. HindSight and IdeaForecastBench are the closest (temporal cutoff, matching to later papers, a retrieve-then-judge step). The plan's list has none of them, and its "reusable benchmark protocol" claim (time split, known-match controls, search audit) cannot be presented as a new idea without a direct comparison. What may still be new is the audit layer (known-match controls, independent search audit, human-label validation of the matcher). I could only check that from abstracts.

2. **The matcher-sensitivity headline has near neighbours.** "Old Ideas, Novel Problems" (novelty judges unstable under prompt design), "On the Limits of LLM-as-Judge" and RINoBench report related judge unreliability for novelty. IdeaForecastBench reports two judges separately. Our distinct angle is a matcher plus retrieval pipeline in a time-split benchmark, with a 3 to 4 fold change in match rate. A reviewer could say the general lesson is known. The claim should be scoped to the retrieve-and-judge matcher in retrospective evaluation, and the new papers must be cited and contrasted.

3. **A critique of our evaluation logic exists.** "Problem Choice Without a Referee" argues that automated novelty checks can certify an empty search and that rediscovery benchmarks credit what humans found next. It is an unreviewed repository item, but its argument overlaps our own finding that only 2 of 35 pair-level later matches test the proposed hypothesis. Expect this objection and answer it with the hypothesis-level mismatch result.

4. **Graph or keyword-path generation is crowded, and a null result has precedent.** Xu et al. (ACL 2023) and Spacer already generate ideas from concept or keyword connections, and Krenn's group has run time-split concept-graph link prediction since 2020. SciMuse (already in the plan) found no graph advantage over a titles-only baseline. The Compressive KG Hypothesis paper reports that outputs without the KG recover much of the graph content. So "G does not beat R" is plausible and consistent with prior work, but it is not a surprising finding on its own. A positive G result would need to be explained against these.

5. **Same-source concept-network forecasting.** Maillart et al. use OpenAlex concept networks, the same data family as our keyword graph. If a reviewer asks why we do not use their link-prediction features as a baseline, we have no answer yet.

6. **Evaluation by human experts is already large.** Si et al., Bao et al. (6,749 scientists) and Ideation Arena (105 experts, 6,000 comparisons) dwarf our planned two-rater, 24-proposal packet. The human-rating step can only be a small validation of the matcher, not a quality claim.

7. **Contamination and cutoffs.** ResearchBench restricts to 2024+ papers to limit pretraining contamination; the time-split papers above freeze a cutoff. The plan should state how our generators avoid post-cutoff knowledge (the plan mentions a "hindsight probe", which is a generic term here and not the HindSight paper).

8. **Audit limits.** No snowballing, no OpenAlex, abstract-level reading only, Consensus capped at 3 results per query, SciMON/Impact4Cast/SciMuse-PNAS identities unconfirmed by tools, several 2026 items are arXiv-only or repository items, and "Priced Guidance" (7), ScholarEval (28), IdeaReward (36) and the Graph-Grounded Hierarchical Search paper (70) were seen as titles only. Before submission: read the full text of #1, #2, #3, #4, #12, #17, #18 and #11, run forward citation search on SciMuse, Science4Cast and HindSight once the OpenAlex budget resets, and re-run a Swanson-1986 lookup.
