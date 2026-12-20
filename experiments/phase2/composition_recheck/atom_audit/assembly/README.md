# M1 contextual assembly | 20 December 2026, 23:37 SGT

Development only. Original inputs, registered studies and Claude's work remain untouched. No paid inference or expansion of the 100-paper research pool. External datasets are separate benchmarks. See [reproduction](RUN.md).

## What the engine does

[atoms.py](atoms.py) reads the frozen propositions, verifies offsets and versions and preserves every alternative. It joins earlier Alien-inspired conceptual clusters by UID. Syntactic role hints, scientific predicate arguments, open predicate triples, speaker review flags, modal and negative cues and candidate conditions remain separate. No universal predicate vocabulary is required to extract a triple. The sentence's open triples are shared context, so they must not automatically be attributed to every focus predicate. Character offsets are half-open.

[Inventory](inventory.json) covers 860 occurrences in 607 sentences across 100 abstracts. 669 have a prior cluster. The learned extractor produces 429 candidate triples. A separate exact phrase join finds 54 possible bridges, 41 across works. Neither count measures correctness.

[UID review index](review_index.json) lists overlapping hypotheses. Primary labels use the following priority to provide one count per previously unresolved predicate.

|Review question|Count|
|---|---:|
|Possibly missed relationship|34|
|Additional context needed|160|
|Research objective|60|
|Literature summary|16|
|Check whether speculation has support|15|
|Possibly no actionable mechanism|111|
|Unexplained construction or other unhandled case|347|

These are heuristic assignments. A hedge alone cannot establish lack of evidence. The last category is a residual, so unfamiliar grammar has yet to be demonstrated. The blinded packet generator omits these assignments. Have independent readers identify the predicate's role, mark exact supporting spans and record missing context or contradictory evidence. Use the existing two-reader interface review separately for endpoint accuracy. No independent in-domain labels were available.

## A. Extraction

[100-document archive and pilot](comparison.json) and [new paired results](full.json). Same previously inspected SciERC split, 533 directed USED-FOR relations. Exact endpoints and direction. Relation F1 was .305 for the cue rule and .328 for the sparse classifier on PL-Marker mentions. The archived packed PL-Marker head reached .535. The lightweight DyGIE++ inference port reproduced .478 (222 correct of 396 predictions). This port processes individual sentences and does not run full coreference propagation. GLiNER2's archived .290 F1 is for exact typed entities only.

Combining DyGIE++ and the sparse classifier on PL-Marker spans by union yielded 259/546 correct, F1 .480. Requiring agreement raised precision to .700 but recalled only 98/533. Keep both alternatives available. The union adds 37 true and 113 false links to DyGIE++. No demonstrated improvement over the archived packed head.

A separate CPU pilot compared the packed head, DyGIE++, PURE approximate relation head on PL-Marker mentions, constrained Qwen and voting on the first eligible sentence per paper. Only three documents were common to these runs, with three gold links. Partial runs were stopped for runtime. These pilot scores cannot rank models. The full equal-budget PURE, generative, combined and GLiNER2 relation comparison remains outstanding.

## B. Context

[SciREX development results](results.json). 66 documents, 251 distinct Method, Task, Material, Metric tuples. Scores are excluded. The assembler uses annotated mention types and coreference identity to study co-occurrence with idealized inputs. It keeps one narrowest witness per tuple per work and never treats a co-occurrence as evidence of a measured score.

|Window|Correct / proposed|Recall|
|---|---:|---:|
|Sentence|0 / 1|0%|
|Adjacent sentences|7 / 16|2.8%|
|Five-sentence blocks|4 / 22|1.6%|
|Section|33 / 92|13.1%|
|Document|63 / 260|25.1%|

Blocks are a proxy because the release lacks true paragraph boundaries. Sections are the supplied spans. All references remain in recall, including those with missing table mentions. 63 is the ceiling of this specific join. Omitted tables, unmatched mentions and type mismatches require separate analysis. Context can also create false combinations.

## C. Qualified assertions, argument roles and open extraction

[SciClaim](qualifiers.json) and [argument results](arguments.json). Train only on 238 positive PubMed examples and evaluate on 100 held-out PubMed records. A four-pass independent BIO perceptron per category predicts spans. Nearest-association attachment is deliberately simple. Association F1 .667, epistemic .606, evidence .692, magnitude .626, qualifier .081. Exact modifier attachment F1 .269 vs .890 with reference spans. A five-pass argument classifier links factor spans as arg0 or arg1 to an open predicate. Role F1 .263 vs .650 with reference spans. Full arg0–predicate–arg1 F1 .155 (19/114 recovered) vs .450 with reference spans. Coordinated arguments use a Cartesian product on both sides, which can introduce spurious combinations. This is a scientific role and open extraction baseline. Generic SRL, argumentation structure, verified premise support, quantified unit alignment, coreference accuracy and independent attribution accuracy remain open.

## D. Transfer and end-to-end behavior

The planned hidden-method experiment failed as a discriminator. Zero of 251 target method IDs occurred in assembled candidates from the other 65 papers. Every method ranking scored zero. The engine cannot invent unseen IDs by reordering a fixed list.

**Exploratory follow-up after seeing that result.** Hide task instead, supplying the other three canonical names. Group equal queries within work. Rank tasks from other works by sum of each work's best exact role overlap. Break ties by distinct work count then name. Availability 168/251. Full-document recall at five was 144/251 vs 43 for popularity, 78 for material only and 139 for metric only. The difference against metric only is 2.0 percentage points. A descriptive paired bootstrap over 66 query works (2,000 resamples, seed 73) gave +0.45 to +4.33 points. Shared training folds, post-hoc controls and canonical name leakage preclude confirmation. This measures hidden-label recovery. No independent originality, experimental feasibility or discovery quality evaluation was performed.

[Integration receipts](routes.json). All 100 SciERC abstracts use DyGIE++ and PL-Marker spans with the sparse head. Three also have a separate packed-head/PURE integration. SciClaim modifiers are sentence-local. SciREX-style assembly formed 796 candidate tuples, only 40 with an explicit predicted method–task link. [integrate.py](integrate.py) searches 82,255 released Alien atom assignments using at least two shared tokens and length normalization. It retains idea index, hash, cluster and donor paper. 500 of 546 links received speculative transfer templates. Only 175 of those resources were typed Method. A pilot misread Japanese text as a method, so a non-method now retains its role and has no presumed comparator. No claim of verified mechanism transfer. Released conceptualizations were reused. New Alien blog generation, extraction and refinement were not run on the economics abstracts. Alien retrieval was kept outside the recovery scores since it could include later or overlapping papers.

## Decision

Prioritize qualification boundaries and argument attachment before adding more hypotheses. Inspect the 197 false full-document tuples and recover table evidence. A new confirmation benchmark needs methods actually present in the donor pool and a separate open-generation task for genuinely unseen mechanisms. Retain uncommon candidates and every failed alternative.
