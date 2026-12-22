"""Main-run outcome measurement (Amendment 8): frozen J0 + D, decisive-only C, S1/S2 sensitivity.

    python -m discovery.main_run search      # matcher A, both windows, every distinct pair (stops at the daily cap)
    python -m discovery.main_run jobs        # queue all work needed now: J0 on A/C lists, decisive C searches, J1 confirms
    python -m discovery.main_run status      # unit states, undetermined hits, queued work
    python -m discovery.main_run label       # data/labelled_main.jsonl (+ _S1, _S2); refuses undetermined hits unless --provisional

Primary rule (frozen manifest): a pair-window matches if J0 says match on A's list, or, after a completed A miss
(no_match or no_candidates), on C's list. S1: the primary match is confirmed by J1 on the same list. S2: S1, plus J1's
quote is verified in its cited paper and that paper is the one J0 cited. A hit is "no match before 2020 and a match in
2020-2024". C (and J1) run only where they can still change a hit under at least one rule; the hits are therefore the
same as running D everywhere. The decision logic is pure (`unit_state`, `hit`, `next_actions`) and tested on fixtures.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
from collections import Counter

from . import llm, manifest, s3
from . import openalex as oa
from .budget import est_tokens
from .contracts import SchemaError, parse_judgments
from .matchers import SEL, _fmt, search_A
from .study import (DATA, METHODS_LLM, idea_pair, jdump, jload, opaque_id, pair_key, questions, read_jsonl,
                    render_items, write_jsonl)

QSET = "main"
WINDOWS = ("pre2020", "post2019")
STORE = DATA / "main_candidates.json"
K_J0A, K_J0C, K_C, K_J1 = "main_J0_A", "main_J0_C", "main_C", "main_J1"
K_RJ = "main_J0_RJ"            # Amendment 8: second independent J0 run on a seeded 10% of judged A lists
RJ_SEED, RJ_FRACTION = "rejudge-1215", 0.10
PER_JOB = 12
AGENTIC_PER_JOB = 8
MAX_JOB_TOKENS = 30_000
MISS = ("no_match", "no_candidates")
RULES = ("primary", "S1", "S2")
MAX_ATTEMPTS = 3          # bounded retries per unit and job type; exhausted units are surfaced, never treated as misses
SHORT, RN_WANT = 10, 30


# ---------------------------------------------------------------- pure decision logic
def primary_state(f: dict) -> tuple[str, str | None]:
    """(state, reason) with state in match / nomatch / pending / error and reason in A / C / None."""
    a = f.get("A", "pending")
    if a == "match":
        return "match", None
    if a in ("pending", "error"):
        return a, "A"
    c = f.get("C")
    if c in (None, "pending"):
        return "pending", "C"
    if c == "error":
        return "error", "C"
    return ("match", None) if c == "match" else ("nomatch", None)


def matched_list(f: dict) -> str | None:
    """Which list produced the primary match ("A" or "C")."""
    if f.get("A") == "match":
        return "A"
    if f.get("A") in MISS and f.get("C") == "match":
        return "C"
    return None


def unit_state(f: dict, rule: str, concepts: tuple[str, str] | None = None) -> tuple[str, str | None]:
    """rule in primary / S1 / S2 (binding) or S3 (descriptive, Amendment 9; needs the pair's concept names)."""
    if rule == "S3":
        s, r = unit_state(f, "S2")
        if s != "match":
            return s, r
        return ("match", None) if s3.quote_strong(f["J1"].get("quote"), *concepts) else ("nomatch", None)
    s, r = primary_state(f)
    if rule == "primary" or s != "match":
        return s, r
    j = f.get("J1")
    if j is None:
        return "pending", "J1"
    if rule == "S1":
        return ("match", None) if j.get("match") else ("nomatch", None)
    j0_paper = f.get("A_paper") if matched_list(f) == "A" else f.get("C_paper")
    ok = bool(j.get("match") and j.get("quote_ok") and j.get("paper_id") is not None
              and str(j.get("paper_id")) == str(j0_paper))
    return ("match", None) if ok else ("nomatch", None)


def hit(pre: str, post: str) -> bool | None:
    if pre == "match" or post == "nomatch":
        return False
    if pre == "nomatch" and post == "match":
        return True
    return None


def next_actions(f_pre: dict, f_post: dict) -> set[tuple[str, str]]:
    """Minimal next work, as (window, "C" | "J1"), to settle every rule's hit for one pair.
    Cheap J1 confirmations first; with two pending C stages, the post-2019 one first."""
    out: set[tuple[str, str]] = set()
    for rule in RULES:
        (ps, pr), (qs, qr) = unit_state(f_pre, rule), unit_state(f_post, rule)
        if hit(ps, qs) is not None:
            continue
        cand = [(w, r) for w, s, r in (("pre2020", ps, pr), ("post2019", qs, qr))
                if s in ("pending", "error") and r in ("C", "J1")]  # errors are retried (bounded in jobs())
        if not cand:
            continue  # waiting on A, or stuck on an error
        j1 = [c for c in cand if c[1] == "J1"]
        if j1:
            out |= set(j1)
        elif len(cand) == 2:
            out.add(("post2019", "C"))
        else:
            out.add(cand[0])
    return out


# ---------------------------------------------------------------- data layer
def pairs() -> list[str]:
    return sorted({pair_key(*p) for r in read_jsonl(DATA / f"ideas_{QSET}.jsonl") if (p := idea_pair(r))})


def _store() -> dict:
    return jload(STORE) if STORE.exists() else {}


def search() -> None:
    """Matcher A for both windows of every distinct pair. Failed requests are recorded as errors and retried on
    the next run; the daily budget stop leaves the remaining units pending (never a miss)."""
    store, n = _store(), 0
    try:
        for pk in pairs():
            a, b = pk.split(" || ")
            for w in WINDOWS:
                k = f"A::{pk}::{w}"
                if k in store and store[k]["status"] == "ok":
                    continue
                try:
                    store[k] = {"status": "ok", "papers": search_A(a, b, w)}
                except oa.BudgetExceeded:
                    raise
                except Exception as exc:
                    store[k] = {"status": "error", "error": str(exc)[:300]}
                n += 1
                if n % 50 == 0:
                    jdump(STORE, store)
    except oa.BudgetExceeded as exc:
        print("stopped:", exc)
    jdump(STORE, store)
    print(f"A searched {n} units this run; {sum(1 for k in store if k.startswith('A::'))} A units stored")


def _job_outputs(kind: str):
    d = llm.JOBS / kind
    for p in sorted(d.glob("*.json")) if d.exists() else []:
        yield p, llm.JOBS / f"{kind}_out" / p.name


def _lists(store: dict, stage: str) -> dict:
    return {k.split("::", 1)[1]: v for k, v in store.items() if k.startswith(f"{stage}::")}


def _judged(kind: str, lists: dict, quote: bool) -> tuple[dict, dict]:
    """(unit -> latest valid judgment, unit -> {"attempts", "pending", "invalid"}).

    Every job a unit appears in is one attempt. An invalid output never yields a judgment, and a later valid
    attempt settles the unit; an earlier invalid one can never override it (C03/P1 recovery)."""
    out, track = {}, {}
    for p, op in _job_outputs(kind):
        idm = llm.read_meta(kind, p.stem)["id_map"]
        for u in idm.values():
            t = track.setdefault(u, {"attempts": 0, "pending": False, "invalid": 0})
            t["attempts"] += 1
            if not op.exists():
                t["pending"] = True
        if not op.exists():
            continue
        its = {u: {"windows": {u.rsplit("::", 1)[1]: lists[u]["papers"]}} for u in idm.values() if u in lists}
        try:
            llm.check_provenance(kind, p.stem, strict=True)
            out.update(parse_judgments(op.read_text(), idm, its, quote_judge=quote))
        except (SchemaError, llm.JobConflict, KeyError):
            for u in idm.values():
                track[u]["invalid"] += 1
    return out, track


def _needs_job(u: str, done: bool, track: dict) -> str:
    """"run" (first attempt or retry), "wait" (a job is pending), "done", or "exhausted"."""
    if done:
        return "done"
    t = track.get(u)
    if t is None:
        return "run"
    if t["pending"]:
        return "wait"
    return "run" if t["attempts"] < MAX_ATTEMPTS else "exhausted"


def _lookup(wid: str) -> dict:
    return _fmt([oa.get(f"works/{str(wid).rsplit('/', 1)[-1]}", {"select": SEL})])[0]


def _in_window(x: dict, w: str) -> bool:
    return bool(x.get("year")) and ((x["year"] <= 2019) if w == "pre2020" else (2020 <= x["year"] <= 2024))


def c_candidates(store: dict, count_rounds: bool = False) -> tuple[dict, dict]:
    """Parse C searcher outputs into C lists; returns the store and per-unit attempt tracking.

    Each candidate id is resolved by a free OpenAlex lookup. A failed lookup is kept as a retryable
    `lookup_error` (ids that resolved are kept); the unit only becomes `ok` once every id is resolved, and
    MAX_ATTEMPTS failed lookup rounds make it an `error` that the planner retries with a new search. An explicit
    `"error"` from the searcher is an error, never an empty list. A result with no `candidates` list is an error too
    (bug-hunt A1); only an explicit empty list is a genuine miss. Lookup rounds are counted only when `count_rounds`
    is set (the `jobs` command), so repeated read-only `status` calls cannot exhaust the retries (bug-hunt A5)."""
    track = {}
    for p, op in _job_outputs(K_C):
        idm = llm.read_meta(K_C, p.stem)["id_map"]
        for u in idm.values():
            t = track.setdefault(u, {"attempts": 0, "pending": False, "invalid": 0})
            t["attempts"] += 1
            if not op.exists():
                t["pending"] = True
        if not op.exists():
            continue
        try:
            llm.check_provenance(K_C, p.stem, strict=True)
            res = llm.parse_json(op.read_text())["results"]
        except Exception as exc:
            for u in idm.values():
                k = f"C::{u}"
                if store.get(k, {}).get("status") != "ok":
                    store[k] = {"status": "error", "error": f"invalid searcher output: {exc}"[:300], "job": p.stem}
            continue
        seen = {}
        for r in res:
            if r.get("item_id") in idm and r["item_id"] not in seen:
                seen[r["item_id"]] = r
        for iid, u in idm.items():
            k = f"C::{u}"
            prev = store.get(k, {})
            if prev.get("status") == "ok" or (prev.get("job") not in (None, p.stem) and prev.get("status") != "error"):
                continue
            if prev.get("job") == p.stem and prev.get("status") == "error" and "failed_ids" not in prev:
                continue  # an explicit error from this attempt stays an error (retried by a new search)
            r = seen.get(iid)
            if r is None:
                store[k] = {"status": "error", "error": "searcher omitted this item", "job": p.stem}
                continue
            if r.get("error"):
                store[k] = {"status": "error", "error": str(r["error"])[:300], "job": p.stem}
                continue
            if not isinstance(r.get("candidates"), list):
                store[k] = {"status": "error", "error": "searcher result has no candidates list", "job": p.stem}
                continue
            ids = [str(x).rsplit("/", 1)[-1] for x in r["candidates"][:3]]
            got = {x["id"]: x for x in prev.get("resolved", [])} if prev.get("job") == p.stem else {}
            failed = []
            for wid in ids:
                if wid in got:
                    continue
                try:
                    got[wid] = _lookup(wid)
                except Exception as exc:
                    failed.append(wid)
            w = u.rsplit("::", 1)[1]
            base = prev.get("lookup_rounds", 0) if prev.get("job") == p.stem else 0
            rounds = base + 1 if (count_rounds or base == 0) else base
            if failed:
                store[k] = {"status": "lookup_error" if rounds < MAX_ATTEMPTS else "error", "job": p.stem,
                            "failed_ids": failed, "resolved": list(got.values()), "lookup_rounds": rounds,
                            "queries": r.get("queries", []), "error": f"lookup failed for {failed}"}
            else:
                store[k] = {"status": "ok", "job": p.stem, "queries": r.get("queries", []),
                            "papers": [got[i] for i in ids if i in got and _in_window(got[i], w)]}
    return store, track


def facts(count_rounds: bool = False) -> tuple[dict, dict]:
    """unit -> facts (A, A_paper, C, C_paper, J1) from the store and the judge outputs; plus work tracking."""
    store = _store()
    store, c_track = c_candidates(store, count_rounds)
    jdump(STORE, store)
    A, C = _lists(store, "A"), _lists(store, "C")
    j0a, t0a = _judged(K_J0A, A, quote=False)
    j0c, t0c = _judged(K_J0C, C, quote=False)
    j1_lists, F = {}, {}
    for pk in pairs():
        for w in WINDOWS:
            u = f"{pk}::{w}"
            f = {}
            a = A.get(u)
            if a is None:
                f["A"] = "pending"
            elif a["status"] != "ok":
                f["A"] = "error"
            elif not a["papers"]:
                f["A"] = "no_candidates"
            elif u in j0a:
                f["A"] = "match" if j0a[u]["match"] else "no_match"
                f["A_paper"] = j0a[u].get("paper_id")
            else:
                st = _needs_job(u, False, t0a)
                f["A"] = "error" if st == "exhausted" else "pending"
            c = C.get(u)
            if c is not None:
                if c["status"] == "lookup_error":
                    f["C"] = "pending"
                elif c["status"] != "ok":
                    f["C"] = "error"
                elif not c["papers"]:
                    f["C"] = "no_candidates"
                elif u in j0c:
                    f["C"] = "match" if j0c[u]["match"] else "no_match"
                    f["C_paper"] = j0c[u].get("paper_id")
                else:
                    st = _needs_job(u, False, t0c)
                    f["C"] = "error" if st == "exhausted" else "pending"
            elif c_track.get(u, {}).get("pending"):
                f["C"] = "pending"
            ml = matched_list(f)
            if ml:
                j1_lists[u] = (A if ml == "A" else C)[u]
            F[u] = f
    j1, t1 = _judged(K_J1, j1_lists, quote=True)
    for u, f in F.items():
        if u in j1:
            f["J1"] = j1[u]
    work = {"t0a": t0a, "t0c": t0c, "t1": t1, "tc": c_track, "j1_lists": j1_lists, "A": A, "C_lists": C,
            "j0a": j0a, "j0c": j0c, "j1": j1}
    return F, work


def in_rejudge_sample(u: str) -> bool:
    """Stable membership in the 10% re-judge sample: a hash of (seed, unit), so it never depends on which
    other units happen to be judged when jobs are queued."""
    h = int(hashlib.sha256(f"{RJ_SEED}|{u}".encode()).hexdigest()[:8], 16)
    return h < RJ_FRACTION * 0x100000000


def _kappa(pairs_: list[tuple[bool, bool]]) -> float | None:
    n = len(pairs_)
    if not n:
        return None
    po = sum(a == b for a, b in pairs_) / n
    pa, pb = sum(a for a, _ in pairs_) / n, sum(b for _, b in pairs_) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return None if pe == 1 else (po - pe) / (1 - pe)


def judge_agreement(W: dict | None = None) -> dict:
    """Raw agreement and Cohen's kappa between the first J0 run and the re-judge run on the same A lists."""
    if W is None:
        _, W = facts()
    sample = {u: v for u, v in W["A"].items() if u in W["j0a"] and in_rejudge_sample(u)}
    rj, trj = _judged(K_RJ, sample, quote=False)
    both = [(bool(W["j0a"][u]["match"]), bool(rj[u]["match"])) for u in sorted(rj)]
    agree = sum(a == b for a, b in both)
    r = {"sample_lists": len(sample), "rejudged": len(both), "pending": sum(1 for t in trj.values() if t["pending"]),
         "agreement": round(agree / len(both), 4) if both else None, "kappa": _kappa(both),
         "first_match_second_no": sum(1 for a, b in both if a and not b),
         "first_no_second_match": sum(1 for a, b in both if b and not a),
         "below_80pct_flag": (agree / len(both) < 0.80) if both else None}
    if r["kappa"] is not None:
        r["kappa"] = round(r["kappa"], 4)
    return r


def _write(kind: str, items: list[dict], per_job: int, template: str, render) -> int:
    if not items:
        return 0
    items = sorted(items, key=lambda x: x["item_id"])
    start = len(list((llm.JOBS / kind).glob("*.json"))) if (llm.JOBS / kind).exists() else 0
    random.Random(llm.stable_seed(kind, start)).shuffle(items)
    n, i = 0, 0
    while i < len(items):
        batch = items[i:i + per_job]
        prompt = llm.template(template).format(items=render(batch))
        while est_tokens(prompt) >= MAX_JOB_TOKENS and len(batch) > 1:
            batch = batch[:-1]
            prompt = llm.template(template).format(items=render(batch))
        llm.write_job(kind, f"{kind}_{start + n:04d}", prompt, {"id_map": {b["item_id"]: b["key"] for b in batch}})
        n += 1
        i += len(batch)
    return n


def _list_item(kind: str, u: str, papers: list, attempt: int) -> dict:
    pk, w = u.rsplit("::", 1)
    a, b = pk.split(" || ")
    return {"key": u, "item_id": opaque_id(kind, f"{u}#{attempt}"), "A": a, "B": b, "windows": {w: papers}}


def jobs(max_c_units: int | None = None) -> dict:
    """Queue every job needed now, including bounded retries. C searcher jobs are capped by `max_c_units`."""
    reconcile_c_spend()
    manifest.require(judge="J0", matcher="D")  # the main run measures only with the frozen pipeline
    F, W = facts(count_rounds=True)
    made, exhausted = {}, []
    # 1-2. J0 on every A list and every C list with candidates (first attempts and retries)
    for kind, lists, done, track in ((K_J0A, W["A"], W["j0a"], W["t0a"]), (K_J0C, W["C_lists"], W["j0c"], W["t0c"])):
        items = []
        for u, v in sorted(lists.items()):
            if v["status"] != "ok" or not v["papers"]:
                continue
            st = _needs_job(u, u in done, track)
            if st == "run":
                items.append(_list_item(kind, u, v["papers"], track.get(u, {}).get("attempts", 0)))
            elif st == "exhausted":
                exhausted.append((kind, u))
        made[kind] = _write(kind, items, PER_JOB, "judge_match.md", render_items)
    # 1b. Amendment 8 re-judge: a second J0 run on the seeded 10% of judged A lists
    sample = {u: v for u, v in W["A"].items() if u in W["j0a"] and in_rejudge_sample(u)}
    rj, trj = _judged(K_RJ, sample, quote=False)
    items = []
    for u, v in sorted(sample.items()):
        st = _needs_job(u, u in rj, trj)
        if st == "run":
            items.append(_list_item(K_RJ, u, v["papers"], trj.get(u, {}).get("attempts", 0)))
        elif st == "exhausted":
            exhausted.append((K_RJ, u))
    made[K_RJ] = _write(K_RJ, items, PER_JOB, "judge_match.md", render_items)
    # 3. decisive work from the planner (errors are retried within MAX_ATTEMPTS)
    want_c, want_j1 = set(), set()
    for pk in pairs():
        u_pre, u_post = f"{pk}::pre2020", f"{pk}::post2019"
        for w, act in next_actions(F[u_pre], F[u_post]):
            (want_c if act == "C" else want_j1).add(f"{pk}::{w}")
    items = []
    for u in sorted(want_j1):
        if u not in W["j1_lists"]:
            continue
        st = _needs_job(u, u in W["j1"], W["t1"])
        if st == "run":
            items.append(_list_item(K_J1, u, W["j1_lists"][u]["papers"], W["t1"].get(u, {}).get("attempts", 0)))
        elif st == "exhausted":
            exhausted.append((K_J1, u))
    made[K_J1] = _write(K_J1, items, PER_JOB, "judge_match_quote.md", render_items)
    citems = []
    for u in sorted(want_c):
        c = W["C_lists"].get(u, {})
        st = _needs_job(u, c.get("status") in ("ok", "lookup_error"), W["tc"])
        if st == "exhausted":
            exhausted.append((K_C, u))
        if st != "run":
            continue
        pk, w = u.rsplit("::", 1)
        a, b = pk.split(" || ")
        citems.append({"key": u, "item_id": opaque_id(K_C, f"{u}#{W['tc'].get(u, {}).get('attempts', 0)}"),
                       "a": a, "b": b, "w": w})
    citems = citems[: max_c_units if max_c_units is not None else None]
    made[K_C] = _write(K_C, citems, AGENTIC_PER_JOB, "match_agentic_v2.md",
                       lambda bs: "\n".join(f"- item_id: {x['item_id']}\n  A = {x['a']}\n  B = {x['b']}\n  window = {x['w']}"
                                            for x in bs))
    made["exhausted"] = len(exhausted)
    if exhausted:
        jdump(DATA / f"{QSET}_exhausted_units.json", sorted(exhausted))
    print(made)
    return made


def reconcile_c_spend() -> int:
    """Charge every C searcher output's recorded queries to the OpenAlex cost log (at the time the output was
    written), once per output file. Searchers query OpenAlex directly, so without this the daily cap is blind to them."""
    n = 0
    for _, out in _job_outputs(K_C):
        if not out.exists():
            continue
        try:
            res = llm.parse_json(out.read_text()).get("results", [])  # same lenient parse as c_candidates
        except Exception:
            continue
        if not isinstance(res, list):
            continue
        q = sum(len(r["queries"]) for r in res if isinstance(r, dict) and isinstance(r.get("queries"), list))
        n += oa.log_external(f"{K_C}_out/{out.name}", q, out.stat().st_mtime)
    return n


def c_budget(queries_per_item: int = 6) -> dict:
    """How many C items today's remaining OpenAlex budget allows (worst case: every item uses all its queries)."""
    reconcile_c_spend()
    left = max(0.0, oa.DAILY_CAP_USD - oa.spent_today_usd())
    r = {"spent_today_usd": round(oa.DAILY_CAP_USD - left, 4), "left_usd": round(left, 4),
         "max_c_items": int(left / (queries_per_item * oa.ESTIMATED_COST_USD["search"]))}
    print(json.dumps(r))
    return r


# ---------------------------------------------------------------- generation manifest and final receipt
MANIFEST_FILE = DATA / "main_generation_manifest.json"
RECEIPT_FILE = DATA.parent / "results" / "main_final_receipt.json"
PLACEHOLDER = re.compile(r"placeholder|\bTODO\b|lorem ipsum", re.I)


class IncompleteGeneration(RuntimeError):
    pass


def _sha_file(p) -> str | None:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None


def build_manifest() -> dict:
    """Receipt of the 160 LLM generation jobs, the 40 popularity baselines and the 2,000 fixed slots."""
    qs = questions(QSET)
    jobs_, b = {}, {}
    for q in qs:
        for m in METHODS_LLM:
            jid = f"{q['qid']}__{m}"
            jp, op = llm.JOBS / "gen" / f"{jid}.json", llm.out_path("gen", jid)
            rec = {"prompt_sha256": _sha_file(jp), "output_sha256": _sha_file(op)}
            if not jp.exists():
                rec["status"] = "missing_job"
            elif not op.exists():
                rec["status"] = "pending"
            else:
                try:
                    llm.check_provenance("gen", jid)
                    ideas = llm.read_output("gen", jid).get("ideas", [])
                    want = RN_WANT if m == "RN" else (len(llm.read_meta("gen", jid).get("candidates", [])) or SHORT)
                    bad = PLACEHOLDER.search(op.read_text())
                    rec.update({"n_ideas": len(ideas),
                                "status": "valid" if len(ideas) >= want and not bad else "invalid"})
                except Exception as exc:
                    rec.update({"status": "invalid", "error": str(exc)[:200]})
            jobs_[jid] = rec
        bp = DATA / "b_ideas" / f"{q['qid']}.json"
        b[q["qid"]] = {"sha256": _sha_file(bp), "status": "valid" if bp.exists() and jload(bp) else "missing"}
    ideas_path = DATA / f"ideas_{QSET}.jsonl"
    rows = read_jsonl(ideas_path)
    keys = [(r["qid"], r["method"], r.get("rank")) for r in rows]
    dup = len(keys) - len(set(keys))
    slots = Counter()
    for q in qs:
        for m in METHODS_LLM + ["B"]:
            ok = (b[q["qid"]]["status"] == "valid") if m == "B" else (jobs_[f"{q['qid']}__{m}"]["status"] == "valid")
            filled = sum(1 for r in rows if r["qid"] == q["qid"] and r["method"] == m)
            if not ok:  # rows from a missing or invalid job are not trusted: every slot is missing
                slots["missing_job"] += SHORT
                continue
            slots["filled"] += min(filled, SHORT)
            slots["empty_by_rule"] += SHORT - min(filled, SHORT)
    complete = (all(j["status"] == "valid" for j in jobs_.values()) and all(x["status"] == "valid" for x in b.values())
                and dup == 0 and sum(slots.values()) == len(qs) * len(METHODS_LLM + ["B"]) * SHORT
                and slots["missing_job"] == 0 and bool(rows))
    man = {"qset": QSET, "n_questions": len(qs), "llm_jobs": jobs_, "baselines": b,
           "status_counts": dict(Counter(j["status"] for j in jobs_.values())),
           "slots": dict(slots), "duplicate_slot_keys": dup, "ideas_file_sha256": _sha_file(ideas_path),
           "n_ideas": len(rows), "complete": complete}
    jdump(MANIFEST_FILE, man)
    return man


def require_complete_generation() -> dict:
    man = jload(MANIFEST_FILE) if MANIFEST_FILE.exists() else None
    if not man or not man.get("complete"):
        raise IncompleteGeneration("generation manifest missing or incomplete; run `main_run manifest` after all 160 jobs")
    if man["ideas_file_sha256"] != _sha_file(DATA / f"ideas_{QSET}.jsonl"):
        raise IncompleteGeneration("ideas file changed since the manifest was built (stale input)")
    changed = [jid for jid, rec in man.get("llm_jobs", {}).items()
               if rec.get("output_sha256") != _sha_file(llm.out_path("gen", jid))
               or rec.get("prompt_sha256") != _sha_file(llm.JOBS / "gen" / f"{jid}.json")]
    changed += [f"B:{qid}" for qid, rec in man.get("baselines", {}).items()
                if rec.get("sha256") != _sha_file(DATA / "b_ideas" / f"{qid}.json")]
    if changed:
        raise IncompleteGeneration(f"generation inputs changed since the manifest was built (stale input): {changed[:5]}")
    return man


def _rate_bounds(rows: list[dict]) -> dict:
    """Per-method mean hit rate with every undetermined idea counted as a miss, then as a hit."""
    from . import analysis
    qids = sorted({r["qid"] for r in rows})
    upper = [{**r, "hit": True} if r["hit"] is None else r for r in rows]
    lo, hi = (analysis.per_question_rates(x, qids) for x in (rows, upper))
    methods = {r["method"] for r in rows}
    return {m: [round(sum(x[m].values()) / len(qids), 6) for x in (lo, hi)] for m in analysis.METHODS if m in methods}


def label(provisional: bool = False) -> dict:
    """Primary, S1, S2 and the unmappable-as-non-hit sensitivity (_U), all from one input snapshot."""
    if not provisional:
        require_complete_generation()
    F, _ = facts()
    rows = read_jsonl(DATA / f"ideas_{QSET}.jsonl")
    if not rows:
        raise IncompleteGeneration("no ideas to label")
    summary = {}
    neg_flagged = []
    for rule, suffix in (("primary", ""), ("S1", "_S1"), ("S2", "_S2"), ("primary", "_U"), ("S3", "_S3")):
        out, undetermined = [], 0
        for r in rows:
            r = dict(r)
            p = idea_pair(r)
            r["pair_key"] = pair_key(*p) if p else None
            r["unmapped"] = bool(p) and (r.get("a") is None or r.get("b") is None)
            if not p:  # genuinely empty or degenerate slot: a non-hit under every rule (fixed denominator of 10)
                r.update({"pre2020_match": False, "post2019_match": False, "hit": False, "measure_status": "no_pair"})
                out.append(r)
                continue
            concepts = tuple(r["pair_key"].split(" || "))
            st = {w: unit_state(F[f"{r['pair_key']}::{w}"], rule, concepts)[0] for w in WINDOWS}
            if rule == "S3":  # Amendment 9 negation audit over the S2-level quotes S3 relies on
                for w in WINDOWS:
                    f = F[f"{r['pair_key']}::{w}"]
                    if unit_state(f, "S2")[0] == "match" and s3.negation_flag(f["J1"].get("quote"), *concepts):
                        neg_flagged.append({"pair_key": r["pair_key"], "window": w, "quote": f["J1"].get("quote")})
            h = hit(st["pre2020"], st["post2019"])
            if suffix == "_U" and r["unmapped"]:
                h = False  # sensitivity rule: an idea whose concept could not be mapped to the vocabulary is a non-hit
            a_pre = F[f"{r['pair_key']}::pre2020"].get("A")
            r["pre2020_match"] = True if st["pre2020"] == "match" else False if st["pre2020"] == "nomatch" else None
            r["post2019_match"] = True if st["post2019"] == "match" else False if st["post2019"] == "nomatch" else None
            r["pre2020_match_A_stage"] = (a_pre == "match") if a_pre in ("match",) + MISS else None
            r["hit"] = h
            r["measure_status"] = "determined" if h is not None else "undetermined"
            undetermined += h is None
            out.append(r)
        name = f"{rule}{suffix if suffix == '_U' else ''}"
        if undetermined and not provisional:
            summary[name] = {"undetermined": undetermined}
            if rule == "S3":  # descriptive and queues no work, so unknowns are permanent: report the range
                summary[name]["mean_hit_rate_bounds"] = _rate_bounds(out)
            continue
        # provisional labels never share a path with final ones (Codex dec14 audit)
        write_jsonl(DATA / f"labelled_{QSET}{suffix}{'_PROVISIONAL' if provisional else ''}.jsonl", out)
        summary[name] = {"ideas": len(out), "hits": sum(1 for x in out if x["hit"]), "undetermined": undetermined,
                         "unmapped": sum(1 for x in out if x["unmapped"])}
    uniq = sorted({(x["pair_key"], x["window"]): x for x in neg_flagged}.values(), key=lambda x: (x["pair_key"], x["window"]))
    sample = random.Random(915).sample(uniq, min(50, len(uniq)))
    audit = DATA / f"s3_negation_audit_{QSET}{'_PROVISIONAL' if provisional else ''}.json"
    audit.write_text(json.dumps({"flagged": len(uniq), "human_sample_seed": 915, "human_sample": sample}, indent=1))
    summary["S3_negation_flagged"] = len(uniq)
    print(summary)
    return summary


def _sign(x: float, eps: float = 1e-12) -> int:
    return 0 if abs(x) <= eps else (1 if x > 0 else -1)


def reversal_check(comps: dict) -> dict:
    """Amendment 7 check for EVERY comparison (G-R, key secondary and the Holm family), not just G-R.

    comps: {rule: {comparison: test dict with mean_diff, verdict}} for rules primary, S1, S2 (binding) and U (sensitivity).
    For each comparison:
      - signs: sign of the mean difference (-1, 0, +1) under each rule;
      - strict_reversal: some binding rules (primary, S1, S2) give +1 and others -1. A tie (0) is NOT a reversal;
      - ties_under: binding rules where the difference is exactly 0 (direction undetermined there);
      - status: "reversed" (strict sign flip among binding rules) | "primary_conclusion_not_robust" (primary verdict
        is significant but S1 or S2 ties or flips) | "consistent" | "no_primary_conclusion" (primary not significant);
      - U_differs: the unmappable-as-non-hit sensitivity has a different sign from primary (reported, never binding).
    The receipt is inconclusive for a comparison whenever status is reversed or primary_conclusion_not_robust."""
    binding = [r for r in ("primary", "S1", "S2") if r in comps]
    out = {}
    for c in comps["primary"]:
        signs = {r: _sign(comps[r][c]["mean_diff"]) for r in comps if c in comps[r]}
        b = [signs[r] for r in binding if r in signs]
        strict = (1 in b) and (-1 in b)
        ties = [r for r in binding if signs.get(r) == 0]
        primary_sig = comps["primary"][c].get("verdict", "no detectable difference") != "no detectable difference"
        if strict:
            status = "reversed"
        elif primary_sig and any(signs.get(r) != signs["primary"] for r in binding):
            status = "primary_conclusion_not_robust"
        elif primary_sig:
            status = "consistent"
        else:
            status = "no_primary_conclusion"
        out[c] = {"signs": signs, "strict_reversal": strict, "ties_under": ties, "status": status,
                  "inconclusive": status in ("reversed", "primary_conclusion_not_robust"),
                  "U_differs": "U" in signs and signs["U"] != signs["primary"],
                  "S3_differs": signs["S3"] != signs["primary"] if "S3" in signs else None}  # descriptive, never binding
    return {"by_comparison": out,
            "any_inconclusive": any(v["inconclusive"] for v in out.values()),
            "rule": "Amendment 7: a conclusion that reverses under S1 or S2 is reported as inconclusive; "
                    "ties are not reversals but leave the direction undetermined under that rule"}


def report() -> dict:
    """One final receipt binding the manifest, labels and the Primary/S1/S2/_U analyses to the same input."""
    from . import analysis
    man = require_complete_generation()
    lab = label()
    if any(k != "S3" and isinstance(v, dict) and "undetermined" in v and v.get("ideas") is None
           for k, v in lab.items()):
        raise IncompleteGeneration(f"undetermined hits remain: {lab}")
    res, comps = {}, {}
    suffixes = ["", "_S1", "_S2", "_U", "_S3"]
    if "ideas" not in lab["S3"]:  # incomplete descriptive rule: bounds only, no tests
        suffixes.remove("_S3")
        res["S3"] = lab["S3"]
    for suffix in suffixes:
        a = analysis.run(QSET, suffix)
        name = suffix.lstrip("_") or "primary"
        res[name] = {"mean_hit_rate": a["mean_hit_rate"], "G_vs_R": a["primary_G_vs_R"], "key_secondary": a["key_secondary"],
                     "labels_sha256": _sha_file(DATA / f"labelled_{QSET}{suffix}.jsonl"),
                     "integer_count_decisions": a.get("integer_count_decisions")}
        comps[name] = {"G_vs_R": a["primary_G_vs_R"], **a["key_secondary"], **a.get("other_secondary", {})}
    agreement = judge_agreement()
    if agreement["pending"] or agreement["rejudged"] < agreement["sample_lists"]:
        raise IncompleteGeneration(f"Amendment 8 re-judge incomplete: {agreement}")
    receipt = {"manifest_sha256": _sha_file(MANIFEST_FILE), "ideas_file_sha256": man["ideas_file_sha256"],
               "results": res, "judge_agreement_J0_rejudge": agreement,
               "reversal_check": reversal_check(comps),
               "integer_count_any_decision_change": {k: (v["integer_count_decisions"] or {}).get("any_decision_change")
                                                     for k, v in res.items() if "integer_count_decisions" in v},
               "openalex_usd_logged_total": round(sum(json.loads(l).get("cost_usd", 0) for l in oa.COST_LOG.open()), 4)
               if oa.COST_LOG.exists() else None}
    RECEIPT_FILE.parent.mkdir(exist_ok=True)
    RECEIPT_FILE.write_text(json.dumps(receipt, indent=1))
    return receipt


def status() -> dict:
    F, W = facts()
    s = {"pairs": len(pairs()), "units": len(F),
         "A": dict(Counter(f.get("A") for f in F.values())), "C": dict(Counter(f.get("C") for f in F.values() if "C" in f)),
         "J1": sum(1 for f in F.values() if "J1" in f),
         "exhausted": {k: sum(1 for u, t in W[k].items() if not t["pending"] and t["attempts"] >= MAX_ATTEMPTS
                              and u not in W.get({"t0a": "j0a", "t0c": "j0c", "t1": "j1"}.get(k, ""), {}))
                       for k in ("t0a", "t0c", "t1")}}
    s["rejudge"] = judge_agreement(W)
    for rule in RULES:
        hs = Counter()
        for pk in pairs():
            hs[str(hit(unit_state(F[f"{pk}::pre2020"], rule)[0], unit_state(F[f"{pk}::post2019"], rule)[0]))] += 1
        s[f"hits_{rule}"] = dict(hs)
    print(json.dumps(s, indent=1))
    return s


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["search", "jobs", "status", "label", "manifest", "report", "c_budget"])
    ap.add_argument("--max-c-units", type=int)
    ap.add_argument("--provisional", action="store_true")
    a = ap.parse_args()
    {"search": search, "status": status, "manifest": build_manifest, "report": report, "c_budget": c_budget}.get(a.cmd, lambda: None)()
    if a.cmd == "jobs":
        jobs(a.max_c_units)
    if a.cmd == "label":
        label(a.provisional)
