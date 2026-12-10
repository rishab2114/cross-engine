# Final Phase 1 scale and breadth diagnostic (owner direction, 10 Dec 2026)

Status: implementation committed; acquisition and benchmark NOT RUN. This does not replace or amend the existing preregistered 40-question experiment or certify its final result.

## Corpus

Retain the exact original 60,000 records (30,000 economics and 30,000 transport; frozen SHA256 enforced). Extend the publication window through 31 December 2025. Add 9,000 unique English-language abstract-bearing articles per new field across 2000–2025 (346–347 per year), across biology, humanities, genetics, business, chemistry, computer science, decision sciences, engineering, environment, mathematics, medicine, neuroscience, physics and psychology. Add 7,000 each in economics and transport across 2020–2025 (1,166–1,167 per year). Exactly 126,000 new-domain and 14,000 recent original-domain papers: 140,000 additional records, 200,000 total; no citation-based selection. Use a fresh output directory for this version; older 2000–2019 shards must not be reused. OpenAlex primary field filters and current metadata, not a historical indexing snapshot. Deduplicate by OpenAlex work ID; fail closed if any stratum is incomplete. The 14 new fields are a proposed engineering choice, not a claim of comprehensive disciplinary coverage.

## Run

Use the original checkout's locally preserved data/corpus.jsonl (gitignored); do not rebuild it under the old name. Use a separate output directory, preferably outside Git. Use the existing free OpenAlex key via OPENALEX_API_KEY; no paid calls, no simultaneous usage near the free account cap. Acquisition checkpoints each completed field/year shard; resume by rerunning the same command. The existing client's request cache and cost ledger are reused. A separate checkout must share the actual account budget; do not bypass it.

```bash
pip install -e .
pytest -q
PYTHONPATH=src python experiments/phase1_final_200k/run.py acquire --base data/corpus.jsonl --out /path/to/phase1-200k-2025
PYTHONPATH=src python experiments/phase1_final_200k/run.py benchmark --base data/corpus.jsonl --out /path/to/phase1-200k-2025
```

The CPU diagnostic uses unchanged G/P/B and BM25+LSA retrieval on both the original and expanded corpora, the same 40 questions plus 14 new domain questions. Reports candidate counts, cross-field pairs (home-field heuristic), evidence attachment, graph sizes, time, and shortlist overlap. B does not attach evidence by design. Counts are not measures of scientific quality. Size, breadth and date coverage change jointly; matched subsets are needed to isolate them. The 2000–2025 corpus is for a current-knowledge engineering diagnostic, not the existing historical discovery test: 2020–2024 outcome papers may now be present in its inputs. Preserve the original pre-2020 corpus, cutoff and sealed measurements. The unchanged popularity baseline still uses its original growth windows; do not interpret it as a 2025 trend measure. Full 200k runs may require substantial RAM and runtime; results checkpoint per question. No LLM generation, prior-art adjudication, or new holdout evaluation is included in this runner. Complete the original registered measurement separately, then use an independently labeled, matched-budget G/P/R/RN/B comparison on the expanded corpus if claiming discovery performance.

## Phase 2 (after Phase 1 closeout)

Use Alien Space of Science (https://arxiv.org/abs/2603.01092) as inspiration for extracting, clustering and reconstructing idea atoms, not as an off-the-shelf calibrated universal model. Make canonical atoms the primary discovery nodes: mechanisms, theories, methods, assumptions, findings, constraints and limitations. Keep the original source passage, domain context, provenance, and uncertainty; distinguish equivalent concepts from analogies. Maintain paper/passage provenance nodes. Typed edges represent explicit evidence, dependencies, incompatibilities and transferable structure; inferred edges are separately labeled. Use a graph-augmented hybrid vector pipeline, format-specific ingestion into a canonical schema, and autonomous multi-atom composition. A separate LLM coherence checkpoint checks logical sense, not whether an untested discovery will succeed. Then search prior art and articulate a possible evaluation without claiming novelty or correctness as proven. Preserve negative memory and original benchmarks. No Phase 2 code or paid execution authorized by this diagnostic.
