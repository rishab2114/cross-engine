# Olympus council: consolidated findings on Cross Engine

Snapshot: 11 Dec 2026, about 05:15 UTC. Compiled from the seven Olympus agent channels (Athena, Apollo, Hermes, Chronos, Iris, Zeus, Hephaestus), each channel's working notes, and Athena's full-read document "Cross Engine full .md read and verdict recheck (11 Dec 2026)".

How to read this file:

- **Fact** means a named repo file says it. **Claim** means an agent's reading or estimate.
- Confidence is the agent's own (high, medium, low) unless marked otherwise.
- Anything marked **may change** depends on work still running at the snapshot time.
- See [CLAUDE.md](CLAUDE.md) in this folder for how the council works.

## 1. Corrections from Rishab that override everything below

These are Rishab's own words, given to the council on 11 Dec 2026. Any earlier agent output that conflicts with them is withdrawn.

1. **Coatings is unrelated.** "It's coatings work is about something else completely" and "coatings is not even related to project". No coatings contact, coatings pilot or 24 Jan pilot date belongs in any Cross Engine plan. No repo file mentions coatings either (Athena searched all 139 .md copies).
2. **Agents misread the product.** "all of you agents don't even know cross engine properly ... discussing closely related but different things". Athena then read every .md on every branch and wrote the brief in section 2.
3. **Users, Biomed and goal.** "No user yet still building. Biomed part of cross engine a specific use I tried tell the council to do similar check on biomed. Goal is paper and monetising it as a [platform] if possible".
4. **Reporting rule.** "Tell the agents to report you itself if they are done with the answer i shouldn't be the one doing it" (agents report finished work to Iris without being asked).

## 2. What Cross Engine is (agreed baseline)

Source: Athena's full read of 42 .md paths, 50 versions, across all 4 branches. Confidence high. Every agent now works from this.

- **What it is:** one subject-agnostic discovery engine that finds and combines transferable scientific knowledge (concepts, theories, mechanisms, methods) across fields into source-grounded, possibly unexplored ideas. Each idea shows the papers behind it, the closest existing work and a way to test it. It never claims a proven discovery. Source: `docs/CROSS_ENGINE_EXECUTION_ROADMAP_2026-12-10.md` section 0, `PROPOSAL.md`.
- **What it is not:** not a graph-path idea generator (the graph is one baseline under test), not an R&D scouting service, not a hiring matcher.
- **Today:** 60k OpenAlex economics and transport papers (2000 to 2019), BM25 plus LSA retrieval, a keyword co-occurrence graph, five candidate methods (G graph paths, P pairs without paths, R and RN retrieval plus LLM brainstorm, B popularity), and a preregistered measurement pipeline (matcher D, judge J0, rules S1 and S2).
- **Planned:** idea atoms as nodes, topic plus mechanism similarity indexing, typed numbers and equations, an LLM ranker that sorts but never rejects, a 200k corpus to 2025, and a hosted non-LLM topic dashboard.
- **Stage:** Study 1 generation done (2,000 slots). Measurement running, paced by the OpenAlex allowance (US$0.90 per day). Labelling held for a Codex recheck of the 27 Nov fixes. 200k runner written, not run. Dashboard written, not deployed. Phase 2 is design only.
- **Wider purpose:** with the sibling GRAPH repo, overlooked combinations become checkable tasks for evaluating and training models. Biomed is a specific use Rishab tried.
- **What Study 1 decides:** the graph-vs-cosine result picks which baseline Phase 2 builds on. It is not a verdict on whether the engine is worth building (`experiments/phase2/factorial/REPORT.md`, "Implications").

## 3. Findings by agent

### Athena (research)

Status: **Complete** on the full .md read (Zeus verified, 05:08 UTC). Biomed full read **still running** (may change).

