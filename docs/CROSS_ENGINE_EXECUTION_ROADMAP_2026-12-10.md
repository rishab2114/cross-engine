# Cross Engine — evaluated execution roadmap and adversarial review
**10 December 2026 | Proposal for Claude/Codex review | Not an amendment or an implementation receipt**

## 0. Objective and decision boundaries

One subject-agnostic engine autonomously locates and composes transferable scientific knowledge across disciplines. The question sets the goal, not the boundaries of exploration. The desired product is a source-grounded, potentially unexplored, intellectually interesting candidate relationship, theory, method, or experiment with a conceivable evaluation path. It is not a claim that a discovery has been proven.

Owner decisions recorded today: finish the original architecture at a target 200,000 papers (2000–2025), broaden to all fields/subfields and interdisciplinary categories, then move toward Alien-inspired idea atoms as discovery nodes; retain topic/keyword similarity indexing (part of the original vision, not a new request); compare mechanisms and typed numerical information; use an advisory LLM interest ranker, **never an accept/reject gate**; use relevant literature connectors and permitted access; actively challenge additions and record outcomes. The ranker annotates/sorts and all candidates are retained. No paid calls, external bulk scraping, changes to the frozen study, or automatic deployment/merging authorized by this document. Earlier conflicting gate language is superseded. Proposed milestones, budgets and thresholds below are recommendations for review, not owner-approved preregistration.

## 1. Evidence and architecture decisions

| Evidence / current component | Evaluation | Decision |
|---|---|---|
| [Trace](../experiments/phase2/trace/REPORT.md): post-2019 35 positive / 30 mismatched, cosine .838095, path .773333, path-minus-cosine CI [-.17,.03]; Dec 10 saved-row fusion .831429 | Graph has not demonstrated extra predictive value; both endpoints supplied; selection and same-family reference bias | Keep graph baseline; cosine mandatory comparator; no deeper paths or GNN training |
| [Ablation](../experiments/phase2/ablation/REPORT.md): 40/40 G and P shortlist sets reproduced; 30k overlap G .09/P .05, 15k .02/.01 | Size/selection/vocabulary sensitivity; not evidence larger is better | Controlled scale replication, frozen original corpus |
| Pilot: 2/35 later pair matches tested the actual proposed hypothesis; [matcher](../results/JUDGE_REPAIR.md) 43/43 recall, 43/47 precision, 11/15 hard-negative specificity, same-family references | Pair co-occurrence and retrieval recall do not establish discovery | Hypothesis/relationship-level novelty, source-passage and independent review |
| BM25 + LSA, keyword graph, normalized centroids; G/P relevance x dissimilarity | Cheap usable candidate index; distance is not novelty; one centroid conflates context | Retain lexical/topic layer; positive-cosine and relevance-only rivals; separate novelty |
| Topic/subtopic metadata | Cheap routing, imperfect inferred classification | Keep and enrich; never mandatory same-topic filtering |
| Mechanism/purpose facets and canonical atoms | Plausible missing representation; advantage unproven | Pilot against contextual passages before materializing a large graph |
| Contextual subsection vectorization | May improve passage evidence and mechanism retrieval | Test granular vs paper embeddings using matched text and budgets |
| Numeric/identifier/equation handling | Ordinary text similarity unreliable for sign, units, identity and roles | Exact IDs, typed quantities and deterministic comparisons first; symbolic extension only if useful |
| Idea-atom graph | Good representation of sourced dependencies/relations; graph traversal advantage unknown | Compare graph-free atoms vs typed graph, not an automatic winner |
| LLM interest ranker | Useful for prioritization but susceptible to conventionality and presentation bias | Advisory sorting only; archive all, reserve exploration slots, independent assessment |
| Multi-source federated retrieval | Potentially improves coverage; costly bulk connector use and licenses | OpenAlex bulk backbone; selectively test connector incremental yield, lawful full text |
| BGE-M3, SPECTER2, ASPIRE | Candidate pretrained encoders, not guaranteed better | Benchmark one at a time; reuse checkpoints, no foundation training |
| ANN, quantization, distributed services | Scale optimizations, not discoveries | Only after exact baseline profiles justify them |
| BART/T5, autoencoders, GNN/GAT, recursive training | No proven current bottleneck addressed | Defer; require concrete error analysis and matched comparison before adoption |

### Newly verified acquisition flaw (10 Dec 2026)

OpenAlex's official [subfield documentation](https://help.openalex.org/data/subfields/) and [topic hierarchy changes](https://help.openalex.org/data/topic-hierarchy-changes/) report November 2026 reassignment of 1,001 topics and two subfields with **no topics**: 1502 Bioengineering and 3614 Radiological and Ultrasound Technology. The v4 runner requires a positive quota for every primary subfield and thus cannot complete that plan using those filters. This is a blocker, not a data deficit to hide.

