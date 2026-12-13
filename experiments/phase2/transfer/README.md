# Hidden methodology retrieval and computational transfer · 13 December 2026

Development work on top of 0737a9a. [Design and follow-up](PLAN.md). No new main measurements, sealed labels, model training or external reviewer contact. These are separate retrieval and constructed reasoning experiments. The solver example was authored here and did not emerge from the retrieval rankings.

## 1–3. Hidden source, mechanism and structure

[Receipt](mir.json). Used only the development CSV from [MIR](https://github.com/Anikethh/Methodology-Inspiration-Retrieval/tree/5a793828a6894856123819cefa637b3e21bd5477), [ACL 2025 paper](https://arxiv.org/abs/2506.00249), extending [MultiCite by Lauscher et al.](https://aclanthology.org/2022.naacl-main.137/). Original MIR contributions CC BY 4.0. MultiCite-derived data CC BY-NC 2.0. Paper text retains upstream rights. Noncommercial research evaluation. Follow the upstream LICENSE and THIRD_PARTY_NOTICES.md. Only derived metrics and identifiers included here.

1,004 citation rows collapse to 210 proposal–work pairs for 86 distinct proposals. Of these pairs, 89 have both inspirational and non-inspirational citations, 19 only positive and 102 only negative. Mixed intents can be legitimate. Query is the first sentence of each proposal. No candidate identifier, citation text, intent or citing abstract supplied to rankers. This hides the source label but does not guarantee removal of solution terminology. All 179 candidate abstracts in the same pool. Modern encoder and no date filtering. This is a development comparison, not the official MIR protocol or a historical prediction.

|Approach|Recall@5|MRR|nDCG@10|Within-citation wins|
|---|---:|---:|---:|---:|
|BM25|.552|.428|.453|.507|
|BGE-small|.597|.538|.554|.543|
|BM25 + BGE RRF|.581|.530|.553|.540|
|Action cues|.018|.065|.056|.434|
|Structural cues|.011|.048|.043|.516|
|All four views RRF|.590|.446|.485|.495|

The primary panel credits any positive citation, covering 108 links in 68 queries. The other 18 have no positive target. Macro averages across queries. For ranking, unmarked works get no relevance credit although they may be useful. MRR and Recall@5 use candidate ID order for ties, nDCG averages ties. Within-citation wins compare marked sources against exclusively negative cited works, with half credit on ties and equal weight across the 40 eligible queries. Cues have many ties. They describe broad action and structure, without validated causal extraction. Do not promote them into equal-weight fusion.

Paired 10,000-draw proposal bootstrap BGE minus BM25 MRR +.110 [+.027,+.197], Recall@5 +.045 [−.038,+.126]. Exploratory, unadjusted, and shared candidate papers can induce dependence. Pure-positive sensitivity removes mixed pairs from evaluation after scoring. Only 16 queries remain. BGE MRR .324 vs .169 for BM25, but within-citation wins .385 on 13 queries. These results motivate evaluating BGE for finding candidate sources and a separate evidence verifier for choosing between plausible sources. The previous supplied-pair BM25 result asks a different question.

## 4–7. Assumptions, complementary interventions, independent checking and GRAPH

[Proposal, original grid and source mapping](schedule.json) · [Disjoint follow-up](followup.json). Imported GRAPH 416999f scheduling catalog definitions for renewable capacity, release and precedence. Catalog references PSPLIB (10.1016/S0377-2217(96)00170-1) and Hartmann and Briskorn (10.1016/j.ejor.2009.11.005). Source mappings remain unverified. Intervention equations below are deductions from the constructed model. They are not attributed to those papers.

Two jobs A and B require one identical slot each, last a and b positive integer periods without interruption and are ready at 0 and r ≥ 0. No setups, other work, costs or uncertainty. Compare capacity 1 vs 2 and release r vs 0. Write C for optimal time until both finish. Define extra savings as C(capacity only) + C(early only) − C(base) − C(joint). Positive means the interventions complement one another.

For independent jobs the four makespans are max(a,r)+b, max(a,r+b), a+b and max(a,b) respectively in base, capacity, early and joint order. With one slot, starting A at zero meets the work and release lower bounds. With two slots, both can start when ready. Substitution yields

    extra = max(0, min(a,r) − max(0,a−b))

If A must finish before B starts, added capacity cannot help and extra is zero. This exact identity explains why changing the order constraint matters.

* Initial prediction min(a,r) passed 54/54 equal-duration independent cases. Outside its assumptions it failed 48/54 precedence and 40/45 shorter-second cases. A longer second job preserved it in all 54. Example a=4, b=3, r=1 gives zero extra rather than one.
* Follow-up used larger first-job durations after deriving the revision. Exact predictions out of 144 were 96 for zero interaction, 54 for the original expression, 96 for the generalized expression ignoring order and 144 accounting for order. The typed rule has access to an extra known fact. This does not establish a general graph advantage.
* 414 + 288 distinct MILP solves within the respective grids, with cached repeats. GRAPH verified each witness. Separate Python enumeration of feasible integer starts independently verified each objective. Test code also checks the formula on 980 small inputs. Deterministic grids are not independent observations.
* Four potential transfers retain role maps and all candidates. Factory conditions are constructed compatible, computing has an unknown ability to move inputs earlier, construction includes a mandatory predecessor, and transport violates the original equal-duration assumption. The original-rule compatibility order happened to equal input order. No learned transfer, real-world feasibility or cross-domain superiority established.

[Prior-art screen](prior.json) records two SciSpace queries on December 13 and the first six results per query, including duplicates. Read abstracts for results 4 and 5 on the first and 1 on the second. Two-machine release-date makespan, dedicated-machine precedence and processing-time compression all have prior work. No exhaustive search or novelty claim. Treat the formula as a small validation example.

### Human review pending

Run python review.py prepare PRIVATE_FOLDER. Two sheets contain the same eight cases with randomized opaque codes and independently randomized order. Keep the key private. Withhold all outputs and formulas beyond what is printed in the packets. This masks arm names and results, not the differences in text. Grade each dimension separately from 1 (unsupported or poor) to 5 (strong), using NA when unavailable. Check role fidelity to the proposed target, sufficiency of assumptions, falsifiability, feasibility, relationship-level prior art and interest. Record evidence and reasons. Do not infer originality from absence of a search hit. Run python review.py check PRIVATE_FOLDER after independent completion. The checker validates fields, not reviewer independence. No human grades collected.

## 8. Research memory

Run python memory.py PRIVATE_DB.sqlite to import the receipts into a local SQLite ledger. Two imports returned the same 22 entries (4 hypotheses, 8 refutations, 7 supported within scope, 3 uncertain). Each claim is bound to a context and evidence digest. recall returns stale IDs separately, surfaces conflicting results and abstains for unknown contexts. Tests compare empty, populated, changed-source, contradictory and corrupted records. This is an offline handoff aid only. No autonomous research loop, self-training or demonstrated learning gain.

## Reproduce

Python 3.12.14, scipy 1.17, numpy 2.3.5, scikit-learn 1.8, networkx 3.7, rank-bm25 0.2.2 and the [earlier BGE setup](../pilot/README.md). Use the exact MIR and GRAPH commits listed above. Code prints JSON unless otherwise indicated. Do not overwrite saved receipts.

```sh
python mir.py /path/to/dev_chronological_df.csv /path/to/bge.onnx /path/to/bge.json
PYTHONPATH=/path/to/GRAPH/src python schedule.py
PYTHONPATH=/path/to/GRAPH/src python followup.py
```

From Cross Engine root, with src and GRAPH/src on PYTHONPATH, run python -m pytest -q tests experiments/audit_dec12/test_logic.py experiments/phase2/{pilot/test_pilot.py,facets/test_facets.py,transfer/test_transfer.py} in Bash. 83 passed with one plugin deprecation warning. GRAPH test skips when that dependency is absent. ONNX session emitted a telemetry device ID persistence warning and continued.

Next test should use independently authored problems with solution terms removed, compare retrieval on true cross-field matches and verify the proposed method's assumptions against cited passages. The original 60k engine rerun remains blocked on the frozen corpus. No claim of completing the full discovery roadmap.
