"""A learner sees settings and observations. A separate simulator supplies readings."""

import numpy as np


def measure(device, x, c):
    if device == "lamp":
        return c / (4 * np.pi * x * x)
    if device == "spring":
        return c * x
    if device == "cart":
        return c / x
    if device == "filter":
        return c * np.exp(-x)
    raise ValueError(device)


def identify(read):
    candidates = {
        "linear": lambda x: x,
        "inverse": lambda x: 1 / x,
        "inverse_square": lambda x: 1 / (x * x),
        "attenuation": lambda x: np.exp(-x),
    }
    x = np.array([0.5, 1.0, 2.0])
    y = read(x)

    def fit(f):
        z = f(x)
        k = z @ y / (z @ z)
        return float(np.linalg.norm(y - z * k)), k

    name = min(candidates, key=lambda key: fit(candidates[key])[0])
    f = candidates[name]
    _, k = fit(f)
    held = np.array([0.3, 1.4, 3.0, 4.2])
    err = float(np.max(np.abs(k * f(held) - read(held))))
    if not np.isfinite(err) or err > 1e-8:
        raise ValueError("unverified law")
    return dict(law=name, increasing=bool(f(2.0) > f(1.0)), max_error=err)


def lab():
    ds = []
    report = {}
    for device, x, y, c in [
        ("lamp", "distance", "irradiance", "power"),
        ("spring", "extension", "force", "stiffness"),
        ("cart", "mass", "acceleration", "force"),
        ("filter", "depth", "intensity", "illumination"),
    ]:
        info = identify(lambda v: measure(device, v, 5.0))
        report[device] = info
        for verb, passive in (
            [("increases", "increased"), ("raises", "raised")]
            if info["increasing"]
            else [("decreases", "decreased"), ("reduces", "reduced")]
        ):
            for reverse in [False, True]:
                words = (
                    f"{y} is {passive} by {x}" if reverse else f"{x} {verb} {y}"
                ).split()
                q = len(words)
                words += ["at", "constant", c, "."]
                # Roles come from the controlled intervention, not a classifier.
                slots = [
                    ("association", 2 if reverse else 1, 3 if reverse else 2),
                    ("factor", words.index(x), words.index(x) + 1),
                    ("factor", words.index(y), words.index(y) + 1),
                    ("qualifier", q, q + 3),
                ]
                ds.append(
                    dict(
                        tokens=words,
                        entities=[dict(type=t, start=a, end=b) for t, a, b in slots],
                        relations=[
                            dict(head=0, tail=i + 1, type=t)
                            for i, t in enumerate(["arg0", "arg1", "modifier"])
                        ],
                    )
                )
    return ds, report