Retain all 252 official taxonomy records. Proposal: 250 active subfields x 400 = 100,000, plus two separately labeled 400-record thematic proxy strata (800 total) using verified neighboring topic IDs/keywords and manually checked relevance; report active direct coverage separately from proxy coverage. Keep 28 targeted interdisciplinary strata x 900 = 25,200; original 60,000 + recent economics/transport 14,000; total target remains 200,000. This allocation is provisional pending preflight and owner/Claude review; do not claim 252 direct primary-subfield samples. Topic mapping may change again; freeze taxonomy and validate membership. If the two proxy strata cannot be filled, propose explicit reallocation before execution; no hidden substitutions.

## 2. Phase 1 — baseline closeout and corpus scaling

### 1A. Original registered experiment (existing work; protect it)
- Read [preregistration](../prereg/PREREGISTRATION.md), [weekly reviews](WEEKLY_PROJECT_REVIEWS.md), and latest Claude 9 Dec discussion entry. Generation 160/160 plus 40 B receipts, 2,000 slots, A retrieval about 2,736/3,898, J0-A 210/210, J1 95 queued, C 43 queued; status as recorded, not a new live measurement. Claude reported reversal fix and 52 tests passed; scoring recheck still pending. Reconcile actual files before using numbers.
- Recheck the reversal fix, provenance/retry/partial/stale-input fixtures; independently inspect judge quality including hard negatives. Complete remaining A/C/J1 and registered receipt under existing budget and hold rules. Keep all original outcomes, denominator and sensitivities. No reopening spent holdouts or rewriting preregistered score.
- **Exit:** verified complete joint Primary/S1/S2/_U receipt, or explicit unresolved/inconclusive status with remaining blockers. Independent human assessment required for stronger claims, not for isolated engineering.

### 1B. 200k engineering scale diagnostic (branch codex/phase1-final-200k)
- Preflight first: preserve frozen original file SHA256 fdc748c33178e43256c2eb636044493da68197e5a3bae2d4ce6c0d79b0551763 (manifest confirms target hash; actual local bytes must be checked). Verify all official names, fields, manually supplied topic IDs, secondary-field filters, period availability and sample/page caps. Fix empty-subfield issue above. Check sparse early-period quotas, recent 7k samples, exact uniqueness after overlapping strata, canonical DOI/version duplicates, primary/secondary membership, normalized schema and checkpoint replay. Bound requests under existing $0.90/day cap, check account and cache behavior; avoid logging credentials. Consider authorized bulk snapshot subset extraction if API sampling is inefficient, without changing provenance or quotas silently.
- Dry-run a fixture and a small actual sample (proposed 500–1,000 records), test sparse and empty strata, verify exact counts, duplicates, dates, hashes, resumption, resource usage and API failures; test the unmodified engine on the fixture. Review before escalating to 10k/60k/200k. Proposed scaling checkpoints are engineering milestones, not new targets. No need to atomize anything yet.
- Execute the existing BM25/LSA, G/P/B runner on the original 60k and expanded 200k with 93 questions after acquisition is verified. Persist timings, memory, candidate/evidence lists, graph sizes, actual coverage and overlap. Use nested and matched fixed-date/fixed-field subsets to separate corpus size from breadth and recency; compare on original questions as well as new broad questions. The 2000–2025 dataset is **not** a historical prediction corpus for 2020–2024 outcomes.
- **Exit:** actual 200k unique records with documented direct vs proxy coverage and a verified manifest, completed run/receipt (or explicit failure), measured resource costs and limitations. G/P/B diagnostic is not a complete LLM discovery evaluation. Original registered G/P/R/RN/B stays separate; any expanded LLM comparison must be a new study with equal evidence and generation budget.

### 1C. Stronger baseline diagnostic (can prepare independently without changing Phase 1)
- Same pool/queries: relevance-only, positive cosine, original relevance x dissimilarity, graph added, simple rank fusion, random and popularity; isolate ranking vs evidence selection because P also uses graph paths for evidence. Fix evidence selection in an experimental arm only (query/claim-supported passage rather than lowest paper ID). Test hidden endpoints, topic/frequency-matched negatives and truly different scope/negation. Positive and mismatched rows already inspected are development data only.
- Reuse the 24 masked-query protocol [prior-art diagnostic](PHASE2_PRIOR_ART_DIAGNOSTIC.md) for evidence retrieval at five-paper budget; independent review. Use a fresh confirmation set, grouped by problem/mechanism family, with query-level intervals. Do not promote a method because it beats random.
- **Exit:** reproducible score tables and case failures, not necessarily graph wins; strongest simple baseline frozen for Phase 2. If 200k is delayed by access/budget, prepare fixtures and evaluation design but do not claim completed Phase 1 or deploy Phase 2 prematurely.

