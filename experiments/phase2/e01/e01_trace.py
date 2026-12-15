"""E01: one source-to-certified-task trace (Phase 2, T1). PROVISIONAL, development only, $0, CPU.

Source: Kreter, Rieck & Zimmermann, "Models and solution procedures for the resource-constrained project
scheduling problem with general temporal constraints and calendars", EJOR 251(2):387-403.
OpenAlex W2178475976, DOI 10.1016/j.ejor.2015.11.021. It is a positive availability control (a known
relation), not a discovery.

Pipeline (every artifact versioned in this directory):
  source_record.json  -> what the source verifiably says (here: title + metadata only; closed access)
  mechanism.json      -> the mechanism as a typed record, each element tagged with its evidence basis
  instance.json       -> a small RCPSP/max-cal instance built from the mechanism
  certificate.json    -> CP-SAT solve (optimal makespan + proof status) and an independent checker's verdict
  evaluation.json     -> does the mechanism matter? the same instance without calendars / without max lags

Usage: python experiments/phase2/e01/e01_trace.py
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from ortools.sat.python import cp_model
import ortools

HERE = Path(__file__).resolve().parent

SOURCE = {
    "openalex_id": "W2178475976", "doi": "10.1016/j.ejor.2015.11.021",
    "title": "Models and solution procedures for the resource-constrained project scheduling problem with "
             "general temporal constraints and calendars",
    "authors": ["Stefan Kreter", "Julia Rieck", "Jürgen Zimmermann"],
    "venue": "European Journal of Operational Research", "volume": "251", "issue": "2", "pages": "387-403",
    "openalex_publication_year": 2015, "openalex_publication_date": "2015-11-28",
    "issue_year": 2016,
    "date_discrepancy": "OpenAlex dates the work 2015 (online first, 28 Nov 2015); the journal issue is 2016. "
                        "Under the Study 1 date rule OpenAlex publication_year decides window membership (pre-2020 "
                        "either way here), and the discrepancy is recorded, not resolved.",
    "access": "closed; no abstract in OpenAlex (checked 2 Dec 2026)",
    "verified_span": {"field": "title", "text": "resource-constrained project scheduling problem with general "
                      "temporal constraints and calendars"},
    "human_source_span_review": "queued: the mechanism details below need checking against the paper text",
}

MECHANISM = {
    "problem_class": "RCPSP/max-cal",
    "elements": [
        {"id": "renewable_resources", "statement": "activities consume renewable resources with fixed capacity",
         "basis": "title (resource-constrained project scheduling)"},
        {"id": "general_temporal_constraints",
         "statement": "minimum and maximum time lags between activity start times (S_j - S_i >= delta_ij, delta may be negative)",
         "basis": "title (general temporal constraints) + standard definition; exact form NOT verified against the paper"},
        {"id": "calendars",
         "statement": "resources have break periods; an activity is processed only in working periods of its calendar "
                      "and is interrupted by breaks",
         "basis": "title (calendars) + standard definition; whether activities may be interrupted, and whether resources "
                  "stay engaged during breaks, is NOT verified against the paper (assumption A1, A2)"},
    ],
    "assumptions": {
        "A1": "activities are interruptible by calendar breaks but not voluntarily (no idle working period inside an activity)",
        "A2": "resources are released during breaks",
        "A3": "objective: minimise project makespan",
    },
}

# small instance: 6 activities, 1 renewable resource (capacity 2), horizon 30, weekend-style breaks
INSTANCE = {
    "horizon": 30, "capacity": 2,
    "breaks": [5, 6, 12, 13, 19, 20, 26, 27],  # non-working periods of the (single) calendar
    "activities": {"A": {"d": 3, "r": 1}, "B": {"d": 4, "r": 1}, "C": {"d": 2, "r": 2},
                   "D": {"d": 3, "r": 1}, "E": {"d": 2, "r": 1}, "F": {"d": 1, "r": 1}},
    # (i, j, delta): S_j - S_i >= delta ; a negative delta on (j, i) encodes a maximum lag
    "lags": [["A", "C", 3], ["B", "D", 4], ["C", "E", 2], ["D", "F", 3], ["E", "F", 2],
             ["D", "B", -6]],  # maximum lag: S_D - S_B <= 6
}


def solve(inst, use_calendar=True, use_max_lags=True):
    T, cap = inst["horizon"], inst["capacity"]
    work = [t for t in range(T) if not (use_calendar and t in inst["breaks"])]
    m = cp_model.CpModel()
    S, C, x = {}, {}, {}
    for a, p in inst["activities"].items():
        S[a] = m.NewIntVar(0, T - 1, f"S_{a}")
        C[a] = m.NewIntVar(1, T, f"C_{a}")
        for t in range(T):
            x[a, t] = m.NewBoolVar(f"x_{a}_{t}")
            if t not in work:
                m.Add(x[a, t] == 0)
            ge = m.NewBoolVar(""); lt = m.NewBoolVar("")
            m.Add(S[a] <= t).OnlyEnforceIf(ge); m.Add(S[a] > t).OnlyEnforceIf(ge.Not())
            m.Add(C[a] > t).OnlyEnforceIf(lt); m.Add(C[a] <= t).OnlyEnforceIf(lt.Not())
            if t in work:  # A1: inside [S, C) every working period is worked
                m.AddBoolAnd([ge, lt]).OnlyEnforceIf(x[a, t])
                m.AddBoolOr([ge.Not(), lt.Not()]).OnlyEnforceIf(x[a, t].Not())
            else:
                pass
        m.Add(sum(x[a, t] for t in range(T)) == p["d"])
        # start and completion fall on worked periods
        for t in range(T):
            m.Add(S[a] != t).OnlyEnforceIf(x[a, t].Not()) if t in work else m.Add(S[a] != t)
            if t + 1 <= T:
                last = x[a, t]
                m.Add(C[a] != t + 1).OnlyEnforceIf(last.Not())
    for t in work:
        m.Add(sum(p["r"] * x[a, t] for a, p in inst["activities"].items()) <= cap)
    for i, j, d in inst["lags"]:
        if d < 0 and not use_max_lags:
            continue
        m.Add(S[j] - S[i] >= d)
    mk = m.NewIntVar(0, T, "makespan")
    m.AddMaxEquality(mk, list(C.values()))
    m.Minimize(mk)
    sv = cp_model.CpSolver()
    sv.parameters.num_search_workers = 1
    sv.parameters.random_seed = 0
    st = sv.Solve(m)
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return {"status": sv.StatusName(st)}
    sched = {a: {"start": sv.Value(S[a]), "end": sv.Value(C[a]),
                 "worked": [t for t in range(T) if sv.Value(x[a, t])]} for a in inst["activities"]}
    return {"status": sv.StatusName(st), "makespan": sv.Value(mk), "bound": sv.BestObjectiveBound(), "schedule": sched}


def check(inst, res, use_calendar=True, use_max_lags=True):
    """Independent checker: verifies the schedule against the instance without using the solver model."""
    errs = []
    brk = set(inst["breaks"]) if use_calendar else set()
    for a, p in inst["activities"].items():
        s = res["schedule"][a]
        w = s["worked"]
        if len(w) != p["d"]:
            errs.append(f"{a}: worked {len(w)} != duration {p['d']}")
        if any(t in brk for t in w):
            errs.append(f"{a}: works in a break")
        if w and (w[0] != s["start"] or w[-1] + 1 != s["end"]):
            errs.append(f"{a}: start/end do not match worked periods")
        expect = [t for t in range(s["start"], s["end"]) if t not in brk]
        if w != expect:
            errs.append(f"{a}: idle working period inside activity (violates A1)")
    for t in range(inst["horizon"]):
        use = sum(p["r"] for a, p in inst["activities"].items() if t in res["schedule"][a]["worked"])
        if use > inst["capacity"]:
            errs.append(f"t={t}: resource use {use} > capacity")
    for i, j, d in inst["lags"]:
        if d < 0 and not use_max_lags:
            continue
        if res["schedule"][j]["start"] - res["schedule"][i]["start"] < d:
            errs.append(f"lag {i}->{j} >= {d} violated")
    if max(s["end"] for s in res["schedule"].values()) != res["makespan"]:
        errs.append("makespan mismatch")
    return errs


def checker_self_test(res):
    """The checker must reject deliberately broken schedules (a checker that never fails certifies nothing).

    Each case must be rejected FOR ITS TARGETED RULE: a case only counts if the checker reports the named
    error, not merely some error caused by a side effect of the edit (code review #10)."""
    import copy

    def rejected_for(bad, needle):
        return any(needle in e for e in check(INSTANCE, bad))

    out = {}
    bad = copy.deepcopy(res)  # 1) move one worked period of the first activity into a break
    a = next(iter(bad["schedule"]))
    bad["schedule"][a]["worked"][-1] = INSTANCE["breaks"][0]
    out["work_in_break_rejected"] = rejected_for(bad, f"{a}: works in a break")
    bad = copy.deepcopy(res)  # 2) violate the maximum lag S_D - S_B <= 6 (encoded as lag D->B >= -6)
    bad["schedule"]["D"]["start"] = bad["schedule"]["B"]["start"] + 7
    out["max_lag_violation_rejected"] = rejected_for(bad, "lag D->B >= -6 violated")
    bad = copy.deepcopy(res)  # 3) overload the resource: put every activity's work in one period
    for s in bad["schedule"].values():
        s["worked"] = [0] + s["worked"][1:]
    out["capacity_violation_rejected"] = rejected_for(bad, "t=0: resource use")
    return out


def sha(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def main():
    files = {"source_record.json": SOURCE, "mechanism.json": MECHANISM, "instance.json": INSTANCE}
    for name, obj in files.items():
        (HERE / name).write_text(json.dumps(obj, indent=1, ensure_ascii=False))
    full = solve(INSTANCE)
    errs = check(INSTANCE, full)
    cert = {"provisional": True, "solver": f"OR-Tools CP-SAT {ortools.__version__}, 1 worker, seed 0",
            "instance_sha256": sha(INSTANCE), "mechanism_sha256": sha(MECHANISM),
            "status": full["status"], "makespan": full.get("makespan"), "lower_bound": full.get("bound"),
            "optimality_proven": full["status"] == "OPTIMAL" and full.get("bound") == full.get("makespan"),
            "independent_check_errors": errs, "checker_self_test": checker_self_test(full),
            "schedule": full.get("schedule")}
    (HERE / "certificate.json").write_text(json.dumps(cert, indent=1))
    ev = {"provisional": True}
    for name, kw in (("no_calendars", {"use_calendar": False}), ("no_max_lags", {"use_max_lags": False}),
                     ("neither", {"use_calendar": False, "use_max_lags": False})):
        r = solve(INSTANCE, **kw)
        ev[name] = {"status": r["status"], "makespan": r.get("makespan"),
                    "check_errors": check(INSTANCE, r, **kw) if "schedule" in r else None}
    ev["full"] = {"status": full["status"], "makespan": full.get("makespan")}
    ev["reading"] = ("The mechanism matters on this instance if removing calendars or maximum lags changes the optimal "
                     "makespan. This shows the trace is executable end to end; it says nothing about the paper's "
                     "algorithms or results.")
    (HERE / "evaluation.json").write_text(json.dumps(ev, indent=1))
    print(json.dumps({k: v for k, v in cert.items() if k != "schedule"}, indent=1))
    print(json.dumps(ev, indent=1))


if __name__ == "__main__":
    main()
