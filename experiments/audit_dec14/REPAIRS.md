# Cross Engine repair journal · 14 December 2026 (UTC)

## 03:20:14 · Scope

Verified the [original review](README.md) against GitHub commit a7149f7 published at 02:57:16 UTC. Started an isolated development branch for evidence attribution, index integrity and matched sampling. Keep the original audit receipts, historical replay, registered calculations and Claude jobs intact.

## 03:21 · Reproduce before fixing

The focused run against the original code returned seven failures and eight passes. The new cases cover keyword-only searches, swapped metadata, swapped matrix rows, dense provenance, atom labels and distinct concept hits, rejected aliases, and paired CLI exploration. First-run errors included a missing concept hit, lost labels, unreported overlap and failure to reject misaligned indexes.

## 03:22 · Evidence identity and discovery controls

- [Facet storage](../phase2/facets/index.py) now fits the vocabulary with keywords. Format 2 checks configuration and the SHA-256 of ordered metadata, vocabulary, IDF and each sparse matrix before use. It also checks matrix shape. Indexes without manifests require a rebuild in a separate folder. Checksums detect accidental mismatches and do not authenticate a malicious writer.
- [Dense search](../phase2/facets/dense.py) compares ordered source records before encoding and lookup. It verifies the model, metadata and dense archive. Hashing the archive adds one full read per search. Measure this before deployment.
- [Atom extraction](../phase2/atom_trials/discover.py) retains aligned labels and computes a work hash once per extraction. Library construction reuses the extracted text. Concept results use title and keywords with one representative per accepted work. The returned first sentence provides context only. Same titles alone no longer collapse papers. Rejected rows no longer reserve IDs or other aliases. Accepted records still compete on ID, DOI and normalized abstract in input order. Full publication-version reconciliation remains open.
- [CLI](../phase2/atom_trials/cli.py) pairs random seeds and exposes the actual scoring rule, seed and whether any source sentence has lexical overlap with the query. The legacy arm name typed remains for existing consumers. Its guided score is relevance plus adjacent cosine. No typed-edge advantage is implied. Optional direction review remains downstream.
- Historical preprocessing is explicitly selected for the research scripts and December 13 CLI replay. The 61 rows matched the earlier local CLI receipt byte for byte in the original dependency environment. No archived result was replaced.

The focused suite passed 15/15 after repair. The first full run passed 136 tests. [Fresh probes](probe_after.json) show keyword retrieval, two distinct optical works, supplied method retention, rejected matrix swaps and both eligible records surviving the collision. [Original results](probe.json) remain available. The probe now catches the expected integrity error and labels the two manually varied seeds accurately. The balanced synthetic statistical discrepancy remains. Frozen analysis was unchanged.

[New CLI verification](cli_after.json) used the original 59-work input hash. Eight of eight sampled paths matched across arms. All 80 records remained identical apart from annotations, including eight unresolved cases. Distinct ordered paths fell from 71 to 63 and distinct hypothesis strings from 57 to 49 under shared sampling. Prediction strings remain at two. This improves experimental control only. The original self_check.py manually simulates the former offset seeds. For current behavior use verify_cli.py with the authorized JSON.

## 03:23 · Verification commands

Run in the scientific Python environment with src on PYTHONPATH.

```sh
python -m pytest -q
python experiments/audit_dec14/probe.py
python experiments/audit_dec14/verify_cli.py "$AUTHORIZED_PAPERS_JSON"
```

## 03:24 · Final checks

Switched dense verification to streamed file hashing to avoid a second archive-sized buffer. The repeated full run passed 136 tests with one anyio pytest deprecation warning. Built fresh sparse and BGE-small ONNX indexes for the 77 selection papers in temporary storage. Checked all five returned finding hits for “market equilibrium” against their saved work hashes and sentence positions. All matched. This checks attribution, not relevance. ONNX Runtime reported an in-memory fallback for its telemetry device ID. Model SHA-256 828e1496d7fabb79cfa4dcd84fa38625c0d3d21da474a00f08db0f559940cf35 and tokenizer SHA-256 d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66.

Open priorities include the registered sensitivity companion, acquisition cost reconciliation before bulk use, explicit typed-edge controls and source-specific predictions. No bulk acquisition, holdout access, Claude job changes or merge.
