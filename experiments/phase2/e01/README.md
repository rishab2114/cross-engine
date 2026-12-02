# E01: source-to-certified-task trace (PROVISIONAL)

This is the T1 trace of the Phase 2 plan: one known scheduling relation, followed from its source to a solver-certified task. It is a positive availability control, not a discovery. Development only; CPU; $0.

Run it with `python experiments/phase2/e01/e01_trace.py`. It needs `ortools`; version 9.15.6755 was used.

| Artifact | Content |
|---|---|
| `source_record.json` | Kreter, Rieck & Zimmermann, EJOR 251(2):387–403 (OpenAlex W2178475976, DOI 10.1016/j.ejor.2015.11.021). **Date discrepancy:** OpenAlex gives 2015 (online, 28 Nov 2015) while the journal issue is 2016. It is recorded, not resolved; the paper is pre-2020 under either date. **The paper is closed access with no abstract, so the only verified span is the title.** |
| `mechanism.json` | RCPSP/max-cal: renewable resources, general temporal constraints (minimum and maximum lags) and calendars. Each element is tagged with its evidence basis. Assumptions A1–A3 (interruptible only by breaks, resources released during breaks, makespan objective) are **not verified against the paper text**. |
| `instance.json` | 6 activities, 1 resource with capacity 2, horizon 30, weekend-style breaks, 5 minimum lags and 1 maximum lag. |
| `certificate.json` | CP-SAT (1 worker, seed 0): **OPTIMAL, makespan 15, lower bound 15.** An independent checker, which does not use the solver model, finds 0 violations. A checker self-test confirms it rejects work in a break, a maximum-lag violation and a capacity overload. Includes the instance and mechanism hashes. |
| `evaluation.json` | Optimal makespan with each mechanism element removed: no calendars 10, no maximum lags 12, neither 10, full 15. **Both elements bind on this instance.** |

**What this shows:** the source → mechanism → task → certificate path is executable and checkable at no cost.

**What it does not show:** anything about the paper's own models, algorithms or results, or that the mechanism record is faithful to the paper. That needs the queued human source-span review against the full text.

**Next steps:**
- Human span review: confirm A1 and A2 against the paper.
- A second trace from a transport source.
- Hand the instance format to GRAPH's scheduling interface as a versioned artifact.