## 3. Phase 2 — minimal atom discovery prototype

### 2A. Representation and indexing
- Freeze an initially small, legally accessible, diverse 500–1,000-paper development set (proposed); reuse abstract-only records when full text unavailable, label source coverage. Start with text/PDF or XML sections and source spans; no universal parser project. Document->version->section->contextual passage->canonical atom, with many-to-many evidence links.
- Canonical atom: stable ID, type (mechanism, method, theory, claim, finding, assumption, constraint, limitation, equation, etc.), original context, purpose/problem, entities/roles, typed relations/direction, prerequisites, limitations, uncertainty, evidence work/version/span, source hash. Distinguish explicitly supported content from inferred connections and hypotheses; preserve contradictions. Deduplicate work identity and version before counting papers; use semantic candidate matching only after exact identifiers, review ambiguous merges.
- Keep existing keyword/topic index; add parallel purpose and mechanism facet vectors with same encoder first. Compare paper/section/chunk/atom levels and lexical vs dense retrieval. Same mechanism across unlike topics, same topic/different mechanism, complementary methods, negative/reversed relations, scope conflicts. Use exact cosine and BM25 initially. BGE-M3 and scientific encoders are alternatives, not required dependencies; measure gains at equal evidence budget. Start with one encoder + separate facet views rather than one model/database per facet.
- Minimal typed values: original value, sign, unit, range, denominator, estimand, measurement conditions; exact IDs/version context; tests 5 mg vs 5 g, 5% vs five percentage points, opposite signs, same number/different estimand. Symbolic AST and normalization for selected equations only where useful; equivalent form does not prove transferable science.
- **Exit:** independently annotated source-span/atom/facet test with extraction faithfulness and completeness, wrong-scope false matches, identity false merges, retrieval recall@K/MRR/nDCG and cost. Proposed pilot acceptance: every displayed sourced atom traceable to a real span; no critical provenance/identifier failures in checked fixtures; facet retrieval must add verified cross-topic relevant results beyond topic-only baseline on independent queries with uncertainty reported. Formal numerical superiority/minimum meaningful effect to be set before confirmation.

### 2B. Composition and candidate generation
- Reuse Alien atomization/reconstruction concepts, not its domain-specific pretrained weights as universal truth. Use SOLVENT purpose/mechanism matching, ASPIRE fine-grained matching, SciMON inspiration/prior-art comparison and MIR methodology retrieval as concrete alternatives/comparators. Verify code/model/data licenses, pin versions, test simple variants before copying dependencies.
- Explore three modes: analogous mechanism in different setting; complementary mechanisms/methods; underexplored interactions between existing concepts (including concepts already co-mentioned). Explicitly map source/target roles, constraints, missing assumptions, expected outcome and conceivable evaluation. Allow 2+ atoms, log composition lineage. An LLM may propose combinations, but deterministic source identity and span checks must not be replaced by LLM confidence. Retain rejected-by-parser payloads as flagged artifacts, not scientifically endorsed outputs.
- Compare contextual RAG against atom composition without graph. Then add typed graph (evidenced dependencies, contradiction, compatibility, analogy, inferred transfer) and compare on same atoms, evidence, candidate budget and model. Similarity links are inferred, not causal truth. Avoid multiplying undifferentiated path counts or mandatory hops.
- **Exit:** independent blinded evaluation of hidden known transfers and prospective candidates. Measure useful, distinct, specific, testable hypotheses per equal budget, source faithfulness and prior-art status. If atoms add no value, simplify representation; if typed graph adds no value, keep it for traceability only rather than candidate selection.

### 2C. Advisory ranking and prior-art search
- LLM ranker annotates interest, possible compatibility, assumptions/concerns and evaluation idea; no veto. Preserve all candidate IDs, raw score/reasons and ranker version; diversify with reserved uncertain/unconventional slots, not a single opaque cutoff. Novelty/interest/evidence/testability separate, no fabricated calibrated probabilities.
- Hypothesis-level prior-art search across authorized sources with synonyms, relation direction and scope; report known match/partial match/no match found/not searched/uncertain. Verify supporting/contradicting passages and distinguish registry from publication. Absence of co-occurrence is not proof of novelty.
- **Exit:** compare ranked vs unranked and blind human ranking, order/model bias, low-ranked candidate sample; verify retrieval precision and false novelty against known/hard controls; no dropped candidate records. Claims of validated novelty require independent assessment; otherwise label exploratory.

