"""EXPERIMENTAL methods "learned_half" (default), "learned" and "merged": cross-field partners for one topic.

"learned" is the link model alone. "learned_half" takes off half of what a partner scores with topics in general, so partners
that suit every topic drop (learning test 16, PROTOCOL_16.md). "merged" averages "learned" 50/50 with the shared-neighbours rule on titles.

Merged passed learning test 7 (experiments/learning_test/PROTOCOL_7.md): papers up to 2015, real cross-field papers of 2020.
On a larger random pool (PROTOCOL_8.md, 10,000 papers) it missed one of four marks, and the learned model alone did better overall.
It runs the tested code in experiments/learning_test on the public OpenAlex snapshot files in data/raw, which are not in the
repository. Differences from G: takes a topic (not a question), looks at every concept of another field, and calls a pair new
only if no work in the whole snapshot up to the year carries both. Methods G, P, R, RN and B are not touched.
A high place means "papers are likely to combine these soon", not "this is a good idea".
"""
from __future__ import annotations

import difflib
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

LAB = Path(__file__).resolve().parents[3] / "experiments" / "learning_test"


def _lab(year: int):
    """The tested modules, set to one cut-off year. One year per process."""
    if os.environ.setdefault("LT_CUTOFF", str(year)) != str(year):
        raise SystemExit(f"this process is already set to {os.environ['LT_CUTOFF']}")
    if str(LAB) not in sys.path:
        sys.path.insert(0, str(LAB))
    import engine_new, merged, snapshot, test4, titles
    return engine_new, merged, snapshot, test4, titles


def state_path(year: int) -> Path:
    return _lab(year)[2].DIR.parent / f"merged_engine_{year}.joblib"


def build(year: int) -> None:
    """Learn from links formed in the five years up to `year`, then save everything needed to rank partners as of `year`."""
    import joblib
    e, g, s, test4, _ = _lab(year)
    W0 = e.Worlds(year - 5); tr = W0.w.topics(range(10), 700, 1); folders = ("before",) if year < 2020 else ("before", "after")
    B = test4.bands(W0.w.num[tr], [(0, year - 5), (year - 4, year)], folders); X, y, wt = e.train_rows(W0, tr, *B); M = e.fit(X, y, wt, [g.L]); del X, W0
    joblib.dump({"worlds": e.Worlds(year), "model": M, "year": year}, state_path(year)); print("built", state_path(year))


def find_topic(names: list[str], text: str) -> int:
    low = {n.lower(): i for i, n in enumerate(names)}; t = text.strip().lower()
    if t in low:
        return low[t]
    near = difflib.get_close_matches(t, low, 5, 0.6) + [n for n in low if t in n][:5]
    raise SystemExit(f"'{text}' is not a known topic. Close ones: {', '.join(dict.fromkeys(near)) or 'none'}")


def _evidence_one(a):
    p, pairs, year = a; Z = np.load(p); n = Z["n"].astype(np.int64); st = np.cumsum(n) - n; kw, hit, out = Z["kw"], Z["hit"], []
    txt = dict(zip(Z["tw"].tolist(), Z["tt"].tobytes().decode().split("\n"))) if len(Z["tw"]) else {}; own = np.repeat(np.arange(len(n)), n); has: dict[int, set] = {}
    for k in {x for q in pairs for x in q}:
        has[k] = set(own[(kw == k) & hit].tolist())
    for q in pairs:
        out += [(q, int(Z["year"][i]), int(Z["wid"][i]), txt[int(Z["wid"][i])]) for i in has[q[0]] & has[q[1]] if Z["year"][i] <= year and int(Z["wid"][i]) in txt]
    return out


def evidence(year: int, pairs: list[tuple[int, int]]) -> dict:
    """Newest paper whose own title names both topics, for each link."""
    titles = _lab(year)[4]; best: dict = {}
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(_evidence_one, [(p, pairs, year) for p in titles.paths()], chunksize=16):
            for q, y, w, t in r:
                best[q] = max(best.get(q, (0, 0, "")), (y, w, t))
    return best


def _z(x):
    return (x - x.mean()) / (x.std() + 1e-6)


def usual(state: dict, n: int = 300) -> np.ndarray:
    """What each partner usually scores: its average standardised score over n random topics. Worked out once, then read from a file.
    The file is tied to the saved model, so a rebuilt model never uses an old one."""
    e, g, _, test4, _ = _lab(state["year"]); W, year, M = state["worlds"], state["year"], state["model"][g.L]; p = state_path(year); f = p.with_name(f"usual_{year}.npz"); stamp = p.stat().st_mtime_ns
    if f.exists():
        Z = np.load(f)
        if int(Z["stamp"]) == stamp:
            return Z["usual"]
    print("working out what each partner usually scores (once, a few minutes)", file=sys.stderr); w = W.w; ref = w.topics(range(10), n, 77); old, = test4.bands(w.num[ref], [(0, year)], ("before",) if year < 2020 else ("before", "after")); s, c = np.zeros(len(w.num)), np.zeros(len(w.num))
    for a in ref:
        bs = w.partners(a, old[w.num[a]]); s[bs] += _z(M.decision_function(W.feats(a, bs))); c[bs] += 1
    u = s / np.maximum(c, 1); np.savez(f, usual=u, stamp=stamp); return u


