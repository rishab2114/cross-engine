#!/usr/bin/env bash
# Run from discovery/. Pass a fresh output directory and local dataset directory.
set -euo pipefail
out=${1:?supply a fresh directory}
data=${2:?supply directory containing diamonds.csv trees.csv penguins.csv abalone.zip}
export OPENBLAS_NUM_THREADS=1
mkdir "$out"
python challenge.py freeze "$data" "$out/first"
cmp frozen/hashes.json "$out/first/hashes.json"
python challenge.py score "$data" "$out/first" > "$out/first.log"
cmp frozen/results.json "$out/first/results.json"
python sensitivity.py "$data" "$out/first" > "$out/sensitivity.json"
cmp sensitivity.json "$out/sensitivity.json"
python holdout.py freeze "$out/first" "$data/abalone.zip" "$out/second"
cmp abalone/lock.json "$out/second/lock.json"
python holdout.py score "$data/abalone.zip" "$out/second"
cmp abalone/scores.json "$out/second/scores.json"
python calibration.py "$data/abalone.zip" "$out/second" > "$out/calibration.json"
cmp abalone/calibration.json "$out/calibration.json"
python worlds.py > "$out/worlds.json"
cmp worlds.json "$out/worlds.json"
echo 'All archived benchmark receipts reproduced.'
