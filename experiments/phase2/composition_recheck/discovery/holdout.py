"""Independent table, fixed source and stronger preregistered controls."""

import hashlib
import json
import sys
import zipfile
from pathlib import Path

import numpy as np

from challenge import dump, fit, grid, group, predict


def source(path):
    with zipfile.ZipFile(path) as z:
        raw = z.read("abalone.data")
    if (
        hashlib.sha256(raw).hexdigest()
        != "de37cdcdcaaa50c309d514f248f7c2302a5f1f88c168905eba23fe2fbc78449f"
    ):
        raise ValueError("unexpected source")
    groups = {}
    data = {}
    for i, line in enumerate(raw.decode().splitlines()):
        v = list(map(float, line.split(",")[1:5]))
        if not all(np.isfinite(v)) or min(v) <= 0:
            continue
        groups.setdefault(group(v[:3]), []).append(i)
        data[i] = (v[:3], v[-1])
    ids = sorted(groups)
    calibration = [groups[k][0] for k in ids[:256]]
    test = [i for k in ids[256:] for i in groups[k]]
    return data, calibration, test


def fingerprint(v):
    return hashlib.sha256(json.dumps(v, sort_keys=True).encode()).hexdigest()


def forecasts(folder, archive, out):
    donors = json.loads((folder / "donor.json").read_text())["profiles"]
    if (
        hashlib.sha256((folder / "donor.json").read_bytes()).hexdigest()
        != json.loads((folder / "hashes.json").read_text())["donor.json"]
    ):
        raise ValueError("wrong donor profiles")
    donor = donors["observed"][0]["powers"]
    shuffle = donors["shuffled"][0]["powers"]
    data, cal, test = source(archive)
    test_x = [data[i][0] for i in test]
    out.mkdir(exist_ok=False)
    frozen = []
    for k in range(0, 256, 8):
        ids = cal[k : k + 8]
        x, y = zip(*(data[i] for i in ids))
        r = predict(x, y, test_x, donor, shuffle)
        for name, degree in [
            ("single_cube", 3),
            ("cubic", 3),
            ("degree_transfer", sum(donor)),
        ]:
            lib = [
                p
                for p in grid(3)
                if sum(p) == degree and (name != "single_cube" or 3 in p)
            ]
            prof = fit(np.log(x), np.log(y), lib)
            r["profiles"][name] = prof
            r["forecasts"][name] = np.exp(
                np.log(test_x) @ prof[0]["powers"] + prof[0]["log_scale"]
            ).tolist()
        frozen.append(
            dict(
                train=ids,
                hash=fingerprint(r["forecasts"]),
                models={a: p[0] for a, p in r["profiles"].items()},
            )
        )
        with (out / f"{k // 8}.json").open("x") as f:
            json.dump(r["forecasts"], f, allow_nan=False)
    dump(
        out / "lock.json",
        dict(fits=frozen, test_hash=fingerprint(test), n_test=len(test)),
    )


def evaluate(archive, out):
    data, cal, test = source(archive)
    lock = json.loads((out / "lock.json").read_text())
    if lock["test_hash"] != fingerprint(test) or len(lock["fits"]) != 32:
        raise ValueError("test changed")
    fits = []
    for k, item in enumerate(lock["fits"]):
        row = json.loads((out / f"{k}.json").read_text())
        if fingerprint(row) != item["hash"] or item["train"] != cal[8 * k : 8 * k + 8]:
            raise ValueError("changed fit")
        fits.append(row)
    x, y = zip(*(data[i] for i in test))
    _, idx = np.unique([group(t) for t in x], return_inverse=True)
    idx = idx.ravel()
    n = int(idx.max()) + 1
    scores = {}
    predictions = {a: np.array([r[a] for r in fits]) for a in fits[0]}
    losses = {a: abs(np.log(y) - np.log(p)) for a, p in predictions.items()}
    for a, loss in losses.items():
        delta = losses["transfer"] - loss
        diffs = delta.mean(1)
        numer = np.bincount(idx, weights=delta.mean(0))
        denom = np.bincount(idx)
        rng = np.random.default_rng(73)
        boot = []
        for i in range(50):
            samples = rng.integers(n, size=(100, n))
            boot.extend(numer[samples].sum(1) / denom[samples].sum(1))
        scores[a] = dict(
            mean_log_error=float(loss.mean()),
            mae=float(abs(predictions[a] - y).mean()),
            calibration_p10_p90=np.quantile(loss.mean(1), [0.1, 0.9]).tolist(),
            transfer_minus_arm=float(delta.mean()),
            ci=np.quantile(boot, [0.025, 0.975]).tolist(),
            transfer_win_tie_loss=[
                int(np.sum(mask))
                for mask in (diffs < -1e-12, abs(diffs) <= 1e-12, diffs > 1e-12)
            ],
        )
    return dict(
        positive=len(data),
        calibration=len(cal),
        test_rows=len(test),
        test_groups=n,
        scores=scores,
    )


if __name__ == "__main__":
    op = sys.argv[1]
    args = list(map(Path, sys.argv[2:]))
    if op == "freeze":
        forecasts(*args)
    elif op == "score":
        dump(args[1] / "scores.json", evaluate(*args))
    else:
        raise ValueError("freeze or score")