def rank(state: dict, topic: int, method: str = "learned_half"):
    """All possible partners of a topic, best first: partner numbers, scores and the two parents' scores."""
    e, g, _, test4, _ = _lab(state["year"]); W, year = state["worlds"], state["year"]
    old, = test4.bands([W.w.num[topic]], [(0, year)], ("before",) if year < 2020 else ("before", "after"))
    bs, S = e.scores(W, state["model"], topic, old); v = S[g.L] if method == "learned" else g.merge(S, 0.5) if method == "merged" else _z(state["model"][g.L].decision_function(W.feats(topic, bs))) - 0.5 * usual(state)[bs]; tie = np.random.default_rng([e.SEED, int(W.w.num[topic])]).random(len(bs)); o = np.lexsort((tie, -v))
    return bs[o], v[o], S[g.L][o], S[g.R][o], old


def bridge(W, a: int, b: int, skip=None) -> int | None:
    """The middle topic that ties a and b together best, by the strength of both links in paper titles.
    Topics marked in `skip` (place names) are not used: two subjects studied in one city are not connected by that."""
    x = W.t.W[a].multiply(W.t.W[b]).tocsr()
    if skip is not None:
        x.data[skip[x.indices]] = 0; x.eliminate_zeros()
    return int(x.indices[np.argmax(x.data)]) if x.nnz else None


def main(a) -> None:
    import joblib
    if a.build:
        build(a.year)
    if not state_path(a.year).exists():
        raise SystemExit(f"no saved state for {a.year}: run again with --build (needs the snapshot files, see experiments/learning_test)")
    st = joblib.load(state_path(a.year)); W = st["worlds"]; V = _lab(a.year)[2].vocab()[1]; names = [V[i] for i in W.w.num]
    t = find_topic(names, a.topic); bs, v, _, _, old = rank(st, t, a.method)
    from places import is_place
    place = np.array([is_place(n) for n in names])
    if not (a.places or a.check):      # "X + Japan" is a study setting, not an idea; hiding places does not change test 7's result (places_check.py)
        k = ~place[bs]; bs, v = bs[k], v[k]
    N = len(bs); print(f"EXPERIMENTAL ({a.method}). Topic: {names[t]}. {N:,} topics of other fields never combined with it up to {a.year}{'' if a.places or a.check else ', place names hidden'}.")
    if a.check:
        b = find_topic(names, a.check); j = np.flatnonzero(bs == b)
        if not len(j):
            k = int(old[W.w.num[t]][W.w.num[b]]); print(f"'{names[b]}' is not a possible new partner: " + (f"already combined in {k:,} works." if k else "it has the same home field, or is too rare or too common.")); return
        pick = [int(j[0])]
    else:
        pick = list(range(min(a.n, N)))
    mids = [bridge(W, t, bs[i], place) for i in pick]; num = W.w.num; key = lambda x, y: (int(num[x]), int(num[y])); ev = evidence(a.year, [q for i, m in zip(pick, mids) if m is not None for q in (key(t, m), key(m, bs[i]))]) if any(m is not None for m in mids) else {}
    ideas = []
    for i, m in zip(pick, mids):
        c = {"a": names[t], "b": names[bs[i]], "method": f"{a.method} (experimental)", "place": i + 1, "of": N, "score": float(v[i])}
        if m is not None:
            E = [ev[q] for q in (key(t, m), key(m, bs[i])) if q in ev]; c |= {"paths": [[names[t], names[m], names[bs[i]]]], "evidence_ids": [f"W{w}" for _, w, _ in E], "evidence": [{"id": f"W{w}", "year": y, "title": x} for y, w, x in E]}
        ideas.append(c); print(f"\n{i + 1:,}. {c['a']}  <->  {c['b']}   (place {i + 1:,} of {N:,})")
        if m is not None:
            print("   path:", " -> ".join(c["paths"][0]))
            for x in c["evidence"]:
                print(f"   [{x['id']}] {x['year']} {x['title'][:110]}")
    print("\nA high place means papers are likely to combine these soon. It does not mean the idea is good or true.")
    Path(a.out).parent.mkdir(parents=True, exist_ok=True); Path(a.out).write_text(json.dumps(ideas, indent=1)); print("saved", a.out)
