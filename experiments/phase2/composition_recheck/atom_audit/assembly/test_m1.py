from assembly import assemble, recover, windows
from atoms import bridge, roles, triage
from integrate import proposal
from qualify import decode, links


def test_context():
    ms = [
        (i, i + 1, k, k) for i, k in enumerate(["Method", "Metric", "Task", "Material"])
    ]
    w = windows([(i, i + 1) for i in range(4)], [(0, 2), (2, 4)], 4)
    assert not assemble("x", ms, w["section"])
    assert len(assemble("x", ms, w["document"])) == 1
    assert not assemble("x", ms[:-1], w["document"])
    assert assemble("x", ms, w["document"]) == assemble("x", ms[::-1], w["document"])


def test_hidden():
    a = {1: {("new", "q", "x", "m")}}
    assert recover(a, a)["shared_roles"]["hit5"] == 0
    assert recover(a, {2: a[1]})["shared_roles"]["hit5"] == 1


def test_attach():
    a = ("association", 2, 3)
    b = ("association", 8, 9)
    c = ("epistemic", 7, 8)
    assert list(links([a, b, c])) == [(b, c)]
    assert not list(links([c]))


def test_bio():
    assert decode([["a"], ["b"]], {"a": [0, 2, 3], "b": [0, 0, 1]}) == [[0, 2]]


def test_claim_vs_goal():
    r = dict(
        parent=dict(text="Previous research might explain this"),
        proposed_role="unknown",
        unresolved_reference=True,
        generic_subject=False,
    )
    tags = triage(r, dict(kind="unknown", reason="no_rule"))
    assert set(tags) == {
        "literature_summary",
        "needs_context",
        "speculation_check_support",
    }


def test_direction():
    r = dict(
        passive=True,
        subject=dict(start=2, end=5),
        complement=dict(start=7, end=9),
        preposition=dict(text="in"),
    )
    assert roles(r)["agent"] is None
    r["preposition"]["text"] = "by"
    assert roles(r)["agent"] == [7, 9]


def test_preserve_nonmethod():
    x = proposal(
        dict(resource="Japanese text", purpose="recognition", role="Material"),
        dict(id=3),
    )
    assert x["comparator"] is None and x["status"] == "speculative"


def test_unverified_bridge():
    r = dict(
        uid="a",
        passive=False,
        work="x",
        subject=dict(text="a", start=0, end=1),
        complement=dict(text="capacity", start=2, end=10),
        unresolved_reference=False,
        generic_subject=False,
    )
    other = dict(r, work="y", uid="b", subject=r["complement"])
    assert list(bridge([r, other]))[0]["status"] == "lexical bridge only"
    assert not list(bridge([r, dict(other, unresolved_reference=True)]))


def test_open_role_triples():
    from roles import triples

    a = ("factor", 0, 1)
    b = ("factor", 3, 5)
    p = ("association", 1, 2)
    assert triples({(p, a, "arg0"), (p, b, "arg1")}) == {(a, p, b)}
    assert not triples({(p, a, "arg0"), (("association", 2, 3), b, "arg1")})