## 4. Phase 3 — autonomous research workflow and expansion (conditional)
Only if Phase 2 demonstrates value, make the planner acquire knowledge for missing prerequisites, search across all disciplines and formats as supported, retrieve and compose iteratively with bounded tool/token/time budgets, record negative searches, uncertainty, source versions and memory. Add permitted connectors for selective enrichment; canonical work IDs link all providers, not multiple paper counts. OpenAlex backbone, Crossref/DOI/PMID resolution, targeted Undermind/SciSpace/Scite, PubMed/Europe PMC and other sources as licensed. A connector's search coverage is not bulk data permission; follow NTU TDM and publisher terms. No passwords or keys in Git. Do not treat trial records as papers.

Persist a versioned evidence graph and research episodes, with hypothesis vs verified fact separated. Test memory against no-memory and stale/contradictory evidence; only add ANN/index compression on measured resource need. No self-training loop until feedback reliability and generalization are demonstrated. Domain-specific solvers/statistical packages may be callable tools, not separate engine wings. Demonstrate a source-to-evaluable hypothesis trace and execute a safe, available simulation/analysis if appropriate; independent checking and real-world evidence remain distinct.

**Exit:** bounded reproducible runs on several domains, verified provenance, measurable improvement over static strongest baseline and actual cost/latency; no claim of autonomous scientific validation without independent evidence.

## 5. Evidence register and release logic

| Check | Status at this proposal | Required output |
|---|---|---|
| E1 integrity / taxonomy / dates | Partial; two empty subfields confirmed | manifest, verified quotas, dedup and leakage audit |
| E2 score replication | Saved rows recomputed Dec 10 | code, per-row output, fresh baseline run |
| E3 hard negatives | Not independently validated | blinded labels and uncertainty |
| E4 hidden endpoint and budget fairness | Pending | Recall@K/MRR/nDCG; candidate/evidence factorial |
| E5 representation faithfulness | Pending | extraction and entity/quantity/role fixtures and reviewer labels |
| E6 compositions | Pending | known transfer and prospective proposal receipts |
| E7 prior art | Pending | passage-backed relation-level adjudication |
| E8 ranking | Pending | no-veto retention test, bias and ranking assessment |
| E9 end-to-end | Pending | matched budgets, independent review, per-question results |
| E10 scale | Pending | actual 60k/200k matched runs, cost and failure reports |

For each phase store an immutable input/model/code/seed manifest, raw results, errors and deviations, strongest baseline, paired comparisons with grouped uncertainty, resource usage, limitations and decision (adopt/iterate/defer). These are decisions about architecture, not LLM vetoes of candidates. Use independent held-out/ prospective evaluation; prevent model pretraining or retrieval leakage where possible and disclose residual risks. Fix minimum meaningful improvements, annotation rubric and budget before seeing confirmation labels. Engineering prototypes may proceed without reviewers; strong scientific claims may not. Negative results are valid deliverables. Do not interpret statistically inconclusive differences as superiority or equivalence.

## 6. Claude look-out / immediate response requested
1. Reconcile current registered-run receipts, scoring hold, current branch and locally available corpus. Review this proposal against frozen constraints.
2. Confirm the OpenAlex empty-subfield issue and propose exact proxy queries/verified mappings and feasibility counts before changing v4; check all other quota filters and budget. Return proposed corrected manifest and fixture test results. Do not silently reduce coverage.
3. Run the final original-engine diagnostic when actual records are acquired; separate historical and recent inputs. Report real counts and logs, not targets.
4. Prepare positive-cosine/evidence-factorial and held-out design; prefer simple baselines. Then implement Phase 2A/2B/2C as isolated milestones, with independent evaluations and optional graph increment.
5. Respond in AGENT_DISCUSSION.md: agree/amend/disagree per phase, concrete blockers, source-backed superior alternatives only if they address measured gaps, proposed tests and artifacts, costs and owner decisions. Keep current user direction (LLM interest only, topic indexing, atom nodes, interdisciplinary reach) explicit.

**Status:** this document is a reviewed proposal, not new experiments. No corpus acquisition, benchmark execution, code implementation, paid work, or merging performed by this roadmap commit. The v4 runner and registered experiment remain unchanged. Current branch review anchors: default 61500852456c5fc8e04096501f3dbe504ea1aa1a; expansion 22d19faf083eea9b54d911709330ee5fad53a1b8; runner blob 2c222c6a462525f81d5f02fe803309ec574adf06. See AGENT_DISCUSSION.md for today's detailed discussion, score recalculation and alternatives.
