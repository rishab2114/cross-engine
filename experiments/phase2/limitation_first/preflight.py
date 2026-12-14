"""Allocation advice for a specified limitation. Never discard proposals."""

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Proposal:
    change: str
    limitation: str
    evidence: str
    mechanism: str
    prediction: str
    falsifier: str
    baseline: str
    invariant_reason: str = ""


def advise(proposal, *, exposed, positive, changed, delta_interval=None):
    """Separate proof, observed response, test adequacy and incremental value."""
    if not (0 <= positive <= exposed and 0 <= changed <= exposed):
        raise ValueError("inconsistent counts")
    if delta_interval is not None and not (
        -1 <= delta_interval[0] <= delta_interval[1] <= 1
    ):
        raise ValueError("invalid paired interval")
    if proposal.invariant_reason and changed:
        raise ValueError("diagnostic contradicts invariance claim")
    missing = [
        k
        for k, v in asdict(proposal).items()
        if k != "invariant_reason" and not v.strip()
    ]
    if missing:
        return "document missing fields: " + ", ".join(missing)
    if proposal.invariant_reason:
        return "defer for this limitation: unchanged by construction"
    if not exposed or positive in (0, exposed):
        return "seek a diagnostic with positives and negatives"
    if not changed:
        return "inspect absent response before training"
    if delta_interval is None:
        return "reference or unmeasured: establish incremental value"
    if delta_interval[1] <= 0:
        return "retain simpler control"
    if delta_interval[0] <= 0:
        return "uncertain: defer scale-up"
    return "candidate for independent small replication"


def review(record):
    """Preserve the input, including alternative ideas and unscored evidence."""
    if "proposal" not in record:
        return {**record, "advice": "document the proposed mechanism first"}
    p = Proposal(**{k: record["proposal"].get(k, "") for k in Proposal.__annotations__})
    evidence = record.get("diagnostic")
    if evidence is None:
        return {
            **record,
            "advice": "record a cheap diagnostic before allocating training",
        }
    args = {k: evidence[k] for k in ["positive", "exposed", "changed"]}
    return {
        **record,
        "advice": advise(p, **args, delta_interval=evidence.get("delta_interval")),
    }


if __name__ == "__main__":
    import json
    import sys

    for line in sys.stdin:
        print(json.dumps(review(json.loads(line))))
