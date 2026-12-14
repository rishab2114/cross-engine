"""Synthetic CPU smoke test. Run each size in a fresh Linux process."""
import json
import resource
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "phase2/atom_trials"))
from discover import Library

n = int(sys.argv[1])
papers = [dict(id=str(i), title=f"Sensor calibration study {i}", abstract=[
    f"Our goal is calibration of sensor channel {i}.",
    f"We propose a regression method using filter {i % 41} because noise reduces accuracy.",
    "Results show improved predictions across domains.",
    "However the model requires calibration and remains limited to fixed conditions.",
]) for i in range(n)]
start = time.perf_counter()
lib = Library(papers)
build = time.perf_counter() - start
times = []
for _ in range(5):
    start = time.perf_counter()
    paths = lib.compose("Improve sensor calibration", graph=True)
    times.append(time.perf_counter() - start)
print(json.dumps(dict(works=n, atoms=len(lib.atoms), build_s=round(build, 4),
                      median_compose_s=round(statistics.median(times), 4), rows=len(paths),
                      linux_peak_rss_mib=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1))))
