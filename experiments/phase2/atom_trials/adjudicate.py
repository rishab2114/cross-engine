"""Human formalization of one self-run suggestion. No automatic truth judgement."""

from dataclasses import dataclass, replace, asdict
import json


@dataclass(frozen=True)
class Claim:
    work: str
    action: str
    outcome: str
    direction: int
    population: str
    comparator: str
    units: str
    horizon: str
    condition: str


def check(a, b):
    if not a.work or not b.work or a.work == b.work:
        return "check independence"
    if a.direction not in (-1, 1) or b.direction not in (-1, 1):
        return "check direction"
    for key in (
        "action",
        "outcome",
        "population",
        "comparator",
        "units",
        "horizon",
        "condition",
    ):
        x, y = getattr(a, key), getattr(b, key)
        if not x or not y:
            return "seek " + key
        if x != y:
            return "scope mismatch"
    return "possible conflict" if a.direction != b.direction else "same direction"


def challenge():
    a = Claim(
        "A",
        "add index",
        "latency",
        -1,
        "short queries",
        "keyword",
        "ms",
        "steady",
        "warm cache",
    )
    b = replace(a, work="B", direction=1)
    cases = [
        ("opposite", b, "possible conflict"),
        ("same", replace(b, direction=-1), "same direction"),
        ("repeat", replace(b, work="A"), "check independence"),
        ("missing", replace(b, condition=""), "seek condition"),
        ("other load", replace(b, population="long queries"), "scope mismatch"),
        ("other outcome", replace(b, outcome="memory"), "scope mismatch"),
        ("other comparator", replace(b, comparator="dense"), "scope mismatch"),
        ("other units", replace(b, units="s"), "scope mismatch"),
        ("other horizon", replace(b, horizon="startup"), "scope mismatch"),
        ("other condition", replace(b, condition="cold cache"), "scope mismatch"),
        ("unresolved", replace(b, direction=0), "check direction"),
    ]
    return [
        dict(
            case=k,
            reference=y,
            scoped=check(a, x),
            naive_conflict=a.outcome == x.outcome and x.direction == -a.direction,
            input=asdict(x),
        )
        for k, x, y in cases
    ]


if __name__ == "__main__":
    print(json.dumps(challenge(), indent=2))
