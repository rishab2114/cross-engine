from clauses import clauses
from direction import assertion


def fake(text):
    return [(w, "NN", "dep", i, "") for i, w in enumerate(text.split())]


def test_clause_boundary():
    row = fake(
        "under load , scheduling lowers latency and reduces jitter . buffer raises cost"
    )
    triples = clauses(row)
    assert len(triples) == 2
    assert all(
        x[3] == ("qualifier", 0, 2) and x[0] == ("factor", 3, 4) for x in triples
    )


def test_no_broadcast():
    row = fake(
        "under load , scheduling lowers latency but under stress , buffering raises cost"
    )
    triples = clauses(row)
    assert len(triples) == 2
    assert len({t[3] for t in triples}) == 2


def test_missing_premise():
    assert not clauses(fake("a simulation shows that efficiency increases profits"))


def test_surface_roles():
    row = fake("prices do not increase demand")
    a = assertion(row, (0, 1), (3, 4), (4, 5))
    assert a.source == "prices" and a.target == "demand" and a.negated