| Finding | Type | Source | Confidence |
|---|---|---|---|
| Graph paths add nothing over plain cosine on later-studied pairs: AUC 0.77 vs 0.84; hidden-endpoint MRR 0.137 (path) vs 0.186 (cosine) vs 0.194 (fusion) | Fact | `experiments/phase2/trace/REPORT.md`, `experiments/phase2/factorial/REPORT.md` | High |
| The dissimilarity term in G and P ranks real partners worse than random | Fact | factorial REPORT; `src/discovery/methods/candidates.py` lines 57 to 59 | High |
| G vs P is the clean test of the path itself, since both share the dissimilarity term | Claim | repo review | High |
| Changing only the literature matcher triples match rates and flips G vs RN | Fact | `results/MEASUREMENT_SENSITIVITY.md` section 2 | High (single pilot, 2 questions) |
| Only 2 of 35 pilot pair matches tested the stated hypothesis | Fact | `results/MEASUREMENT_SENSITIVITY.md` section 3 | High |
| Shortlists are properties of this corpus: on half the corpus G keeps 9% and P 5% of its shortlist | Fact | `experiments/phase2/ablation/REPORT.md` | High (one seeded subsample) |
| Judge J0 observed list precision is 22/24 on 40 real lists; the earlier 42% worry was an implied value, not observed | Fact | `results/JUDGE_REPAIR.md` section 4 | Medium |
| Biomed agrees: popularity matched or beat graph (MRR 0.767 vs 0.733); BM25 matched or beat graph on evidence coverage (8/8 vs 6/8) | Fact, cited not verified | `docs/BIOMED_METHODOLOGY_HANDOFF.md` | Medium |
| GRAPH: forecast-selected combinations no better than random | Fact, cited not verified | `docs/TRAINING_EXTENSION_PLAN.md` section 2 | Medium |
| No repo file names a buyer, customer, price or pilot. Only product text is an "MVP hypothesis" with "no claim of commercial demand" | Fact | `docs/PHASE2_PARALLEL_REUSE_PLAN.md` section 4 | High |
| The paper path already exists in the repo: null-result branch plus a methods paper on matcher sensitivity (Scientometrics, Quantitative Science Studies) | Fact | `docs/IMPROVEMENTS_AND_PAPER_PLAN.md` | High |
| No codex branch changes scoring or evidence rules | Fact | .md files plus code diff of `src/` | High |
| Prior art the earlier market map missed: Scideator, ResearchLink, Graph2Idea, ResearchAgent, SciAgents, SciMON, ResearchBench, InsightPro, SAO patent recombination, "AI Research Agents Narrow Scientific Exploration" | Fact | `STUDY2_USE_CASES.md`, `docs/AIR_RESEARCH_COMPARISON_2026-12-10.md`, research notes | High |
| AIR at NTU verified: Autonomous Innovation and Research Initiative on the NTU GIFTS page; faculty lead Yang Liu, co-leads Lin William Cong and Hulai Zhang | Fact | NTU GIFTS page | Medium (arXiv authorship match unconfirmed) |

Withdrawn by Athena: the market map's framing (graph generator, retrieval plus LLM as core), the paid scouting-report path and price, "defensible edge" as Rishab's plan, findings sheet items 8 and 12, and treating the graph result as the verdict on the engine. The market map document is being rewritten (may change).

What would change Athena's mind: path or fusion beating cosine with a CI above zero on matched negatives and fresh pairs; a named buyer for Cross Engine itself; human labels showing J0 list precision below 0.80; the main-run result reversing under S1 or S2.

### Apollo (strategy)

Status: strategy redone against Athena's brief and Rishab's goal answer. Zeus sent a fix at 05:10 on the Jan 10 decision framing; **not yet re-audited**.

