# Cross-Field Research Discovery Engine

A research discovery engine and a preregistered benchmark testing whether following connections across papers (graph paths) produces better research ideas than retrieval followed by AI brainstorming.

**Status (2 Dec 2026):**
- The pilot and original matcher validation (Amendment 4) are complete. No matcher passed the original validation.
- The replacement judge and matcher, J0 + D, passed the v2 selection rules and the single frozen holdout v2 pass:
  - **Classification:** 43/47 precision and 43/43 recall against same-family model references.
  - **Retrieval:** a match for 21/21 pre-2020 and 22/22 post-2019 positives, with 0 pending and 0 errors.
  - **Known weakness:** specificity on hard negatives (11/15).
- **Main run (40 questions, owner decision): generation is complete.**
  - 160/160 LLM jobs and 40 baselines are done, filling 2,000 idea slots. A complete generation manifest is in `data/main_generation_manifest.json`.
  - Measurement (J0 + D, Amendment 8) is in progress, paced by the free OpenAlex allowance ($0.90/day) and plan limits.
  - **Labelling and analysis are held until Codex rechecks the 27 Nov audit fixes** (`5d1dcd7`, `d79a746`).
  - Results will also be reported under the stricter sensitivity rules S1 and S2 (Amendment 7).
- **Pilot correction (1 Dec):** hypothesis-level matching was re-judged after a text-attachment bug. 2 of 35 pair-level later matches test the proposed hypothesis, not 1 of 35. See [`results/MEASUREMENT_SENSITIVITY.md`](results/MEASUREMENT_SENSITIVITY.md).
- **Phase 2 (parallel, development only; see [`docs/PHASE2_PARALLEL_REUSE_PLAN.md`](docs/PHASE2_PARALLEL_REUSE_PLAN.md)):**
  - [Reverse-tracing diagnostic](experiments/phase2/trace/REPORT.md): later-studied pairs are traceable in the pre-2020 graph, but G's path score does not beat plain concept similarity.
  - [Reuse inventory](docs/PHASE2_REUSE_INVENTORY.md).
  - A provisional [E01 scheduling trace](experiments/phase2/e01/README.md) with a solver certificate.
- Notes: keyword-graph paths are associations, not mechanisms. The outcome is a retrospective pair-level match measure. The direction of model-leakage bias is unknown.

See [judge repair and re-validation](results/JUDGE_REPAIR.md) and [agent review](AGENT_DISCUSSION.md) for the v2 evidence and open checks.

See [`results/MATCHER_VALIDATION.md`](results/MATCHER_VALIDATION.md) and [`results/MEASUREMENT_SENSITIVITY.md`](results/MEASUREMENT_SENSITIVITY.md).

## Key documents
- [`PROPOSAL.md`](PROPOSAL.md): research proposal (v3)
- [`prereg/PREREGISTRATION.md`](prereg/PREREGISTRATION.md): frozen design, plus Amendments 1–8
- [`results/PILOT_RESULTS.md`](results/PILOT_RESULTS.md): pilot results, search validation, cost and power
- [`results/MATCHER_VALIDATION.md`](results/MATCHER_VALIDATION.md): Amendment 4 matcher comparison, selection decision, CIs, cost projection
- [`results/MEASUREMENT_SENSITIVITY.md`](results/MEASUREMENT_SENSITIVITY.md): how method estimates change with the matcher; pair-level vs hypothesis-level matching
- [`results/holdout_human_sheet.csv`](results/holdout_human_sheet.csv): blind sheet for human adjudication
- [`docs/IMPROVEMENTS_AND_PAPER_PLAN.md`](docs/IMPROVEMENTS_AND_PAPER_PLAN.md): review passes, improvements and path to a paper
- [`STUDY2_USE_CASES.md`](STUDY2_USE_CASES.md): Study 2 design, assumption-aware evidence-path transfer in urban mobility (not run; gated on reviewer recruitment)

## Layout
- `src/discovery/`: corpus (`corpus.py`, `openalex.py`), graph (`graph.py`), retrieval (`retrieval.py`), methods (`methods/candidates.py`), study pipeline (`study.py`), controls (`controls.py`), search audit (`search_audit.py`), analysis (`analysis.py`), power (`power.py`), prototype CLI (`cli.py`)
- `prompts/`: frozen prompt templates (hashes in `prereg/frozen_inputs*.json`)
- `jobs/`: LLM job prompts and outputs. Metadata lives in the `*_meta/` sidecars, which runners never read. Superseded rounds are in `jobs/superseded/`.
- `data/`: corpus manifest and IDs, questions, ideas, labels, search candidates (the full corpus and engine cache are gitignored)

## Reproduce
```bash
pip install -e . pytest
```
```bash
python -m discovery.corpus                 # rebuild the 60k-paper corpus (OpenAlex, fixed seed)
```
```bash
python -c "from discovery import engine; engine.build()"
```
```bash
python -m discovery.study ingest --set pilot && python -m discovery.study label --set pilot
```
```bash
python -m discovery.analysis --set pilot
```
```bash
pytest -q
```
LLM steps write job files when no `ANTHROPIC_API_KEY` is set. With a key set, `llm.run` calls the API directly.

## Prototype
```bash
discover guided --question "How could ride-hailing affect transit ridership?" --method G
```
```bash
discover explore --concepts "congestion pricing" "air quality"
```
```bash
discover export --ideas results/shortlist.json --out shortlist.md
```


## Research dashboard (non-LLM development prototype)

The owner wants a hosted web application, not a personal-computer workflow. This branch provides a local-only initial service adapter, **not a deployed site**. Its eventual host needs the authorized corpus and trusted engine index.

In the development/hosting environment, install the project and build or restore the trusted local engine cache, then launch:

```bash
python -m discovery.dashboard
```

The loopback service is available to that environment at http://127.0.0.1:8765. Enter a subject or topic. Default G runs existing graph paths; P runs pairwise selection, R retrieves literature, B runs popularity baseline. All four modes run without any LLM, generation job, API key or external retrieval calls. The dashboard displays real local retrieved papers, concepts, candidate associations, evidence metadata and run history; receipts are isolated in gitignored data/dashboard_runs. Candidate associations are not verified hypotheses or novelty claims. No idea-atom or cross-field acquisition functionality beyond the current engine is implied.

Next: test in an authorized environment with the real index; add a managed persistent Python worker, job queue, storage, authenticated web frontend and bounded acquisition as appropriate. Expose stage status and errors. Do not publish a loopback-only prototype directly, load untrusted pickle files, upload private corpus content or incur charges without approval. Generative LLM features are explicitly out of scope of current prototyping; later consider an opt-in paid feature with usage caps, independent from the normal non-LLM discovery workflow. Preserve the existing registered study, including its experimental LLM arms, unchanged.

Status: source committed on codex/topic-dashboard; full integration test, live hosting and production URL pending. GitHub stores source and receipts, not a continuously running backend. The actual 60k full corpus/index is gitignored; use the existing trusted artifact from the authorized research checkout, not an invented or silently rebuilt historical snapshot.
