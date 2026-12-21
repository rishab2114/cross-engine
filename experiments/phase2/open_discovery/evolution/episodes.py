"""Closed policy language and chronological, restartable offline cache replay."""

import csv
import hashlib
import itertools
import json
import math
import sqlite3
import sys
import time
from collections import OrderedDict
from pathlib import Path

TRACES = {
    "cloudPhysicsIO.csv": (
        "987ff2213050e47d24e8ba6e010d4b3127e51aafef6a76a8a6d43d13b9156fa1",
        4,
    ),
    "twitter_cluster52.csv": (
        "cf4d37d041569bb30c3bc32b7b54dd40b40438c53ee72e4919acf810063d189a",
        1,
    ),
}
N = 4096
CAP = 64


def digest(b):
    return hashlib.sha256(b).hexdigest()


def trace(file):
    expected, col = TRACES[file.name]
    if digest(file.read_bytes()) != expected:
        raise ValueError("unrecognized trace")
    with file.open() as f:
        rows = csv.reader(f)
        next(rows)
        return [row[col].strip() for row in rows]


def arc(requests, c):
    # Megiddo and Modha FAST 2003, T1/T2 resident and B1/B2 ghost lists.
    if c < 1:
        raise ValueError("capacity")
    t1, t2, b1, b2 = [OrderedDict() for _ in range(4)]
    p = 0
    miss = 0

    def replace(x):
        if t1 and (len(t1) > p or (x in b2 and len(t1) == p)):
            b1[t1.popitem(last=False)[0]] = None
        else:
            b2[t2.popitem(last=False)[0]] = None

    for x in requests:
        if x in t1 or x in t2:
            t1.pop(x, None)
            t2.pop(x, None)
            t2[x] = None
            continue
        miss += 1
        if x in b1 or x in b2:
            if x in b1:
                p = min(c, p + max(1, len(b2) // len(b1)))
            else:
                p = max(0, p - max(1, len(b1) // len(b2)))
            replace(x)
            b1.pop(x, None)
            b2.pop(x, None)
            t2[x] = None
        else:
            if len(t1) + len(b1) == c:
                if len(t1) < c:
                    b1.popitem(last=False)
                    replace(x)
                else:
                    t1.popitem(last=False)
            else:
                total = sum(map(len, (t1, b1, t2, b2)))
                if total >= c:
                    if total == 2 * c:
                        b2.popitem(last=False)
                    replace(x)
            t1[x] = None
        assert (
            len(t1) + len(t2) <= c
            and len(t1) + len(b1) <= c
            and sum(map(len, (t1, b1, t2, b2))) <= 2 * c
        )
    return miss


def segmented(requests, c):
    probation, protected = OrderedDict(), OrderedDict()
    miss = 0
    for x in requests:
        if x in protected:
            protected.move_to_end(x)
        elif x in probation:
            del probation[x]
            protected[x] = None
            if len(protected) > c // 2:
                probation[protected.popitem(last=False)[0]] = None
        else:
            miss += 1
            probation[x] = None
            if len(probation) + len(protected) > c:
                probation.popitem(last=False)
    return miss


def compile_policy(program):
    # Scores are fixed per key until its next access. Log decayed counts
    # share an additive time term, so no rescoring of untouched keys is needed.
    if (
        not isinstance(program, tuple)
        or not program
        or len(program) > 3
        or len(set(program)) != len(program)
        or set(program) - {"recent", "popular", "fade"}
    ):
        raise ValueError("invalid expression")
    recent = "recent" in program
    popular = "popular" in program
    fade = "fade" in program

    def run(requests, c):
        resident = {}
        times = {}
        freq = {}
        heat = {}
        miss = 0
        for t, x in enumerate(requests):
            if x not in resident:
                miss += 1
                if len(resident) == c:
                    del resident[min(resident, key=resident.get)]
            freq[x] = freq.get(x, 0) + 1
            heat[x] = 1 + heat.get(x, 0) * 2 ** (-(t - times.get(x, t)) / 32)
            times[x] = t
            priority = (
                (t / 32 if recent else 0)
                + (math.log2(freq[x]) if popular else 0)
                + (math.log2(heat[x]) + t / 32 if fade else 0)
            )
            resident[x] = (priority, t)
        return miss

    return run


def generate(cues):
    mapping = {"recency": "recent", "frequency": "popular", "probability decay": "fade"}
    features = {}
    for entries in cues.values():
        for e in entries:
            term = e["phrase"].lower()
            if term in mapping:
                features.setdefault(mapping[term], e)
    specs = {}
    for k in (1, 2, 3):
        for parts in itertools.combinations(sorted(features), k):
            evidence = [features[p] for p in parts]
            if k > 1 and len(set(e["source"].split(":")[0] for e in evidence)) < 2:
                continue
            specs["+".join(parts)] = dict(
                terms=parts,
                evidence=evidence,
                operation="evict_min_sum",
                prediction="fewer misses than ARC at equal resident capacity",
            )
    return specs


def choose(db, source, keys, until):
    rows = db.execute(
        "select policy,sum(misses) from attempts where source=? and episode<? group by policy",
        (source, until),
    ).fetchall()
    if not rows:
        return "recent"
    if set(k for k, _ in rows) != set(keys):
        raise ValueError("incomplete history")
    return min(rows, key=lambda x: (x[1], x[0]))[0]


def replay(out):
    out.mkdir(exist_ok=True)
    specs = generate(json.loads(Path("../provenance.json").read_text())["cues"])
    policies = {k: compile_policy(v["terms"]) for k, v in specs.items()}
    if "recent" not in policies:
        raise ValueError("no baseline")
    config = digest(
        json.dumps(
            [specs, TRACES, CAP, N, digest(Path(__file__).read_bytes())], sort_keys=True
        ).encode()
    )
    results = {}
    for name in TRACES:
        ids = trace(Path(name))
        entries = []
        for i in range(16):
            start = i * (len(ids) - N) // 15
            seq = ids[start : start + N]
            with sqlite3.connect(out / "episodes.db") as db:
                db.execute(
                    "create table if not exists attempts(source,episode,policy,misses,config,primary key(source,episode,policy))"
                )
                if db.execute(
                    "select count(*) from attempts where config<>?", (config,)
                ).fetchone()[0]:
                    raise ValueError("incompatible memory")
                selected = choose(db, name, policies, i)
                frozen = choose(db, name, policies, min(8, i))
                scores = {}
                for key, fn in dict(ARC=arc, SLRU=segmented, **policies).items():
                    begin = time.process_time()
                    loss = fn(seq, CAP)
                    scores[key] = [loss, round(time.process_time() - begin, 6)]
                for key in policies:
                    db.execute(
                        "insert or ignore into attempts values(?,?,?,?,?)",
                        (name, i, key, scores[key][0], config),
                    )
                    if (
                        db.execute(
                            "select misses from attempts where source=? and episode=? and policy=?",
                            (name, i, key),
                        ).fetchone()[0]
                        != scores[key][0]
                    ):
                        raise ValueError("history drift")
            db.close()
            entries.append(
                dict(
                    start=start,
                    unique=len(set(seq)),
                    choice=selected,
                    frozen=frozen,
                    scores=scores,
                )
            )
        results[name] = dict(rows=len(ids), episodes=entries)
    with (out / "report.json").open("x") as f:
        json.dump(dict(config=config, specs=specs, traces=results), f, indent=2)


if __name__ == "__main__":
    replay(Path(sys.argv[1]))
