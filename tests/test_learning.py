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


def test_test3_walks_past_linked_pairs_and_needs_breadth():
    import test3 as t3
    lst = [str(i) for i in range(60)]; got = t3.choose({"gate1|path": lst, "random": lst[::-1], "short": lst[:18]}, {p: int(int(p) < 15) for p in lst})   # 0-14 already linked
    assert got["gate1|path"] == [str(i) for i in range(15, 25)] and len(got["random"]) == 20 and got["short"] == ["15", "16", "17"]
    def world(won):
        P, O = {}, {}
        for i, f in enumerate(t3.FIELDS):
            picks = {f"{g}|{q}": [f"{q}{j}" for j in range(10)] for g in ("gate1", "gate2") for q in t3.ALL} | {"random": ["r"]}
            P[f] = {"topics": {"x": {"picks": picks}}}; hits = {q: 2 for q in t3.SIX} | {"learned": 9 if i < won else 2, "transferred": 0}
            O[f"{f}|x"] = {f"{q}{j}": 2 * (j < h) for q, h in hits.items() for j in range(10)} | {"r": 0}
        return t3.judge(P, O)
    assert world(18)["PASS"] and not world(17)["PASS"] and world(17)["mark1_average"]["pass"] and len(t3.FIELDS) == 25


def test_snapshot_cotags_count_shared_works(tmp_path, monkeypatch):
    import numpy as np, snapshot as s
    d = tmp_path / "before"; d.mkdir(); works = [[0, 1], [2], [], [0, 1, 3, -1], [1, 3]]
    np.savez(d / "0.npz", kw=np.array(sum(works, []), np.int32), n=np.array([len(w) for w in works], np.uint16))
    monkeypatch.setattr(s, "DIR", tmp_path); monkeypatch.setattr(s, "vocab", lambda: (["a", "b", "c", "d"],) * 3)
    C = s.cotags("before", [0, 3], workers=1)
    assert C[0].tolist() == [2, 2, 0, 1] and C[3].tolist() == [1, 2, 0, 2]


def test_test4_counts_by_year_band_and_judges_both_ways(tmp_path, monkeypatch):
    import numpy as np, types, snapshot as s, test4 as t4
    d = tmp_path / "before"; d.mkdir(); works = [[0, 1], [0, 1, 2], [], [0, 2, -1], [0, 1]]; yr = [2003, 2008, 2008, 2020, 2021]
    np.savez(d / "0.npz", kw=np.array(sum(works, []), np.int32), n=np.array([len(w) for w in works], np.uint16), year=np.array(yr, np.int16))
    monkeypatch.setattr(s, "DIR", tmp_path); monkeypatch.setattr(s, "vocab", lambda: (["a", "b", "c"],) * 3)
    A, B = t4.bands([0, 2], [(0, 2008), (2009, 2020)])
    assert A[0].tolist() == [2, 2, 1] and B[0].tolist() == [1, 0, 1] and A[2].tolist() == [1, 1, 1] and B[2].tolist() == [1, 0, 1]
    n = 60; num = np.arange(n); gap, born = np.zeros(n, int), np.zeros(n, int); born[1:4] = 2; gap[4:8] = 2
    w = types.SimpleNamespace(num=num, home=np.array([11] + [12] * (n - 1)), domain=np.array(["life"] + ["social"] * (n - 1)), s=types.SimpleNamespace(rec=np.full(n, 5)))
    bs = np.arange(1, n); sc = np.zeros((7, n - 1), np.float32); sc[:6] = np.arange(n - 1); sc[6] = -np.arange(n - 1)   # learned ranks 1,2,3,... first; the rules rank them last
    r = t4.judge(w, {0: (bs, sc, np.zeros(n - 1))}, {0: gap + born}, {0: gap}, {0: born})
    assert r["forward"]["mean"]["learned"] == 0.7 and r["forward"]["mean"]["path"] == 0 and r["births"] == 3
    assert r["reverse"]["mean"]["learned"] == 1 and r["reverse"]["mean"]["path"] == 0


