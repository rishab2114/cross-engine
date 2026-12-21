# Open discovery pilot • 21 December 2026

This is a separate development experiment. User objectives are optional. No default engine, benchmark, learned checkpoint or corpus was replaced.

## What ran

[Alien](https://github.com/alejandrohdez00/alien-space-of-science/tree/a55d660de75c99afe9e0948781cdb828fe3798eb) at a55d660de75c99afe9e0948781cdb828fe3798eb, released [models](https://huggingface.co/alejandrohdez/alien-models) and [catalogue](https://huggingface.co/datasets/alejandrohdez/alien-data). The coherence file timed out and failed the initial hash check. Recovered the missing range and checked all used model files against manifest b0f8551c85de660acdd3aaa4493bd703023fe016a001e0a1082fe179902135eb. Official CPU sampler, seed 42, beta 0.7, 1,000 sequences, 976 distinct triplets. The permutation test passed. [Full ranked IDs and top ten scores](alien_receipt.json) · [log](official.log). No paid reconstruction or new LLM extraction. No claim about novelty.

The top triplet was 36, 161, 162 (text provenance, confidence calibration, conformal prediction). One human interpretation for Cross Engine is to calibrate extraction uncertainty separately by source provenance, then check how often reference roles fall outside prediction sets on new documents. Distribution shift makes coverage uncertain. This is a research question.

[Explorer](discover.py) indexed 273 cluster summaries, 100 Python docstrings from functools, heapq and statistics, and 16 paragraphs selected by failure-related terms from AGENT_DISCUSSION.md at 88809dda. Python input is parsed without execution. Other documents use line offsets. The 82,255 released assignment records are searched for cache cues separately. Cluster summaries are model-derived and require source checking. Code and log units are contextual excerpts rather than complete semantic decompositions.

Four lexical TF-IDF views use concept, context, method and problem text. The latter two rely on clause heuristics. Two-hop searches from software and memory produced 313 analogy and 68 gap paths, including 56 memory prompts. [Review references and matched phrases](provenance.json). We retained 976 random candidate draws separately. Random draws may repeat. Optional objective scores annotate the search paths without pruning. The generated questions are templates. For instance a failed quote attribution record was associated with trajectory learning and sequential decision making. No demonstrated solution or independent proposal evaluation. Do not interpret path counts as discovery quality.

## Executable test

I selected cache management as the first application and supplied four operations. The cache adapter finds lexical cues and enumerates pairs and triples by multiplication. It does not derive programs from arbitrary language. The official triplet ranking and this adapter are independent. No evidence that Alien caused the benchmark improvement. The first exploratory cue search matched a negated comparison, so the adapter looks for cache context and deprioritizes some contrast terms. This remains fallible. Cost and frequency share the same top source, so the winning development combination is not independent multi-paper evidence.

Each stream has 800 requests, 96 possible equal-size keys, 16 resident slots, and fixed per-key miss costs sampled from 1, 2, 4 and 16. Evict the lowest score. Candidate ingredients are inverse age, cumulative request count, observed cost and exponentially decayed frequency (32-request half-life). Counts and history persist after eviction. All policies see the same requests. Outcomes are [total miss cost, misses]. CPU and metadata costs are separate. The four regimes are skewed stationary, shifting active sets, scans interleaved with hot keys and uniform traffic.

1. [First run](output/summary.json) and [all streams](output/trial.json). Select the best of ten compositions and five controls on seeds 0–7 for each regime. On seeds 100–131, cost × frequency averaged 2,193.75 vs 2,161.62 for cost alone despite fewer misses. The shift penalty was 539.5 per stream.
2. [Follow-up](revised.json). After inspecting shift failures, test cost × decayed frequency on seeds 500–531. An initial FIFO list/tuple mismatch stopped execution. Normalized the policy type and added a regression test. Shift cost improved by 321.06 vs cost alone, but mean cost across regimes rose by 57.64.
3. [Online adaptation](online.json). I added a controller that keeps three shadow caches and uses their discounted observed costs (64-request half-life) to select an eviction rule before the next observation. One live cache never swaps in shadow contents. Seeds 1000–1031 per regime. Mean cost 1,941.04 vs 2,082.58 for cost alone, a 6.8% reduction. The paired 95% bootstrap interval for the difference was −163.52 to −119.08 cost units (2,000 draws over 32 seed blocks). Uniform traffic showed no clear gain. [Timing](cost.json) on four streams over five repetitions gave 3.99× the median process CPU time. Shadow states also consume memory. The timings include Python instrumentation and exclude real I/O.

All three runs reuse the same synthetic generator with new seeds. The controller updates cost estimates within a stream only. No autonomous code rewriting, no real traces and no demonstrated general discovery advantage. Next compare against established adaptive cache policies on independent traces with a matched metadata budget and wall-clock cost.

## Reproduce

Use Python 3.12 with NumPy, scikit-learn, PyTorch CPU 2.8, pytest and upstream sampler dependencies. Set ALIEN to the pinned upstream checkout and CATALOG to papers/clusters_80.json. Place the model manifest and non-temporal model directories under models/. Use a fresh output name. The checked-in history snapshot fixes the log input. No model weights, author bank or paper text included.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
bash alien_run.sh
bash bench.sh fresh
python followup.py fresh/trial.json fresh-follow.json
python online.py fresh-online.json
python overhead.py
python -m pytest -q test_open.py
```

Omit --cache in bench.sh to explore without the software experiment. Add --objective "your objective" for optional per-facet scores. pack.py exports compact receipts in a fresh working directory. All six tests passed. With the same sampler output, the five explorer files reproduced byte for byte after the policy refactor.
