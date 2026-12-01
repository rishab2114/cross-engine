
## 1 Dec 2026: runner-reported detail caveats (main run)
- `tran08__RN`: ideas 4–30 have terse test/disconfirming text (14 of 30 ideas are under 400 characters as JSON).
- `tran13__RN`: ideas 21–30 are terser (2 of 30 are under 400 characters).
- **Decision:** both outputs stay as generated. They are valid: 30 ideas each, every concept pair present, no placeholders.
- **Why not regenerate:**
  - The primary outcome is measured on the concept pair, not the prose.
  - Re-rolling only outputs that look weaker would select generations by their content, for one method only.
- **Effect:** the caveat applies only to the secondary hypothesis-level analysis, which reads the text. It will be reported there.

## 1 Dec 2026: hash-seed dependence of displayed G/P paths (Biomed handoff check)
- **Check.** All 80 frozen main-run G/P generation prompts were rebuilt under `PYTHONHASHSEED` 1 and 2 and compared with the frozen job files:
  - 71/80 (seed 1) and 73/80 (seed 2) were byte-identical to the frozen files.
  - 10 prompts differed between the two seeds.
- **What differed.** In every case the **candidate pairs and their order were identical**. Only the displayed best path and the evidence ids of 1–2 candidates with exactly tied path scores changed.
- **Cause.** `graph.path_score` iterated over set intersections and sorted by score alone.
- **Effect on the main run.** None on the primary outcome.
  - That outcome is measured on the concept pairs, and ingest reads the frozen candidates from the job sidecars (`llm.read_meta`).
  - The frozen job files remain the record. The 10 affected prompts cannot be rebuilt byte-for-byte from the code.
- **Fix, for future runs only.**
  - Intersections are now iterated in sorted order, and paths are sorted by `(-score, path)`.
  - The regression test `tests/test_graph_determinism.py` fails without the fix and passes with it.
  - Frozen jobs are never rebuilt, so no main-run artifact changes.
