"""CPU overhead on a short fixed subset, excluding trace construction."""

from time import process_time
import statistics, json
from online import episode
from cache_lab import simulate, trace

requests = [trace(k, 1000) for k in ("stable", "shift", "scan", "uniform")]


def measure(fn):
    t = process_time()
    for req in requests:
        fn(req)
    return process_time() - t


def live(req):
    for _ in episode(req):
        pass


def baseline(req):
    return simulate(req, ("cost",))


times = {"baseline": [], "online": []}
for i in range(5):
    for k, fn in [("baseline", baseline), ("online", live)][:: 1 if i % 2 == 0 else -1]:
        times[k].append(measure(fn))
print(
    json.dumps(
        dict(
            cpu_seconds=times,
            ratio=statistics.median(times["online"])
            / statistics.median(times["baseline"]),
        )
    )
)
