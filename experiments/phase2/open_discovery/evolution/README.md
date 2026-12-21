# General knowledge, executable policies and self-inspection • 21 December 2026

These experiments extend [open discovery](../README.md) in isolation. They test three connected components separately. They do not establish an autonomous path from arbitrary prose to working software. No default extractor, engine or registered study changed.

## Knowledge beyond papers

[knowledge.py](knowledge.py) reads paragraphs, CSV, TSV, JSON arrays and JSONL records. A versioned input record retains its context and fields. Frames include the verb, agent, affected entity, simple conditions, modality and negation cues, with offsets local to the record. The index adds operation, role and structural pattern views to four existing lexical views. Structural keys count argument and condition slots and flag qualification. Passive constructions can swap surface order while retaining directed roles. Coordinated, implicit or nested scope can be wrong.

[Run](graph.json) on Frederick Taylor's [management book](https://www.gutenberg.org/ebooks/6435) and the existing 16 project log entries produced 3,177 and 146 candidate frames respectively. 793 and 54 had both roles. 297 and 8 contained a condition cue. The entire downloaded text includes book boilerplate. The 19 proposed links match predicate, role counts and qualifier cues. Common verbs such as “have” show why these links need review. These numbers measure output volume only. The other formats were checked with small fixtures.

## Executable proposals and memory

[episodes.py](episodes.py) maps prior [cue records](../provenance.json) into typed choices of recency, historical frequency and exponentially decayed frequency. It emits and runs seven policies including four combinations. Combinations require evidence from at least two source identifiers. It ignores cost cues here because neither trace provides measured miss cost. The interpreter sums selected log scores and evicts the lowest, breaking ties by oldest access. Recency contributes last access time divided by 32. Decay contributes log2 of heat at last access plus that time term. Combining these can double-count age. The operator vocabulary and additive grammar are human supplied. The machine chooses available combinations. A cue match alone gives no guarantee of faithful interpretation. No generated Python is executed. The book frames do not supply these policies.

Each trace is split into 16 chronological nonoverlapping cold-cache windows of 4,096 requests, spaced across the trace. The resident capacity is 64 keys. SQLite records measured misses per candidate, source and episode. Selection uses only earlier outcomes and defaults to LRU. We close and reopen the database between episodes, reject inconsistent configurations or conflicting replays, and retain failures. This requires full offline evaluation of every candidate. There is no updating from predictions or automatic deployment.

## Public trace results

[libCacheSim samples](https://github.com/1a1a11a/libCacheSim/tree/develop/data) include CloudPhysics storage and Twitter cluster 52. The loader verifies file hashes and reads only logical block number or object ID in file order. It ignores future-access metadata. The trace replay treats reads and writes alike, ignores sizes, and measures object misses. It is not a production storage simulation. No raw traces are redistributed.

Misses over the final eight windows per source (32,768 requests each, lower is better). The frozen comparator uses only the first eight windows. The online selector can learn after each subsequent window.

|Method|CloudPhysics|Twitter|
|---|---:|---:|
|LRU|29,471|18,987|
|Segmented LRU|29,112|18,405|
|ARC|28,814|18,396|
|CAR|28,819|18,300|
|Frozen selection|29,167|18,091|
|Persistent selection|29,156|18,091|
|Persistent with bounded key history|29,410|18,288|

[Per-window decisions](trial/report.json) · [Controls](controls.json) · [Paired comparisons](summary.json)

The first selector retains statistics for every observed key. After seeing those results we tested a separate bounded version with at most 64 resident and 64 ghost keys per candidate, like the key-count limit of [ARC](https://www.usenix.org/conference/fast-03/arc-self-tuning-low-overhead-replacement-cache) and [CAR](https://www.usenix.org/conference/fast-04/car-clock-adaptive-replacement). Implementations are local, with integer target changes. Key counts do not equal memory bytes. The selector also incurs extra evaluation cost. The bounded Twitter difference vs CAR averaged −1.5 misses per window, with an exploratory paired bootstrap interval of −9.5 to +6.875. Only eight windows per trace, autocorrelation and post-hoc comparisons limit interpretation. Persistent selection improved on freezing by only 11 misses on CloudPhysics and zero on Twitter. No general advantage demonstrated. These counts cannot be compared directly with the previous simulated cost reductions.

## Can the engine improve its own architecture?

[self_study.py](self_study.py) inspects syntax without running the inspected text. It searches for prefix slices on function calls and consults the documented equivalences of two allowed heap operators. It located the ranking site in discover.py, proposed both alternatives and rejected nlargest on a counterexample. nsmallest matched 60 generated cases and all 192 full queries from 16 logs × four views × three limits. The unfiltered ranking path was tested with finite scores. Negative limits fall back to the existing implementation. No code was installed automatically.

[Timing and decisions](self.json) show 5.07× faster isolated top-three selection for 20,000 synthetic values but 1.01× for the full search on the existing index. This is a bounded implementation suggestion. The operator family and oracle were supplied. No evidence yet of independent high-level architecture invention. Keep the original search and profile vector scoring next.

## Replay

Use Python 3.12, spaCy 3.7.5 with en_core_web_sm 3.7.1, scikit-learn, NumPy and pytest. From this directory export PYTHONPATH=.. and use a clean run copy with the archived result JSON files moved aside. For self-study regenerate ../output/sources.json following the parent README. The trace runner needs only Python's standard library and ../provenance.json.

```sh
set -e
export PYTHONPATH=.. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
for name in cloudPhysicsIO.csv twitter_cluster52.csv; do
  curl -fSL "https://raw.githubusercontent.com/1a1a11a/libCacheSim/develop/data/$name" -o "$name"
done
curl -fSL https://www.gutenberg.org/cache/epub/6435/pg6435.txt -o operations.txt
python knowledge.py graph.json operations.txt ../history.json
python episodes.py trial
python controls.py
python audit.py
python self_study.py self.json
python -m pytest -q test_evolution.py ../test_open.py
```

The original book download SHA-256 was 1f504a9abe674ee616f13bf1db66ec25cbb1be0ff5fd9bfe70ab8593aa08a3b2. Book text and local JSONL frames are excluded. The first role test disabled lemmatization in its fixture, yielding empty lemmas. Aligning the fixture with the running model fixed it. Eleven tests passed. Two complete replay runs produced identical policies, choices and miss counts. A lint cleanup changed the source hash and therefore the configuration fingerprint. The archived report uses the final source. Timing varies.