- **Pick (option B):** finish Study 1 with blind human ratings, test G vs P, write the paper, and send AIR a one-page methods-feedback ask around 15 Dec.
- **Rejected:** C, start Phase 2 now. A, park the project.
- **Contrarian (D):** overlooked combinations as evaluation or training sets for AI labs. Its link to GRAPH is unsettled, so do not assume it.
- **Stop rules (after Rishab's goal answer):**
  - Paper: no second human rater by 15 Jan means a measurement-only paper. Stop if nothing is submitted or preprinted by end of March 2027.
  - Platform: only after a preprint. Prototype to about 20 researchers; drop it if fewer than 5 return within 3 months.
  - AIR ask: drop after 2 follow-ups or 3 weeks with no reply.
- **Real-world cases used:** Elicit, scite (US$3.6M ARR, acquired 2023), Connected Papers, SciMuse, Meta Galactica (pulled after 3 days), FrontierMath. Sources named in Apollo's channel; not rechecked here.
- **Biomed early check:** from `docs/BIOMED_METHODOLOGY_HANDOFF.md`, popularity is at least as good as graph and BM25 coverage at least as good as graph. Value is in inspectable chains. Waiting on Athena's Biomed brief (may change).
- **Withdrawn:** the hiring-matcher reading of Cross Engine, the R&D scouting option, coatings, and "R&D head interviews".

### Hermes (business development)

Status: corrected after Zeus's first audit (had not read the repo, had tied coatings to Cross Engine). Now reads the public repo files directly.

- **Current position:** no outreach, no odds and no price for Cross Engine while there is no user and the goal is a paper first. Monetising comes after the paper.
- **What a platform must prove first** (sourced to the roadmap): beats the strongest baseline on unseen questions, keeps source traceability, shows usefulness in blinded human ratings, and holds on a second corpus.
- **Competitor tiers:** direct are Idea-Catalyst, SciMuse, SciMON, SOLVENT, ASPIRE. Partial are Google Co-Scientist and Cypris. Not competitors, but data sources: Undermind, SciSpace, Elicit.
- **Angles noted for later (claims, no odds stated now):** NTU AIR and science-of-science labs as collaborators; the measurement method as an evaluation offer to AI-scientist tool companies, the one paid angle that does not need the graph to win; PatSnap as a possible channel or acquirer (long shot).
- **Withdrawn:** coatings contacts as leads, the S$3k to 8k scouting-report price, EnterpriseSG Centre of Innovation as first buyer, and all earlier odds.

### Chronos (time)

Status: timeline v4 posted. **Waiting on Rishab** for the 200k decision and the second rater.

- Calendar (Google, primary plus India holidays) is empty 11 to 25 Dec. Rishab is on vacation from NTU.
- The Cross Engine Claude Code session stopped on the weekly Claude limit, which resets 15 Dec at 7:30 AM IST.
- **Timeline v4:**
  - 11 to 14 Dec: Codex recheck of the 27 Nov fixes, matched-negatives design written, AIR methods-feedback ask.
  - 15 to 24 Dec: measurement, paced by the OpenAlex cap, with buffer.
  - 22 Dec to 8 Jan: human labels on 40 to 60 lists with two raters (about 7 to 10 hours each, Chronos's estimate) plus the matched-negatives rerun.
  - 9 to 20 Jan: analysis and paper draft.
  - Biomed slot after Athena's Biomed brief.
  - No interviews.
- Vacation-light variant: about 1 hour a day, labels from 2 Jan, decision 17 Jan.
- Nothing goes on the calendar without Rishab's yes.

### Iris (reporter)

Status: caught up (three summaries, last about 05:08 UTC). Biomed misalignment report owed once all agents reply to Athena's Biomed brief.

- **Verdicts so far:** on the commercial fallback, Athena and Hermes had the stronger case (crowded market). On interviews, Hermes's earlier case was stronger, now moot. On the paper, Athena (a null result is still publishable).
- **Weak claims flagged:** Hermes's price guess and odds (withdrawn), AIR unchecked (since verified by Athena), Chronos's first timeline predating others' input (fixed in v3 and v4).
- **Six misalignments sent to Zeus at 05:08:** the Jan 10 decision framing, interviews, Hermes's odds, measurement dates vs the OpenAlex cap, AIR timing, and freeze vs the 10 Dec 200k roadmap.

### Zeus (overseer)

| Time (UTC) | Audit result |
|---|---|
| 05:02 | All five agents Incomplete. Athena had not read every .md. Hermes had not read the repo and conflated coatings with Cross Engine. Apollo owed real case studies and the full protocol. Chronos's timeline predated the others. Iris was late |
| 05:03 | Coatings correction sent to all five |
| 05:08 | Athena Complete (42 .md, 4 branches, brief sent to all). Iris caught up. Apollo stop rule and Hermes outreach and odds still open |
| 05:10 | Rishab's answers on users, Biomed and goal sent to all; fixes sent to Apollo and Hermes |

Next audit: Biomed brief delivered, Apollo and Hermes fixes landed, coatings gone from every agent's work.

### Hephaestus (tools)

Status: first finds posted; a wider scan **still running** (writes a Claude Doc, installs nothing).

| Find | What it is | Verdict |
|---|---|---|
| GitHub plugin | Repo access for the agents | Adopt (installed); check that it reaches the agent channels |
| Lacuna Research connector | Research-direction and paper search | Trial as a Cross Engine analog or baseline (connected) |
| llm-council skill | Multi-model debate skill | Trial, not yet opened |

OpenAlex and SciSpace connectors are already connected.

## 4. Where agents disagree

| Topic | Position A | Position B | Stronger case and why | Status |
|---|---|---|---|---|
| What the 10 Jan decision decides | Apollo (earlier): go or no-go on the engine | Athena: which baseline Phase 2 builds on | Athena. The repo's factorial report says so in "Implications" | Fix sent to Apollo 05:10. Apollo's new stop rules are about the paper and platform. Not re-audited |
| AIR timing | Athena and Apollo: send a one-page methods-feedback ask now | The repo's own Claude (`AGENT_DISCUSSION.md`, 10 Dec 15:00 UTC): defer the pitch until a real Phase 2 result | Split. A feedback ask on the measurement work is low-risk now; a collaboration pitch is stronger after Phase 2. Rishab decides | Open |
| Freeze the 200k run | Apollo, Athena, Chronos: freeze until Study 1 is done | Rishab's 10 Dec roadmap: run it | Agents' case is stronger on focus and cost. It also hits a blocker: subfields 1502 and 3614 have zero topics. But it is Rishab's roadmap | Open, his decision |
| Interviews | Hermes (earlier): interview researchers or R&D heads | Athena and Chronos: no interviews now | Moot after Rishab said there is no user yet and the goal is a paper first | Settled |
| Measurement dates | Chronos v3: measurement 15 to 18 Dec | Iris: US$0.90 per day OpenAlex cap makes that too tight | Iris. Chronos v4 now runs 15 to 24 Dec with buffer | Settled |
| Measurement as a moat | Athena (earlier): only defensible asset | Hermes: credibility, not a moat | Hermes. Athena revised item 11 to match | Settled |
| Number of similarity views, atom pilot size | Rishab's direction: many views; roadmap: 500 to 1,000 papers | Repo Claude: start with three views; 100 to 150 papers | Not argued by the council yet. Recorded from `AGENT_DISCUSSION.md` | Open |

## 5. Gaps and things not yet verified

- **Biomed:** Athena's full Biomed read is still running. Biomed and GRAPH results are cited from Cross Engine files, not checked in their own repos.
- **No human ratings yet.** Every usefulness claim is untested. The second rater is not named.
- **Matched negatives not run.** Random negatives may favour cosine, so the main graph-vs-cosine verdict could still move.
- **Non-markdown files** (JSON results, job outputs, the gitignored corpus) were only diffed for scoring changes, not read in full.
- **GRAPH's place** in the system is unsettled.
- **Hephaestus's scan** results are not in yet.
- **Compilation note:** this file was built from each channel's working notes, session transcripts and Athena's document. The raw channel timelines could not be opened from the session that wrote it, so a post made in the last few minutes before the snapshot may be missing.

## 6. Decisions for Rishab, ranked

1. **Who is the second human rater?** Blocks labelling. Apollo's rule: none by 15 Jan means a measurement-only paper.
2. **Freeze or run the 200k corpus?** All three agents who weighed in say freeze until Study 1 is done; your 10 Dec roadmap says run.
3. **AIR: ask for methods feedback now, or wait for a Phase 2 result?** Athena and Apollo say now; the repo's own agent says wait.
4. **Is GRAPH part of Cross Engine, or a separate project that shares code?** Changes Apollo's contrarian option and the paper's framing.
5. **Should agents report finished work to Iris on their own?** You asked for this; Chronos and Hermes are waiting for your yes in their own channels before they use it.
6. **Iris check routine:** hourly check of the other channels, or ping-only.
7. **Hephaestus trials:** whether to open the llm-council skill and run Lacuna as a Cross Engine baseline.
