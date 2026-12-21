set -eu
lib=$(python -c 'import functools,pathlib;print(pathlib.Path(functools.__file__).parent)')
python discover.py "$CATALOG" alien_run/k3/beta_0.7/results.json history.json "$1" "$lib/functools.py" "$lib/heapq.py" "$lib/statistics.py" --cache
