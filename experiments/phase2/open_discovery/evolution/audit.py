import json
import random
import statistics
from pathlib import Path


def main():
    report = json.loads(Path("trial/report.json").read_text())
    controls = json.loads(Path("controls.json").read_text())
    result = {}
    for name, d in report["traces"].items():
        entries = d["episodes"][8:]
        extra = controls[name][8:]
        rows = []
        for a, b in zip(entries, extra, strict=True):
            row = {k: v[0] for k, v in a["scores"].items()}
            row.update(
                CAR=b["CAR"],
                bounded=b["misses"],
                persistent=row[a["choice"]],
                frozen=row[a["frozen"]],
            )
            rows.append(row)
        metrics = {
            k: dict(
                misses=sum(r[k] for r in rows),
                rate=statistics.mean(r[k] for r in rows) / 4096,
            )
            for k in rows[0]
        }
        for k in ("persistent", "bounded"):
            for base in ("ARC", "CAR", "recent"):
                changes = [r[k] - r[base] for r in rows]
                rng = random.Random(73)
                boot = sorted(
                    statistics.mean(rng.choices(changes, k=len(rows)))
                    for _ in range(2000)
                )
                metrics[k][base] = dict(
                    wins=sum(x < 0 for x in changes),
                    ties=changes.count(0),
                    mean_delta=statistics.mean(changes),
                    interval=[boot[49], boot[1949]],
                )
        result[name] = metrics
    with open("summary.json", "x") as f:
        json.dump(result, f, indent=2)


if __name__ == "__main__":
    main()
