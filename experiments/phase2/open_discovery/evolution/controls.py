"""CAR and equal key-count sensitivity analysis, after inspecting the first replay."""

from episodes import CAP, N, OrderedDict, Path, arc, json, math, trace


def car(seq, c):
    if c < 1:
        raise ValueError("capacity")
    t1, t2, b1, b2 = [OrderedDict() for _ in range(4)]
    p = 0
    miss = 0
    for x in seq:
        if x in t1:
            t1[x] = 1
            continue
        if x in t2:
            t2[x] = 1
            continue
        miss += 1
        if len(t1) + len(t2) == c:
            while True:
                recent = len(t1) >= max(1, p)
                k, bit = (t1 if recent else t2).popitem(last=False)
                if not bit:
                    (b1 if recent else b2)[k] = None
                    break
                t2[k] = 0
            if x not in b1 and x not in b2:
                if len(t1) + len(b1) == c:
                    b1.popitem(last=False)
                elif sum(map(len, (t1, t2, b1, b2))) == 2 * c:
                    b2.popitem(last=False)
        if x in b1:
            p = min(c, p + max(1, len(b2) // len(b1)))
            del b1[x]
            t2[x] = 0
        elif x in b2:
            p = max(0, p - max(1, len(b1) // len(b2)))
            del b2[x]
            t2[x] = 0
        else:
            t1[x] = 0
        assert (
            len(t1) + len(t2) <= c
            and len(t1) + len(b1) <= c
            and sum(map(len, (t1, b1, t2, b2))) <= 2 * c
        )
    return miss


def bounded(requests, c, terms):
    active = {}
    ghost = OrderedDict()
    miss = 0
    for t, x in enumerate(requests):
        if x in active:
            _, last, n, h = active[x]
        else:
            miss += 1
            last, n, h = ghost.pop(x, (t, 0, 0))
            if len(active) == c:
                victim = min(active, key=active.get)
                ghost[victim] = active.pop(victim)[1:]
                if len(ghost) > c:
                    ghost.popitem(last=False)
        n += 1
        h = 1 + h * 2 ** (-(t - last) / 32)
        inputs = dict(recent=t / 32, popular=math.log2(n), fade=math.log2(h) + t / 32)
        active[x] = (sum(inputs[k] for k in terms), t, n, h)
        assert len(active) <= c and len(ghost) <= c
    return miss


def main():
    report = json.loads(Path("trial/report.json").read_text())
    results = {}
    for name, doc in report["traces"].items():
        ids = trace(Path(name))
        records = []
        running = {k: 0 for k in report["specs"]}
        for i, r in enumerate(doc["episodes"]):
            seq = ids[r["start"] : r["start"] + N]
            chosen = min(running, key=lambda k: (running[k], k)) if i else "recent"
            values = {
                k: bounded(seq, CAP, p["terms"]) for k, p in report["specs"].items()
            }
            for k in values:
                running[k] += values[k]
            assert values["recent"] == r["scores"]["recent"][0]
            assert arc(seq, CAP) == r["scores"]["ARC"][0]
            records.append(
                dict(
                    choice=chosen, misses=values[chosen], CAR=car(seq, CAP), all=values
                )
            )
        results[name] = records
    with open("controls.json", "x") as f:
        json.dump(results, f, indent=2)


if __name__ == "__main__":
    main()
