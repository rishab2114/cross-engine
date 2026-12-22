# AIR discussion walkthrough

## One case from the run

1. Open the recorded cache prompts. Both arms used Qwen2.5 1.5B. Flat retrieval supplied a cache-eviction reference. The Cross Engine facet path retrieved tokenization references. Each arm had three proposal slots. [Prompts and generated rules](https://github.com/rishab2114/cross-engine/tree/53adc4a01e71c41f6bfb149939ac9c485f45beef/experiments/phase2/discovery_benchmark/decision/proposals.json)
2. Look at the three proposed Cross Engine vectors, `[-4,4,-4]`, `[-3,3,-3]` and `[-2,2,-2]`. They are positive scalar multiples and represent one distinct rule. The selector used five development windows and kept the frequency anchor.
3. Inspect the held-out results. For the first cache window, both arms and the anchor incurred 1,315 misses. Over 15 windows, each incurred 21,059 misses. In the diagnostic, the generated Cross Engine rule incurred 23,942 misses. The wider 30-case pilot also includes a separate packing task. [Loss matrices](https://github.com/rishab2114/cross-engine/tree/53adc4a01e71c41f6bfb149939ac9c485f45beef/experiments/phase2/discovery_benchmark/decision/results.json) · [Rejected rules](https://github.com/rishab2114/cross-engine/tree/53adc4a01e71c41f6bfb149939ac9c485f45beef/experiments/phase2/discovery_benchmark/decision/rejected.json)

## Recheck the stored scores

From a checkout of the experimental revision, run this from the repository root. It recomputes the selection and comparison checks against the stored loss matrices. It requires Python's standard library. The full replay also regenerates proposals and reruns raw inputs using the instructions in the experiment report.

```sh
python experiments/phase2/discovery_benchmark/decision/audit.py \
  experiments/phase2/discovery_benchmark/decision/results.json
```

Expected output includes `continue_expansion: false` and totals of 21,059 cache misses and 3,171 bins for each of the three arms. [Full replay instructions](https://github.com/rishab2114/cross-engine/tree/53adc4a01e71c41f6bfb149939ac9c485f45beef/experiments/phase2/discovery_benchmark/decision)

## Discussion prompts

- Which AIR problem has independently checkable outcomes and room for a useful transfer from another field?
- Where should human reviewers intervene when evidence supports an analogy but leaves its assumptions unresolved?
- What result would justify adding structured composition to the workflow?
