# Final Phase 1 scale and breadth diagnostic (owner direction, 10 Dec 2026)

Status: implementation committed; acquisition and benchmark NOT RUN. This does not replace or amend the existing preregistered 40-question experiment or certify its final result.

## Corpus

Retain the exact original 60,000 records (30,000 economics and 30,000 transport; frozen SHA256 enforced). Publication window 2000–2025 inclusive. Proposed v5 allocation pending thematic review:

| Component | Target |
|---|---:|
| Original frozen corpus | 60,000 |
| Recent economics and transportation, 2020–2025, 7,000 each | 14,000 |
| 250 direct subfields × 400 | 100,000 |
| 2 thematic proxies × 400 | 800 |
| 28 targeted interdisciplinary strata, 900 additional papers each | 25,200 |
| Total | 200,000 |

Fetch and freeze the official taxonomy from the OpenAlex subfields API, checking 252 distinct IDs and all 26 parent fields. Store taxonomy and hash in the manifest. No guessed subfield IDs. Each direct or explicitly thematic stratum receives its own quota, even when also represented in a targeted interdisciplinary stratum or the original corpus. This is intentionally breadth-balanced rather than proportional to publication volume.

Retain the previous 17 interdisciplinary strata: biochemistry, biophysics, biotechnology, biomedical engineering, mathematical physics, cognitive neuroscience, health informatics, biomaterials, materials chemistry, ecological modeling, environmental chemistry, geophysics, human-computer interaction, operations research, quantum information, machine learning in bioinformatics, and behavioral economics. The first 14 use official subfield names resolved from the frozen taxonomy, and the remaining three use OpenAlex topics T10020, T12254 and T10315.

Add 11 cross-field proxies: economics–physics, economics–environment, economics–psychology, social science–computing, biology–computing (biochemistry/genetics/molecular biology and computer science), medicine–computing, engineering–medicine, energy–economics, materials–environment, neuroscience–computing, and law–technology (law subfield plus computer science topic). These use primary field/subfield and secondary assigned field co-occurrence, not claims of perfect discipline membership.

For each subfield, allocate 100/150/150 papers across 2000–2009, 2010–2019 and 2020–2025. For each targeted interdisciplinary stratum allocate 150/300/450 across those bands. Acquire targeted strata first and deduplicate globally by OpenAlex work ID and normalized nonempty DOI (new records only). Preserve actual primary field, subfield and topic assignments separately from sampling labels. The original historical records remain unchanged. Rare strata or API limitations may prevent complete coverage; fail explicitly rather than silently changing allocations. Current taxonomy is used, not historical indexing. See https://help.openalex.org/data/subfields/ and https://help.openalex.org/data/topics/. This does not guarantee coverage of all 4,516 topics. Use a fresh output directory for v5.

## 12 December preflight

The public records for 1502 and 3614 have no topics or works. Keep their labels as proxy_1502 and proxy_3614. Actual primary assignments remain visible. The input JSON must map exactly those two string keys to nonempty arrays of reviewed OpenAlex topic IDs. No default substitution. Review topic meaning, availability per period after exclusions and usage rights before any live run. Unknown licence does not authorize redistribution. Preserve the base unchanged even if two historical records share a DOI. Missing DOIs, versions and title collisions still need reconciliation before any claim of unique research works. The plan guard checks counts and identifier syntax, not semantic suitability.

Nine offline scale tests pass. Replaying the original 1,000-row synthetic preflight now rejects duplicate IDs, DOI aliases, wrong years and wrong subfields. Completed shards require matching query and checksum receipts. A missing sidecar after interruption blocks reuse. Quarantine an incomplete checkpoint separately before retry. No actual acquisition. No free API key or frozen file was available. Never place credentials in a checked-in receipt.

## Run

Use the original checkout's locally preserved data/corpus.jsonl (gitignored); do not rebuild it under the old name. Use a separate output directory, preferably outside Git. Use the existing free OpenAlex key via OPENALEX_API_KEY; no paid calls, no simultaneous usage near the free account cap. Acquisition checkpoints each completed field/year shard; resume by rerunning the same command. The existing client's request cache and cost ledger are reused. A separate checkout must share the actual account budget; do not bypass it.

```bash
pip install -e .
pytest -q
PYTHONPATH=src python experiments/phase1_final_200k/run.py acquire --reviewed-proxies /path/to/reviewed.json --base data/corpus.jsonl --out /path/to/phase1-200k-all-subfields
PYTHONPATH=src python experiments/phase1_final_200k/run.py benchmark --base data/corpus.jsonl --out /path/to/phase1-200k-all-subfields
```

The CPU diagnostic uses unchanged G/P/B and BM25+LSA retrieval on both the original and expanded corpora, the same 40 questions plus 53 broad-field/interdisciplinary questions (93 total). Reports candidate counts, cross-field pairs (home-field heuristic), evidence attachment, graph sizes, time, and shortlist overlap. B does not attach evidence by design. Counts are not measures of scientific quality. Size, breadth and date coverage change jointly; matched subsets are needed to isolate them. The 2000–2025 corpus is for a current-knowledge engineering diagnostic, not the existing historical discovery test: 2020–2024 outcome papers may now be present in its inputs. Preserve the original pre-2020 corpus, cutoff and sealed measurements. The unchanged popularity baseline still uses its original growth windows; do not interpret it as a 2025 trend measure. Full 200k runs may require substantial RAM and runtime; results checkpoint per question. No LLM generation, prior-art adjudication, or new holdout evaluation is included in this runner. Complete the original registered measurement separately, then use an independently labeled, matched-budget G/P/R/RN/B comparison on the expanded corpus if claiming discovery performance.

## Phase 2 (after Phase 1 closeout)

Use Alien Space of Science (https://arxiv.org/abs/2603.01092) as inspiration for extracting, clustering and reconstructing idea atoms, not as an off-the-shelf calibrated universal model. Make canonical atoms the primary discovery nodes: mechanisms, theories, methods, assumptions, findings, constraints and limitations. Keep the original source passage, domain context, provenance, and uncertainty; distinguish equivalent concepts from analogies. Maintain paper/passage provenance nodes. Typed edges represent explicit evidence, dependencies, incompatibilities and transferable structure; inferred edges are separately labeled. Use a graph-augmented hybrid vector pipeline, format-specific ingestion into a canonical schema, and autonomous multi-atom composition. A separate LLM coherence checkpoint checks logical sense, not whether an untested discovery will succeed. Then search prior art and articulate a possible evaluation without claiming novelty or correctness as proven. Preserve negative memory and original benchmarks. No Phase 2 code or paid execution authorized by this diagnostic.
