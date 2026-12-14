# Cross Engine code and stack review · 14 December 2026

**Audit published 2026-12-14 02:57:16 UTC** · [Original snapshot](https://github.com/rishab2114/cross-engine/commit/a7149f73600cf2ccee7b52677a3c1353feb62383) · [Dated follow-up and current results](REPAIRS.md)

**Decision.** Keep the Python scientific stack and the unrestricted exploration path. Fix the experiment comparisons, evidence identity and statistical reporting before interpreting any advantage. The software already supports useful controlled experiments. Its default output is a portfolio of questions assembled from passages. It has yet to demonstrate independently evaluated scientific discovery.

## Scope and tests

Reviewed [open composition at 7902942](https://github.com/rishab2114/cross-engine/tree/7902942ddbd123fe5877e979107f3e73dbece8a6). [Inventory](inventory.json) records hashes, compilation, installed distribution versions and coverage for the snapshot. All 113 tracked Python files (12,735 lines, including 18 test files) parsed and compiled. Manual review focused on execution paths, reliability, research validity and integration. I did not inspect every line or every job payload. Ruff 0.17.7 isolated F/B/PLE/DTZ checks gave 39 findings including 17 zip warnings and 12 loop captures. These require triage. They are not 39 demonstrated defects.

The full local suite passed twice, 129 tests each time. Separate runs passed 9 scale tests and 5 Idea Lab tests. Each suite emitted an anyio pytest deprecation warning. Coverage 7.18.0, Python 3.12, pytest 9.2.0. Denominators include tracked unexecuted scripts, excluding tests and the new review. Raw statement and branch counts follow.

|Area|Statements executed|Branches taken|
|---|---:|---:|
|Core package|1,616 / 3,899 (41%)|476 / 1,488 (32%)|
|Experiments|1,429 / 3,323 (43%)|498 / 1,230 (40%)|
|Atom trials within experiments|441 / 854|174 / 370|
|Facets within experiments|112 / 223|29 / 60|
|Transfer validation within experiments|178 / 349|55 / 140|

The first automatic coverage inventory missed unimported experiment scripts. I repeated the run with an explicit 95-file non-test list. Coverage also tried to combine an earlier JSON export as a database, warned and skipped it. Counts above use the second run. Thirty-eight nonempty files had zero executed statements. Test the CLI, offline replay and source attribution explicitly before release.

Checked GitHub branch differences and matched selected file blobs against local snapshots for scale guards (a7a50f3, based on 9668e7c), dashboard (e12ea55), semantic links (Idea Lab engine) and open composition. Claude's sweet-rubin branch at f5ca6d5 has two documentation-only changes since the common ancestor. Its review of graph controls motivates a shuffled-link comparison. The branches have diverged. A working feature on one cannot be assumed present on another. No merge, job edits, paid calls, fresh holdout evaluation, full corpus rebuild, live dashboard, solver or model training run. No dependency advisory database or transitive license audit. GRAPH and Biomed were outside this Cross Engine review.

## Findings in order of consequence

### 1. High · Fixed-denominator ranks can misstate significance

[analysis.py, paired_test](../../src/discovery/analysis.py#L38) subtracts floating success rates and passes them to Wilcoxon. Twenty 4/10 versus 3/10 and twenty 2/10 versus 3/10 comparisons have exactly balanced differences. [Fresh synthetic probe](probe.json) reproduced p = 0.005557 versus 1.0 using integer slot differences. Binary rounding splits equal absolute ranks. This confirms the [earlier warning](../audit_dec12/signed_rank.py). It does not establish any change in the actual outcome. Keep registered calculations intact, issue a separately labeled integer-count sensitivity with matched multiplicity handling and document any decision reversal before publication.

[Generation verification](../../src/discovery/main_run.py#L420) passed read-only for 160 LLM jobs, 40 baselines and 2,000 filled slots. Final main labels and analysis are absent from this snapshot. The manifest accepts unfilled slots by rule and its verifier iterates the listed IDs. Independently regenerate expected IDs and reconcile every empty slot to its source. Provisional and final label paths coincide at line 523. The final report regenerates labels, which mitigates stale inputs there. Separate namespaces and stage all four files before publishing a receipt. Leave Claude's active measurement unchanged.

### 2. High · The default experiment cannot identify a typed graph effect

[explore.py](../phase2/atom_trials/explore.py#L31) uses the same ordered role templates in both guided arms. The switch adds cosine similarity between successive sentence vectors. There is no typed relation inference in that scoring term. Transfer and serendipity ignore the switch. [cli.py](../phase2/atom_trials/cli.py#L70) offsets the seed by arm. [Library.select](../phase2/atom_trials/discover.py#L244) instead uses the same default seed. Pairs and paths longer than three use only the sampling strategies.

[Self-corpus replay](self_check.json) matched the previous input hash. Across 59 papers and 177 atoms, 0/8 open paths matched at the same position under CLI seeds, 8/8 with the seed held fixed. The [synthetic pair case](probe.py) reproduces the behavior. Distinct randomized portfolios are valid for exploration. For comparison label the intervention adjacent cosine, pair seeds and evidence budgets, and add an explicit typed-edge arm plus shuffled-edge controls. Record unmatched or unfilled slots. Keep all candidates, including contradictory ones.

### 3. High · Candidate counts overstate distinct scientific content

[portfolio.py](../phase2/atom_trials/portfolio.py#L43) builds questions from paper positions, shared words and operator templates. IDs incorporate arm and strategy. The 80 records produced 71 ordered paths, 57 unique hypothesis strings and two prediction strings. String counts do not measure semantic novelty. The generic statement that an essential link should change a response gives no measurable target. Prior art is a query marked unverified. Counterevidence uses lexical cues. A zero-vocabulary question can return exactly the same paths as another unrelated question.

Preserve speculative paths. Add a separate proposal record with a specific intervention, target variable, comparator, expected direction or alternative outcomes, conditions, falsifier and evidence offsets. Mark missing values explicitly. Display query coverage and cluster duplicate paths across arms without deleting records. Independently score the proposed relation and test design. [Historical trial](../phase2/atom_trials/run.py#L96) still selects the legacy algorithm and uses the first path for each packet. Its BGE arm encodes titles. Its earlier results cannot validate this new generator.

### 4. High · Facet and provenance failures reproduced in temporary fixtures

|Observed in [probe.json](probe.json)|Cause and corrective test|
|---|---|
|A keyword present only in metadata returns no concept hit|[Index](../phase2/facets/index.py#L58) fits the sparse vocabulary on paper text. Include keywords when fitting a versioned development index and verify keyword-only retrieval.|
|Predicted method label retained by paper index and lost by atom extractor|[extract](../phase2/atom_trials/discover.py#L98) forwards just ID, title and abstract. Pass aligned annotations and record whether each role was supplied or inferred.|
|Three concept results occupied by three sentences of paper A|[Library.search](../phase2/atom_trials/discover.py#L156) broadcasts title scores per atom. Offer a distinct-work view and separate passage ranking.|
|Swapping two saved matrix rows silently moved a method hit from B to A|[Index.load](../phase2/facets/index.py#L78) loads matrices without binding their bytes to the ordered metadata. Hash each matrix, schema, configuration and ordered IDs. Verify before retrieval. Bind dense build inputs too. This was a deliberate temporary swap, with no evidence that saved study results were affected.|
|A rejected row with A's ID and B's text suppressed otherwise eligible B|[unique](../phase2/atom_trials/discover.py#L57) updates seen keys before acceptance. Preserve collisions and versions separately and test order permutations. A shared title alone cannot establish work identity.|

### 5. High before acquisition · Scale guards and client behavior differ by branch

[Scale runner](https://github.com/rishab2114/cross-engine/blob/a7a50f3/experiments/phase1_final_200k/run.py) checks base digest, quotas, date, DOI, identity, query fields and checkpoint provenance. A license key may contain null. Missing license information conveys no redistribution permission. Its [OpenAlex client](https://github.com/rishab2114/cross-engine/blob/a7a50f3/src/discovery/openalex.py#L70) swallows ledger errors and checks the budget outside retries. The [reviewed branch](../../src/discovery/openalex.py#L70) improves both, yet absent cost headers still count as zero, malformed ledger rows can be skipped and concurrent clients can race. Reconcile these clients and test missing costs, concurrency and failure recovery before any acquisition. Preserve authorization boundaries.

[Corpus cutoff](../../src/discovery/corpus.py#L64) and [transfer cutoff](../phase2/transfer_validation/transfer.py#L130) use assertions that optimized Python removes. Replace critical checks with explicit exceptions in a reviewed development change and test optimized mode. This is a missing defense, not evidence of actual leakage.

### 6. Medium · Packaging and operations

The offline wheel built successfully with setuptools. It contained the 29 core modules and zero atom trial modules. [pyproject.toml](../../pyproject.toml) exposes discover and seven unpinned dependencies. No project lock, CI workflow or root license file was found. A separate Alien license is retained. Multiple scripts use bare sibling imports and sys.path edits. A normal package install cannot reproduce this review environment.

|Layer|Assessment and decision|
|---|---|
|Python, NumPy, SciPy, pandas, scikit-learn, rank-bm25, Matplotlib, requests|Retain. BM25 and TF-IDF/LSA are appropriate controls. [RRF](../../src/discovery/retrieval.py#L36) ranks even zero-score ties. Log abstention or exploratory fallback separately.|
|JSON, JSONL, sparse NPZ, DuckDB|Keep immutable receipts and portable exports. Use existing DuckDB for querying repeated runs and work/version joins. Add atomic manifests and schema migrations. No demonstrated need for a graph server.|
|BGE-small via ONNX Runtime and tokenizers, spaCy small English parser, llama-cpp-python|Optional modules, separate from default composition. Hash weights, tokenizer and parser versions. Track truncation. A parse failure should annotate the run. llama-cpp-python was absent here.|
|PDF extraction and quantitative checks|pdftotext, scoped regex, partial owner attribution and separate SymPy checks. [Earlier PDF review](../phase2/transfer_validation/README.md#L29) found 23/35 supported role assignments in a convenience sample. Repaired examples are spent. Test unseen units, sign, negation, attribution and assumptions with independent labels.|
|Gensim, SVC, pvlib, OR-Tools, GRAPH imports|Isolate optional study extras. OR-Tools was absent. [Recorded transfer](../phase2/transfer_validation/README.md#L17) got 67.27% accuracy against 73.16% for Jaccard plus SVC. Retain simple controls. Solver validation applies to supplied assumptions only.|
|Deployment and data handling|Dashboard is loopback-only on its own branch. [Engine cache](../../src/discovery/engine.py#L70) and link detector use local pickle. Treat caches as trusted local artifacts only. Evidence JSON includes original passages. Restrict exports to authorized text and maintain a metadata-only option.|

Package the research CLI separately with namespaced imports, locked development and optional dependency groups, a model manifest and an offline CI smoke corpus. Keep original replay environments. Use the same adapters for the automatic PDF path and abstract atoms, with evidence spans tied to publication versions.

## Performance and next experiment

[Synthetic smoke test](scale.jsonl) used fresh Linux processes, single-thread OpenBLAS, four short repetitive sentences per work and five guided-plus-open calls per size. At 100 / 1,000 / 5,000 works, builds took 0.097 / 0.952 / 4.946 seconds. At 20,000 atoms median composition was 55 ms and peak process RSS 161.6 MiB. Each run emitted 24 proposals. This excludes CLI I/O, parser, dense models and PDF work. Do not extrapolate to 200,000 real papers. Library initialization extracts each paper twice, serializes its hash per sentence, and builds extra binding matrices. Cache extraction once per version, measure real workloads and retain exact cosine until latency justifies approximation.

First fix integrity and comparison defects in an isolated branch. Then freeze new problems and evaluation data. Compare random, lexical retrieval, adjacent cosine, graph-free role composition, explicit typed links and shuffled links with shared seeds and budgets. Blind reviewers to method. Report per-question differences in supported relations, falsifiability, counterevidence, originality, source diversity, unresolved ideas and cost separately. Include zero-overlap candidates. A quality gain over both lexical and shuffled controls would justify further graph investment.

## Reproduction

From the reviewed checkout with dependencies available, set PYTHONPATH to include src and the required external packages. Use the paths below with the review scripts present. The private input is omitted.

```sh
python -m pytest -q
python -m coverage run --branch --include='src/*,experiments/*' -m pytest -q
python -m coverage json -o /tmp/report.json $(git ls-files '*.py' | grep -vE '(^tests/|/test_|^experiments/audit_dec14/)')
python experiments/audit_dec14/probe.py
python experiments/audit_dec14/self_check.py "$AUTHORIZED_PAPERS_JSON"
for n in 100 1000 5000; do OPENBLAS_NUM_THREADS=1 python experiments/audit_dec14/scale.py "$n"; done
```
