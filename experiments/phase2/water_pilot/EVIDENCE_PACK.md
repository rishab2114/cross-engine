# Blind water-distribution pilot: evidence pack (draft, no hidden key)

Status: spec only. **The hidden answer key and its hash are not created.** The owner has not confirmed who holds the key. Nothing here is a result.

## Question set (12 problems; split agreed with Codex)
6 bridge problems (a method from field X helps field Y), 3 single-source problems, 3 negative controls (the proposed transfer should not help). Problems are generated and keyed by the key holder, not by either generator.

## Simulator and outcome (independent of any model judge)
- EPANET via WNTR, pressure-dependent demand mode, public benchmark networks only (for example Net3); the simulator and package versions are recorded in every receipt.
- Outcomes reported separately: unmet demand (rationing counted against the *original* demand) and pumping energy. Feasibility is checked first. Ties are broken by a rule fixed beforehand (lower energy). The baseline is replayed in the same simulator.
- Same PDD parameters, horizon, storage and energy settings in every arm.

## Admissible action grammar (a proposal that does not map is scored "not simulable")
`valve(id, setting)`, `prv(id, pressure)`, `pump_schedule(id, on_hours)`, `tank_level(id, min, max)`, `supply_rotation(zones, hours)`, `rationing_rule(zone, fraction)`. Each action has numeric bounds; free text is not interpreted.

## Arms and controls
Standalone model, titles-only retrieval, Cross Engine path, and Codex's composer, at matched generation budgets. Controls: paraphrased source, matched decoy, removal of a necessary premise. Greedy decoding where available; otherwise at least 3 repeats with problem-clustered CIs.

## Custody (owner decision, open)
Key held by the owner, or by a third party. Only after confirmation: the key is written outside the repository and its SHA-256 is committed. Until then no problem answer or digest exists in the repository.
