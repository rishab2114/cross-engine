# Stop expanding Cross Engine for now

The pilot missed the precommitted continuation threshold. The two context selectors and the fixed baseline tied in all 30 cases when their best development rule was evaluated. Both language-model sizes selected the fixed rule on both tasks.

| Portfolio, Qwen2.5 1.5B | NASA cache misses, 61,440 requests | OR-Library bins, 15 instances |
|---|---:|---:|
| Cross Engine facets | 21,059 | 3,171 |
| Flat retrieval | 21,059 | 3,171 |
| Fixed rule | 21,059 | 3,171 |
| Random portfolios, mean of 100 | 21,059 | 3,171.68 |

[Audit](audit.json) · [Per-case results](results.json) · [Prompts and proposals](proposals.json) · [Smaller-model screen](screening_audit.json)

After evaluating the locked portfolios, we tested every rejected 1.5B rule separately. Every generated rule lost to the fixed baseline on total loss. At best, a flat-retrieval cache proposal produced 21,244 misses and a Cross Engine packing proposal used 3,189 bins. The development selector did not hide a better rule within either portfolio. This is a post-selection diagnostic. [Rejected rules](rejected.json)

I chose the local model, tasks and executable rule language. The strongest runnable model used here was 1.5B. The original question about a strong contemporary LLM and more independent problem families remains open. This evidence supports freezing architecture expansion. It leaves the wider research hypothesis open.

[Criteria frozen before scoring](PLAN.md). This experiment tests the present Cross Engine context selector and a flat TF-IDF selector with identical model, prompts apart from references, source library, two reference slots, generation cap and evaluator. Actual prompt token counts differ with the retrieved text. Both portfolios have a fixed baseline plus up to three unique generated rules. Repeated and positively scaled rules use a proposal slot. There is no rationale requirement.

The rules use the existing weighted-score language. Both arms receive only task and rule definitions plus excerpts. They do not see development or evaluation outcomes. Five cases select each policy. The same 15 evaluation cases score each policy, with lower totals better. The NASA August windows are separate from the previously tested windows but share a workload source. The packing cases are the larger published OR-Library binpack3 instances. These are two algorithmic tasks. They do not measure unrestricted invention or scientific discovery.

The Cross Engine retrieval arm uses a problem-facet hit followed by method-facet retrieval using that hit's text. The flat arm searches the entire same library once. The two-hop variant restricts both retrieval steps to catalogue clusters, as in the prior explorer. On these two queries that variant returned tokenization and calibration rather than direct task evidence. Flat retrieval included one relevant cache-eviction source and otherwise had marginal matches. This was assessed after freezing, and references were retained as returned.

## Reproduction

Use Python 3.12, llama-cpp-python 0.3.38 and the existing open-discovery dependencies. Model artifact is Qwen2.5-1.5B-Instruct Q4_K_M from Hugging Face with hash 6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e. Also screened Qwen2.5-0.5B-Instruct with hash 74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db. Set PYTHONPATH to include the open_discovery and open_discovery/evolution folders and the parent discovery_benchmark and exploration folders. Generate sources.json using the prior open discovery instructions. Download binpack3.txt from OR-Library and NASA_access_log_Aug95.gz from the Internet Traffic Archive. Input hashes are checked by the scorer. The experiment stores only offsets, costs and selected rules from the benchmarks.

```sh
python decision.py propose /path/to/model.gguf /path/to/sources.json fresh-proposals.json
python decision.py score fresh-proposals.json nasa.gz binpack3.txt fresh-results.json
python audit.py fresh-results.json
python -m pytest -q test_decision.py
```

Two focused tests passed. The first screen launch missed one import path and stopped before inference. The retried setup used the existing modules. The larger download was resumed and verified against the published SHA-256.