def test_engine_check_counts_only_the_asked_pairs(tmp_path, monkeypatch):
    import numpy as np, snapshot as s, engine_check as c
    d = tmp_path / "before"; d.mkdir(); works = [[0, 1], [0, 1, 2], [], [0, 2, -1], [1, 0]]; yr = [2003, 2008, 2008, 2012, 2019]
    np.savez(d / "0.npz", kw=np.array(sum(works, []), np.int32), n=np.array([len(w) for w in works], np.uint16), year=np.array(yr, np.int16))
    monkeypatch.setattr(s, "DIR", tmp_path); monkeypatch.setattr(s, "vocab", lambda: (["a", "b", "c"],) * 3)
    A, B = c.count([(0, 1), (2, 0), (1, 2), (0, 1)], [(0, 2008), (2009, 2019)], ("before",))
    assert A.tolist() == [2, 1, 1, 2] and B.tolist() == [1, 1, 0, 1]


def test_merged_score_rewards_agreement():
    import numpy as np, merged as g
    S = {g.L: np.array([0.9, 0.8, 0.1, 0.2]), g.R: np.array([0.0, 5.0, 6.0, 0.0])}
    assert int(np.argmax(g.merge(S, 0.5))) == 1 and int(np.argmax(g.merge(S, 1.0))) == 0 and int(np.argmax(g.merge(S, 0.0))) == 2


def test_place_names_are_recognised():
    from places import is_place
    assert all(map(is_place, ["japan", "new york city", "sub-saharan africa", "Turkey energy policy", "indo-gangetic plain"]))
    assert not any(map(is_place, ["graphene", "moral hazard", "oral mucositis", "congestion pricing", "guinea pigs", "children"]))


def test_merged_command_finds_topics_and_suggests_close_ones():
    import pytest
    from discovery.methods import merged
    assert merged.find_topic(["congestion", "air quality"], " Air Quality ") == 1
    with pytest.raises(SystemExit, match="air quality"):
        merged.find_topic(["congestion", "air quality"], "air qualty")


def test_bridge_skips_place_names():
    import numpy as np, scipy.sparse as sp
    from types import SimpleNamespace as N
    from discovery.methods import merged
    M = np.zeros((4, 4)); M[0, 2] = M[1, 2] = 0.9; M[0, 3] = M[1, 3] = 0.1; W = N(t=N(W=sp.csr_matrix(M)))      # 2 is a place, 3 is not
    assert merged.bridge(W, 0, 1) == 2 and merged.bridge(W, 0, 1, np.array([0, 0, 1, 0], bool)) == 3


def test_learned_command_uses_the_half_score_and_older_scores_still_work(monkeypatch):
    import sys
    from discovery import cli
    from discovery.methods import merged
    seen = []; monkeypatch.setattr(merged, "main", lambda a: seen.append((a.cmd, a.method)))
    for c in (["learned"], ["learned", "--trends"], ["merged"]):
        monkeypatch.setattr(sys, "argv", ["discover", *c, "--topic", "x"]); cli.main()
    assert seen == [("learned", "learned_half"), ("learned", "learned"), ("merged", "merged")]


def test_year_spans_may_not_overlap():
    import pytest, test4
    with pytest.raises(AssertionError, match="overlap"):
        test4.bands([1], [(0, 5), (6, 9), (6, 9)])


def test_a_partner_that_suits_every_topic_earns_no_extra_hits():
    import numpy as np, fit_score
    Y = np.zeros((40, 60), int); Y[:, :10] = 1; Y[np.arange(40), 20 + np.arange(40)] = 1; trend = np.tile(-np.arange(60.0), (40, 1)); own = trend.copy(); own[np.arange(40), 20 + np.arange(40)] = 9
    a, b = fit_score.measure(trend, Y), fit_score.measure(own, Y)
    assert a["hit"].mean() == 1 and abs(a["extra"].mean()) < 1e-9 and b["extra"].mean() > 0.09 and abs(a["top20"] - 1) < 1e-9
