import sys
from pathlib import Path
import numpy as np, pytest, scipy.sparse as sp
sys.path.insert(0, str(Path(__file__).parents[1] / "experiments/learning_test"))
import model as m


def world(monkeypatch, seed=0):
    monkeypatch.setattr(m, "MIN_DF", 2); monkeypatch.setattr(m, "MAX_SHARE", 1.0)
    rng = np.random.default_rng(seed); X = sp.csr_matrix((rng.random((400, 80)) < .03).astype(np.float32))
    return X, rng.integers(2000, 2020, 400), rng.integers(0, 2, 400), [f"k{i:02d}" for i in range(80)]


def test_features_never_see_papers_after_the_cutoff(monkeypatch):
    X, y, f, n = world(monkeypatch); a = m.Snapshot(X, y, f, n, 2010); keep = y <= 2010
    b = m.Snapshot(X[keep], y[keep], f[keep], n, 2010); bs = a.candidates(3)
    assert np.array_equal(bs, b.candidates(3)) and np.allclose(a.features(3, bs), b.features(3, bs), atol=1e-4)


def test_shared_neighbour_and_path_features_match_brute_force(monkeypatch):
    X, y, f, n = world(monkeypatch); s = m.Snapshot(X, y, f, n, 2019); bs = s.candidates(5); F = s.features(5, bs)
    C = s.C.toarray(); B = C > 0; W = C / np.sqrt(np.outer(s.df, s.df))
    for i in (0, 7, 20):
        assert F[i, m.FEATURES.index("common")] == pytest.approx(np.log1p((B[5] & B[bs[i]]).sum()), abs=1e-4)
        assert F[i, m.FEATURES.index("path")] == pytest.approx((W[5] * W[bs[i]]).sum(), abs=1e-4)
        assert C[5, bs[i]] == 0


def test_matching_removes_popularity_and_metrics_work():
    rng = np.random.default_rng(1); rec = rng.integers(1, 1000, 5000); hit = rng.random(5000) < rec / 5000
    p = m.matched_pairs(rec, hit, rng)
    assert hit[p[:, 0]].all() and not hit[p[:, 1]].any() and abs(m.win_rate(rec.astype(float), p) - .5) < .06
    assert m.top10(hit.astype(float), hit, rng) == 1 and m.boot([1, 1, 1], 0)["ci95"] == [1, 1]


def test_download_stopped_by_the_cap_resumes_without_refetching(monkeypatch):
    import fetch, run
    asked = []

    def call(p):
        if len(asked) == 1 and not call.reset:
            raise fetch.oa.BudgetExceeded("cap")
        asked.append(p["cursor"])
        return {"*": {"group_by": [{"key": "x/a", "count": 1}], "meta": {"next_cursor": "c2"}},
                "c2": {"group_by": [{"key": "x/b", "count": 2}], "meta": {"next_cursor": None}}}[p["cursor"]]
    call.reset = False; monkeypatch.setattr(fetch, "call", call); st = {"cursor": "*", "out": {}}
    with pytest.raises(fetch.oa.BudgetExceeded):
        run.cotags("k", "-2014", st)
    call.reset = True
    assert run.cotags("k", "-2014", st) == {"a": 1, "b": 2} and asked == ["*", "c2"]


def test_second_round_features_never_see_papers_after_the_cutoff(monkeypatch):
    import explore
    monkeypatch.setattr(m, "MIN_DF", 2); monkeypatch.setattr(m, "MAX_SHARE", 1.0)
    rng = np.random.default_rng(0); X = sp.csr_matrix((rng.random((1500, 260)) < .015).astype(np.float32))
    y, f, n = rng.integers(2000, 2020, 1500), rng.integers(0, 2, 1500), [f"k{i:03d}" for i in range(260)]
    a = explore.Rich(X, y, f, n, 2010); keep = y <= 2010; b = explore.Rich(X[keep], y[keep], f[keep], n, 2010)
    bs = a.candidates(3); A, B = a.rich(3, bs), b.rich(3, bs)
    assert A.shape[1] == len(explore.COLS) and np.array_equal(bs, b.candidates(3)) and np.allclose(A, B, atol=1e-3)


