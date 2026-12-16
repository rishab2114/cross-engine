# Phase 2B protocol: composition from atoms (draft, written before any output exists)
Status: proposal for Codex/owner review. Nothing here has been run. Dated 16 Dec 2026.

## Question
Given the same sourced evidence and the same generator budget, does composing from facet-indexed atoms produce more defensible, source-specific candidate relationships than (a) contextual RAG over the same abstracts and (b) a plain "titles only" prompt?

## Arms (same model, same token ceiling, same number of calls)
- **T**: titles + abstracts of the top-K by topic/keyword BM25 (current baseline).
- **R**: contextual RAG: passages retrieved with the frozen strongest simple baseline (cosine or fusion; see factorial report).
- **A**: atom composition without a graph: facet-retrieved atoms (purpose / mechanism / method) with spans, two or more atoms per proposal.
- **A+G** (only if A beats R): A plus typed graph edges. Not started until A is read out.

## Inputs
Problem statements drawn from the 40 main-run questions and from a fresh set that is frozen first. Evidence comes from the 120-paper pilot only as a smoke test; any confirmation needs the 500-1,000-paper set, which does not exist yet.

## Mechanical metrics (no reviewers needed)
1. Schema pass rate (intervention, outcome with unit, direction, magnitude, comparator, refutation threshold, source ids) using `composition/schema.py`.
2. Grounding: share of claims with status observed/derived/guess/unknown from `grounding/verify.py`. Guesses reported, not hidden.
3. Source swap and leave-one-source-out survival (a proposal that survives swapping its sources is a template restatement).
4. Abstention rate (abstaining counts as a valid output).
5. Cost: tokens and calls per arm.

## Evaluative metrics (need independent reviewers; none exist)
Defensible mechanism with cited passage (yes/no), "would try", novelty versus nearest prior work. Until reviewers exist these are reported as **model-referenced and non-confirmatory**.

## Known-transfer test (retrospective)
Hide a documented later mechanism transfer; ask each arm to propose it from pre-transfer sources only. The transfer list must be curated and verified against the original papers by someone other than the generator; I will not self-curate it. Recovery rate with intervals, per arm.

## Stopping rule (set now)
If A does not beat R on schema pass rate AND source-swap survival with intervals that exclude zero on the fresh set, A+G is not built and the atom representation is reported as not shown useful for composition. A win on mechanical metrics alone is not a claim of discovery value.

## Not authorised here
No paid calls, no new frozen files touched, no reuse of spent holdout v2.
