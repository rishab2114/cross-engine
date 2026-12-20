"""Larger disjoint calibration experiment using the original transformation library."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from scipy.stats import binomtest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from challenge import dump, fit, grid, group, predict
from holdout import fingerprint, source

sys.path.pop(0)

BUDGETS = (8, 16, 32, 64, 128)
ARMS = (
    "transfer",
    "cubic",
    "geometry",
    "target_only",
    "regression",
    "single_cube",
    "degree_transfer",
    "mean",
    "shuffled",
)
TOL = 1e-12


def partition(data):
    groups = {}
    for i, (x, y) in data.items():
        groups.setdefault(group(x), []).append(i)
    keys = sorted(groups)
    if len(keys) <= 2560:
        raise ValueError("insufficient groups")
    cal = [groups[k][0] for k in keys[:2560]]
    test = [i for k in keys[2560:] for i in groups[k]]
    return cal, test


def model(train, x_eval, donor, shuffle):
    x, y = zip(*train)
    p = predict(x, y, x_eval, donor, shuffle)
    for name, degree in [
        ("single_cube", 3),
        ("cubic", 3),
        ("degree_transfer", sum(donor)),
    ]:
        lib = [
            b for b in grid(3) if sum(b) == degree and (name != "single_cube" or 3 in b)
        ]
        best = fit(np.log(x), np.log(y), lib)[0]
        p["profiles"][name] = [best]
        p["forecasts"][name] = np.exp(
            np.log(x_eval) @ best["powers"] + best["log_scale"]
        )
    matrix = np.stack([p["forecasts"][a] for a in ARMS])
    if not np.isfinite(matrix).all() or np.any(matrix <= 0):
        raise ValueError("bad prediction")
    return matrix, {a: v[0] for a, v in p["profiles"].items()}


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def freeze(archive, out):
    out.mkdir(exist_ok=False)
    data, oldcal, _ = source(archive)
    cal, test = partition(data)
    if cal[:256] != oldcal:
        raise ValueError("first 32 changed")
    x_eval = [data[i][0] for i in test]
    frozen = ROOT / "frozen"
    if (
        sha(frozen / "donor.json")
        != json.loads((frozen / "hashes.json").read_text())["donor.json"]
    ):
        raise ValueError("donor drift")
    profiles = json.loads((frozen / "donor.json").read_text())["profiles"]
    orig = json.loads((ROOT / "abalone/lock.json").read_text())["fits"]
    hashes = {}
    for n in BUDGETS:
        matrices = []
        fits = []
        for j in range(0, len(cal), n):
            ids = cal[j : j + n]
            mat, params = model(
                [data[i] for i in ids],
                x_eval,
                profiles["observed"][0]["powers"],
                profiles["shuffled"][0]["powers"],
            )
            if (
                n == 8
                and j < 256
                and (
                    orig[j // 8]["train"] != ids
                    or fingerprint(orig[j // 8]["models"]) != fingerprint(params)
                )
            ):
                raise ValueError("original model mismatch")
            fits.append(dict(train=ids, models=params))
            matrices.append(mat)
        a = out / f"{n}.npy"
        b = out / f"{n}.json"
        np.save(a, np.stack(matrices), allow_pickle=False)
        dump(b, fits)
        hashes.update({a.name: sha(a), b.name: sha(b)})
    dump(
        out / "lock.json",
        dict(
            calibration=fingerprint(cal),
            test=fingerprint(test),
            n_test=len(test),
            arms=ARMS,
            hashes=hashes,
        ),
    )


def compare(delta):
    w = int((delta < -TOL).sum())
    l = int((delta > TOL).sum())
    return dict(
        wins=w,
        ties=len(delta) - w - l,
        losses=l,
        mean=float(delta.mean()),
        median=float(np.median(delta)),
    )


def intervals(d, idx, B=5000):
    # Mean over fits of row-level losses. Preserve multiplicities within each test group.
    nf = len(d)
    counts = np.bincount(idx)
    ng = len(counts)
    grouped = np.array([np.bincount(idx, weights=row) for row in d])
    rng = np.random.default_rng(73)
    values = []
    for start in range(0, B, 100):
        size = min(B - start, 100)
        w = rng.multinomial(nf, np.full(nf, 1 / nf), size=size) / nf
        v = rng.multinomial(ng, np.full(ng, 1 / ng), size=size)
        denom = v @ counts
        conditional = w @ grouped
        values.append(
            np.stack(
                [
                    conditional.sum(axis=1) / len(idx),
                    v @ grouped.mean(axis=0) / denom,
                    np.sum(conditional * v, axis=1) / denom,
                ],
                axis=1,
            )
        )
    return dict(
        zip(
            ("calibration", "test_groups", "joint"),
            np.quantile(np.vstack(values), [0.025, 0.975], axis=0).T.tolist(),
        )
    )


def score(archive, out):
    lock = json.loads((out / "lock.json").read_text())
    data, _, _ = source(archive)
    cal, test = partition(data)
    if (
        fingerprint(test) != lock["test"]
        or fingerprint(cal) != lock["calibration"]
        or list(ARMS) != lock["arms"]
    ):
        raise ValueError("changed split")
    for name, h in lock["hashes"].items():
        if sha(out / name) != h:
            raise ValueError("changed forecasts")
    x, y = zip(*(data[i] for i in test))
    _, idx = np.unique([group(t) for t in x], return_inverse=True)
    idx = idx.ravel()
    report = dict(
        positive=len(data),
        calibration=len(cal),
        test=len(test),
        groups=int(idx.max() + 1),
        excluded_duplicates=len(data) - len(cal) - len(test),
        budgets={},
    )
    for n in BUDGETS:
        mat = np.load(out / f"{n}.npy", allow_pickle=False)
        if mat.shape != (2560 // n, len(ARMS), len(y)):
            raise ValueError("wrong axes")
        errors = np.abs(np.log(mat) - np.log(y))
        if not np.array_equal(mat[:, 1], mat[:, 6]):
            raise ValueError("cubic control mismatch")
        results = {}
        for i, k in enumerate(ARMS):
            results[k] = dict(
                male=float(errors[:, i].mean()),
                mae=float(abs(mat[:, i] - y).mean()),
                **compare((errors[:, 0] - errors[:, i]).mean(axis=1)),
            )
        report["budgets"][n] = results
        if n == 8:
            d = errors[:, 0] - errors[:, 1]
            delta = d.mean(axis=1)
            full = results["cubic"]
            non = full["wins"] + full["losses"]
            report["primary"] = dict(
                first32=compare(delta[:32]),
                additional288=compare(delta[32:]),
                identical=int(np.all(mat[:, 0] == mat[:, 1], axis=1).sum()),
                ci95=intervals(d, idx),
                sign_p=float(binomtest(full["wins"], non).pvalue) if non else None,
            )
            dump(
                out / "paired.json",
                [
                    dict(
                        block=i,
                        transfer=float(errors[i, 0].mean()),
                        cubic=float(errors[i, 1].mean()),
                        delta=float(t),
                    )
                    for i, t in enumerate(delta)
                ],
            )
    dump(out / "results.json", report)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("task", choices=["freeze", "score"])
    cli.add_argument("archive", type=Path)
    cli.add_argument("out", type=Path)
    args = cli.parse_args()
    (freeze if args.task == "freeze" else score)(args.archive, args.out)
