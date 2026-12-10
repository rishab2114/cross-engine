# Final Phase 1 scale and breadth diagnostic (owner direction, 10 Dec 2026)

Status: implementation committed; acquisition and benchmark NOT RUN. This does not replace or amend the existing preregistered 40-question experiment or certify its final result.

## Corpus

Retain the exact original 60,000 records (30,000 economics and 30,000 transport; frozen SHA256 enforced). Publication window 2000–2025 inclusive. New allocation:
- 25 additional broad OpenAlex fields x 3,000 = 75,000 (all 26 broad fields represented by design, including the original economics field).
- 17 targeted interdisciplinary subfields/topics x 3,000 = 51,000: biochemistry, biophysics, biotechnology, biomedical engineering, mathematical physics, cognitive neuroscience, health informatics, biomaterials, materials chemistry, ecological modeling, environmental chemistry, geophysics, human-computer interaction, operations research, quantum information, machine learning in bioinformatics, behavioral economics.
- 7,000 each in economics and transportation across 2020–2025 = 14,000.
- 200,000 unique papers total, if all strata fill. 44 sampling categories, not 44 independent disciplines.

New strata use 115–116 records per year over 2000–2025, with narrow categories acquired first. Deduplicate by OpenAlex work ID globally; preserve the primary field label separately from the sampling stratum. Original records retain their historical labels. Transport remains its own legacy engine category. No citation ranking. Current OpenAlex taxonomy is used (https://help.openalex.org/data/subfields/ and https://help.openalex.org/data/topic-hierarchy-changes/). These are quotas, not counts of downloaded papers. The primary topic filter is intentionally conservative; it can miss interdisciplinary papers assigned elsewhere. Rare early-year strata may fail to fill, in which case the runner stops rather than silently change quotas; any redistribution requires a documented revision. Use a fresh output directory. Metadata may differ from the original snapshot.

## Run

Use the original checkout's locally preserved data/corpus.jsonl (gitignored); do not rebuild it under the old name. Use a separate output directory, preferably outside Git. Use the existing free OpenAlex key via OPENALEX_API_KEY; no paid calls, no simultaneous usage near the free account cap. Acquisition checkpoints each completed field/year shard; resume by rerunning the same command. The existing client's request cache and cost ledger are reused. A separate checkout must share the actual account budget; do not bypass it.

```bash
pip install -e .
pytest -q
PYTHONPATH=src python experiments/phase1_final_200k/run.py acquire --base data/corpus.jsonl --out /path/to/phase1-200k-all-fields
PYTHONPATH=src python experiments/phase1_final_200k/run.py benchmark --base data/corpus.jsonl --out /path/to/phase1-200k-all-fields
```

The CPU diagnostic uses unchanged G/P/B and BM25+LSA retrieval on both the original and expanded corpora, the same 40 questions plus 42 new field/subfield/topic questions (82 total). Reports candidate counts, cross-field pairs (home-field heuristic), evidence attachment, graph sizes, time, and shortlist overlap. B does not attach evidence by design. Counts are not measures of scientific quality. Size, breadth and date coverage change jointly; matched subsets are needed to isolate them. The 2000–2025 corpus is for a current-knowledge engineering diagnostic, not the existing historical discovery test: 2020–2024 outcome papers may now be present in its inputs. Preserve the original pre-2020 corpus, cutoff and sealed measurements. The unchanged popularity baseline still uses its original growth windows; do not interpret it as a 2025 trend measure. Full 200k runs may require substantial RAM and runtime; results checkpoint per question. No LLM generation, prior-art adjudication, or new holdout evaluation is included in this runner. Complete the original registered measurement separately, then use an independently labeled, matched-budget G/P/R/RN/B comparison on the expanded corpus if claiming discovery performance.

## Phase 2 (after Phase 1 closeout)

Use Alien Space of Science (https://arxiv.org/abs/2603.01092) as inspiration for extracting, clustering and reconstructing idea atoms, not as an off-the-shelf calibrated universal model. Make canonical atoms the primary discovery nodes: mechanisms, theories, methods, assumptions, findings, constraints and limitations. Keep the original source passage, domain context, provenance, and uncertainty; distinguish equivalent concepts from analogies. Maintain paper/passage provenance nodes. Typed edges represent explicit evidence, dependencies, incompatibilities and transferable structure; inferred edges are separately labeled. Use a graph-augmented hybrid vector pipeline, format-specific ingestion into a canonical schema, and autonomous multi-atom composition. A separate LLM coherence checkpoint checks logical sense, not whether an untested discovery will succeed. Then search prior art and articulate a possible evaluation without claiming novelty or correctness as proven. Preserve negative memory and original benchmarks. No Phase 2 code or paid execution authorized by this diagnostic.
