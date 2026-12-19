"""Conditional predictions. Only the closed parser provides executable operands."""

from itertools import pairwise

from sympy import Rational as Q

from alignment import align
from representation import digest

# Dimension and exact multiplier to the canonical unit. No affine temperatures.
UNITS = {
    u: (dim, Q(scale))
    for dim, items in {
        "power": {"W": 1, "kW": 1000, "mW": "1/1000"},
        "energy": {"J": 1, "kJ": 1000, "MJ": 1000000},
        "pressure": {"Pa": 1, "kPa": 1000, "MPa": 1000000},
        "force": {"N": 1, "kN": 1000},
        "voltage": {"V": 1, "mV": "1/1000"},
        "current": {"A": 1, "mA": "1/1000"},
        "speed": {"m/s": 1, "km/h": "5/18"},
        "temperature difference": {"K": 1},
        "volume rate": {"L/s": 1, "mL/s": "1/1000"},
        "duration": {"s": 1, "ms": "1/1000", "min": 60},
        "length": {"m": 1, "cm": "1/100", "mm": "1/1000"},
        "mass": {"kg": 1, "g": "1/1000"},
    }.items()
    for u, scale in items.items()
}


def convert(a, b):
    if a in UNITS and b in UNITS and UNITS[a][0] == UNITS[b][0]:
        return UNITS[a][1] / UNITS[b][1]
    return None


def slope(t):
    if t.kind == "affine":
        return Q(t.parameters["gain"])
    if t.kind == "signed":
        return (
            (1 if t.operation == "increase" else -1)
            * Q(t.parameters.get("dy", "1"))
            / Q(t.parameters.get("dx", "1"))
        )


def compose(inv, path):
    ts = [inv.transforms[key] for key in path]
    a, z = ts[0], ts[-1]
    loop = [t.kind for t in ts] == ["delay", "feedback"]
    evidence = [inv.support[k] for k in path]
    blockers = []
    links = []
    assumptions = [
        "Shared names refer to the same quantity and measurement protocol",
        "The source laws hold together in the target regime",
    ]
    if len({(t.conditions, t.assumptions) for t in ts}) > 1:
        blockers.append("scope mismatch")
    if any(t.uncertainty for t in ts):
        blockers.append("uncertain premise")
    for x, y in pairwise(ts):
        target = y.state if loop else y.inputs[0]
        if x.output != target:
            blockers.append(f"missing bridge from {x.output} to {target}")
        ratio = Q(1)
        if x.output_unit or y.input_unit:
            ratio = convert(x.output_unit, y.input_unit)
            if ratio is None:
                blockers.append("incompatible or unknown intermediate units")
        links.append(
            {
                "output": x.output,
                "input": target,
                "role": "measurement" if loop else "input",
                "factor": str(ratio) if ratio is not None else None,
            }
        )
    if not loop and any(slope(t) is None for t in ts):
        blockers.append("unsupported operator")
    if not loop and len({a.inputs[0], *(t.output for t in ts)}) != len(ts) + 1:
        blockers.append("possible cycle")
    if any(u and u not in UNITS for t in ts for u in (t.input_unit, t.output_unit)):
        blockers.append("unknown unit")
    opposition = {}
    for t in ts:
        if slope(t) is not None:
            opposition[t.key] = [
                u.key
                for u in inv.transforms.values()
                if u.inputs == t.inputs
                and u.output == t.output
                and slope(u) is not None
                and slope(u) * slope(t) < 0
            ]
    prediction = {
        "observable": z.output,
        "intervention": None,
        "comparator": None,
        "direction": None,
        "magnitude": None,
        "unit": z.output_unit,
        "horizon": None,
        "falsifier": None,
        "formula": None,
    }
    alternative = "A common driver accounts for the association without transfer"
    if loop and not blockers:
        gain = Q(z.parameters["gain"])
        stable = 0 < gain < 1
        original = 0 < gain < 2
        assumptions.extend(
            [
                "Constant reference and gain",
                "Only the state measurement is delayed",
                "Linear unconstrained dynamics",
            ]
        )
        prediction.update(
            observable=f"{z.output} error convergence for all initial histories",
            intervention="Delay the state measurement by one sample",
            comparator={"delay": 0, "converges": bool(original)},
            direction="converges" if stable else "not asymptotically stable",
            horizon="asymptotic",
            formula=f"characteristic polynomial r² - r + ({gain})",
            falsifier="Check whether both characteristic roots lie inside the unit circle and compare with prediction",
        )
        alternative = (
            "A delay in the reference alone leaves the homogeneous dynamics unchanged"
        )
    elif not blockers:
        quantitative = all(t.parameters for t in ts)
        g, b = Q(1), Q(0)
        for i, t in enumerate(ts):
            mult = slope(t) * (Q(links[i - 1]["factor"]) if i else 1)
            g, b = g * mult, b * mult + Q(t.parameters.get("offset", "0"))
        direction = "increase" if g > 0 else "decrease" if g < 0 else "unchanged"
        assumptions.append("No other path changes the response during measurement")
        if quantitative:
            assumptions.append("Linear response over the stated perturbation")
        prediction.update(
            intervention={
                "variable": a.inputs[0],
                "change": "+1" if quantitative else "small increase",
                "unit": a.input_unit,
            },
            comparator="unchanged input with matched conditions",
            direction=direction,
            magnitude=str(g) if quantitative else None,
            formula=f"{z.output} = ({g})*{a.inputs[0]} + ({b})"
            if all(t.kind == "affine" for t in ts)
            else None,
            falsifier=f"Measure {z.output} against matched controls. An effect inconsistent with the predicted change beyond measurement uncertainty challenges the chain.",
        )
    return {
        "id": digest(["compose-v1", path]),
        "operator": "feedback" if loop else "sequence",
        "transformations": path,
        "support": evidence,
        "links": links,
        "assumptions": assumptions,
        "scope": [
            {"conditions": t.conditions, "assumptions": t.assumptions} for t in ts
        ],
        "status": "unresolved" if blockers else "conditional",
        "unresolved": blockers,
        "prediction": prediction,
        "possible_counterevidence": opposition,
        "alternative": alternative,
        "prior_art": {
            "query": " ".join([a.inputs[0], *(t.operation for t in ts), z.output]),
            "checked": False,
        },
    }


def portfolio(inv):
    # Exhaustive directed pairs for small M1 episodes. Extend explicit chains one hop.
    for i, a in inv.transforms.items():
        for j, b in inv.transforms.items():
            if i == j:
                continue
            yield compose(inv, [i, j])
            if i < j:
                yield dict(
                    id=digest(["analogy", i, j]),
                    operator="analogy",
                    **align(a, b),
                    support=[inv.support[i], inv.support[j]],
                )
            if a.output == b.inputs[0]:
                for k, c in inv.transforms.items():
                    if k not in (i, j) and b.output == c.inputs[0]:
                        yield compose(inv, [i, j, k])
