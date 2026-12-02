# Phase 2 T0 reuse inventory

2 December 2026. This answers §3 of `docs/PHASE2_PARALLEL_REUSE_PLAN.md`.

**How entries were checked.** Licence, release and size come from the Hugging Face model API (`/api/models/<id>`) on 2 Dec 2026 or from the Lacuna Research index. "Not verified" means the source could not be reached from this session: GitHub repositories outside this session's scope are refused by the API proxy. Nothing was downloaded or run.

## Inventory

| Resource | What it is | Release checked | Licence | Size / CPU cost | Fit for our task |
|---|---|---|---|---|---|
| **Alien Space of Science** ([arXiv 2603.01092](https://arxiv.org/abs/2603.01092); [Lacuna](https://lacuna.tiptreesystems.com/work/art_49c55e74a96879e152bca9992bb89c89)) | Coherence model (42.8M parameters) and availability model over 273 "idea atoms" from 16,068 LLM papers | HF `alejandrohdez/alien-models` @ `5339378763`, modified 2026-10-21 | MIT (HF tag). Code repository licence not verified here (GitHub refused) | 358 MB of weights. The upstream CPU smoke test already passed (1,000 candidates in 34 s) | **Architecture: reuse. Weights: no**, because they are calibrated to LLM-research atoms, not economics or transport. Alien-lite reuses the scoring and sampling design on our own atoms |
| **SPECTER2** (Singh et al., EMNLP 2023) | Scientific-document embeddings (citation-informed) | HF `allenai/specter2_base` @ `3447645e1d`, plus adapter `allenai/specter2` @ `2081559630` | Base: Apache-2.0. The adapter repository has no licence tag (check before redistributing) | 440 MB base + 3.6 MB adapter. CPU inference ≈ tens of ms per abstract, so 60k abstracts take a few CPU-hours | **High.** A direct replacement candidate for our LSA concept and abstract embeddings (see the shortlist) |
| **SciBERT** (Beltagy et al., EMNLP 2019) | Scientific-text encoder | HF `allenai/scibert_scivocab_uncased` @ `24f92d32b1` | No HF licence tag; repository licence not verified here | 880 MB | **Low.** SPECTER2 is built on SciBERT and is better suited to document similarity. Use it only as an ablation |
| **MultiVerS** (Wadden et al., NAACL-Findings 2022) ([Lacuna resource](https://lacuna.tiptreesystems.com/resource/dwadden-multivers/art_6ba40074bfe04c358bfbd0371f30e743)) | Claim verification (support / refute / not enough info) with rationale selection; code and checkpoints | `github.com/dwadden/multivers` (Lacuna index) | **MIT** (Lacuna metadata) | Longformer-large checkpoint (about 1.7 GB, to be confirmed). CPU inference is about 1–3 s per claim–abstract pair, so a few hundred items take minutes | **High, as an independent non-Claude check** on development hard negatives and positives (see the shortlist). Never a replacement for frozen J0 + D |
| **Qwen2.5-1.5B-Instruct** ([report](https://arxiv.org/abs/2412.15115)) | Small open-weight generative model | HF @ `989aa7980e`, modified 2024-09-25 | **Apache-2.0** | 3.1 GB. CPU generation is slow (several tokens per second) but feasible for about 100 short structured outputs | **Medium.** A second-family structured judge or atomizer for the dev set. Third choice |
| **LoRA / PEFT** | Parameter-efficient adaptation | Not checked (library) | PEFT is Apache-2.0 (not verified here) | Adaptation needs compute beyond free CPU at any useful scale | **Deferred** until T3. There is no training at this stage |
| **CFQ / SCAN** | Compositional-generalisation splits | Not checked | Not verified | Data only | Relevant only to the training study (T3/T4), not to discovery measurement |
| **L2D** (Zhang et al., NeurIPS 2020; [Lacuna](https://lacuna.tiptreesystems.com/work/learning-to-dispatch-for-job-shop-scheduling/version/art_e26fa57522d548b38db0f5fbd950c25b), 531 citations) | Neural dispatching policy for job-shop scheduling | `github.com/zcaicaros/L2D` (not verified: GitHub refused) | Not verified | Small GNN, CPU-feasible | **Low for E01.** It covers job-shop, not resource-constrained project scheduling with calendars and time lags. A free CPU solver (OR-Tools CP-SAT) is the right certificate for the E01 trace |

## Shortlist for a $0 CPU inference test (development only)
1. **SPECTER2, base + proximity adapter: embedding swap test.**
   - **Motivation:** the Phase 2 trace diagnostic (`experiments/phase2/trace/REPORT.md`) found that concept *similarity* is the strongest signal for which pairs are studied later (post-2019 AUC 0.84 with our LSA centroids), stronger than G's path score.
   - **Test:** rebuild the concept centroids from SPECTER2 abstract embeddings, on the same corpus and the same selection units, and rerun that diagnostic.
   - **Acceptance:** AUC and partner-percentile gains over LSA, with bootstrap CIs.
   - **Cost:** about 60k abstracts × CPU embedding, a few hours, $0.
   - **Isolation:** the frozen Study 1 engine is untouched; the test uses a separate cache under `experiments/phase2/`.
2. **MultiVerS: independent second-family check of the adjudicated reference labels.**
   - **Motivation:** every reference label so far comes from the same model family (JUDGE_REPAIR caveat).
   - **Test:**
     - Run MultiVerS on the **selection v2** positives and hard negatives only. The claim is "A is related to / affects B"; the evidence is the paper abstract.
     - Report agreement with the double-adjudicated labels, especially on hard negatives.
   - **Acceptance:** a description only, not a gate. Low agreement on hard negatives would strengthen the case for the J15 human sample.
   - **Cost:** about 200 pairs, minutes on CPU, $0.
   - **Caveat:** MultiVerS was trained on biomedical claims (SciFact), so a domain shift to economics and transport is expected. Its disagreements are prompts for human review, not a truth source.

Both tests need about 2 GB of downloads (Hugging Face is reachable from this session) and no API keys. They run only on development data and never touch the frozen main-run measurement.

## Decisions per component
| Component | Decision |
|---|---|
| Discovery selector (Alien-lite) | Build on our atoms, reusing Alien's design. Do not reuse the LLM-research weights |
| Embeddings | Test SPECTER2 against LSA (shortlist 1) |
| Independent evidence check | Test MultiVerS on development data (shortlist 2) |
| Generative judge or atomizer | Defer. Qwen2.5-1.5B is the fallback second family |
| E01 certificate | OR-Tools CP-SAT (free, CPU), not L2D |
| Training (LoRA, CFQ/SCAN) | Out of scope until T3, which needs owner approval for compute |