def test_test2_picks_judging_and_batched_counts(monkeypatch):
    import fetch, test2
    p = test2.picks({"x": np.arange(30.)}, np.arange(30) != 29, np.arange(30) >= 25, np.zeros(30))
    assert p["gate1"]["x"][0] == 28 and p["gate2"]["x"] == list(range(24, 14, -1))
    names = lambda q: [f"{q}{i}" for i in range(10)]
    L = {k: {g: {q: names(q) for q in test2.ALL} for g in ("gate1", "gate2")} | {"random": ["r"]} for k in ("a", "b", "c")}
    O = {k: {n: (2 if q == "learned" and i < 6 or i < 5 else 1) for q in test2.ALL for i, n in enumerate(names(q))} | {"r": 0} for k in L}
    r = test2.judge(L, O)
    assert r["gate1"]["hit_rate"]["learned"] == pytest.approx(.6) and r["gate1"]["pass"] and r["PASS"] and r["random_rate"] == 0
    O = {k: {n: (2 if q == "learned" and i < 10 or i < 9 else 1) for q in test2.ALL for i, n in enumerate(names(q))} | {"r": 0} for k in L}
    r = test2.judge(L, O); assert not r["gate1"]["pass"] and r["gate2"]["pass"] and not r["PASS"]   # better, but under 20%
    monkeypatch.setattr(fetch, "call", lambda q: {"group_by": [{"key": "x/p1", "count": 3}, {"key": "x/other", "count": 9}], "meta": {"next_cursor": None}})
    assert test2.count_after("k", ["p1", "p2"]) == {"p1": 3, "p2": 0}


def test_download_stops_on_openalex_own_balance_and_on_an_empty_allowance(monkeypatch):
    import fetch
    class R:
        def __init__(s, code, left, text=""):
            s.status_code, s.headers, s.text = code, {"X-RateLimit-Remaining-USD": left, "X-RateLimit-Cost-USD": "0.0001", "Retry-After": "9"}, text
        def json(s): return {"ok": 1}
    monkeypatch.setattr(fetch.oa, "_log_cost", lambda *a: None); monkeypatch.setattr(fetch.oa, "spent_today_usd", lambda: 0.0)
    monkeypatch.setattr(fetch.oa, "_last_remaining_usd", None); monkeypatch.setattr(fetch.oa, "_last_remaining_day", None)
    seq = [R(200, "0.5"), R(200, "0.0999")]; monkeypatch.setattr(fetch.requests, "get", lambda *a, **k: seq.pop(0))
    assert fetch.call({}) and fetch.call({})
    with pytest.raises(fetch.oa.BudgetExceeded):
        fetch.call({})                                   # $0.90 of the $1 allowance is gone, whatever our log says
    for body in ('{"reason":"daily_budget"}', '{"message":"Insufficient budget. ... they share one free daily budget"}'):
        fetch.oa._last_remaining_usd = None; seq.append(R(429, "0", body))
        with pytest.raises(fetch.oa.BudgetExceeded):
            fetch.call({})


def test_test2_result_can_be_saved():
    import json, test2
    methods = {q: [str(i) for i in range(10)] for q in test2.ALL}
    L = {k: {"gate1": methods, "gate2": methods, "random": ["0"]} for k in ("x", "y")}; O = {k: {str(i): i % 3 for i in range(10)} for k in L}
    assert json.loads(json.dumps(test2.judge(L, O), default=bool))["PASS"] is False      # all methods tie, so nothing passes


def test_test3_walks_past_linked_pairs_and_needs_breadth(monkeypatch):
    import test3 as t3
    asked = []
    def fake(k, ps, window):
        assert window == "-2019"; asked.append(ps); return {p: int(int(p) < 15) for p in ps}      # partners 0-14 already linked
    monkeypatch.setattr(t3, "links", fake); known = {}; lst = [str(i) for i in range(60)]
    got = t3.newness(("k", {"gate1|path": lst, "random": lst[::-1], "short": lst[:18]}), known)
    assert got["gate1|path"] == [str(i) for i in range(15, 25)] and len(got["random"]) == 20 and got["short"] == ["15", "16", "17"]
    n = len(asked); t3.newness(("k", {"gate1|path": lst}), known); assert len(asked) == n                 # finished checks are kept
    def world(won):
        P, O = {}, {}
        for i, f in enumerate(t3.FIELDS):
            picks = {f"{g}|{q}": [f"{q}{j}" for j in range(10)] for g in ("gate1", "gate2") for q in t3.ALL} | {"random": ["r"]}
            P[f] = {"topics": {"x": {"picks": picks}}}; hits = {q: 2 for q in t3.SIX} | {"learned": 9 if i < won else 2, "transferred": 0}
            O[f"{f}|x"] = {f"{q}{j}": 2 * (j < h) for q, h in hits.items() for j in range(10)} | {"r": 0}
        return t3.judge(P, O)
    assert world(18)["PASS"] and not world(17)["PASS"] and world(17)["mark1_average"]["pass"] and len(t3.FIELDS) == 25


def test_test3_lookup_counts_works_per_partner(monkeypatch):
    import test3 as t3
    w = lambda i, *ks: {"id": i, "keywords": [{"id": "https://openalex.org/keywords/" + k} for k in ks]}
    pages = [{"meta": {"count": 3, "next_cursor": "b"}, "results": [w("1", "k", "a"), w("2", "k", "a", "b", "z")]}, {"meta": {"count": 3, "next_cursor": "c"}, "results": [w("3", "k", "b", "a")]}]
    monkeypatch.setattr(t3.fetch, "call", lambda p: pages.pop(0))
    assert t3.links("k", ["a", "b", "c"], "2020-2024") == {"a": 3, "b": 2, "c": 0} and not pages
