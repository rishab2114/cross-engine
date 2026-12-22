from decision import canonical, parse, retrieve


def test_reject_zero_duplicates_and_nonintegers():
    anchor = (1, 0, 0)
    assert parse("[[2,0,0],[0,0,0],[-4,2,0]]", anchor) == [anchor, (-2, 1, 0)]
    assert parse("[[true,1,0],[1,0,4.0],[1,-5,1]]", anchor) == [anchor]
    assert parse("partial", anchor) == [anchor]
    assert canonical((-2, -4, 0)) == (-1, -2, 0)


def test_same_library_and_reference_counts():
    atoms = [
        {"id": "a", "kind": "cluster", "text": "Reduce cache misses using exponential decay."},
        {"id": "b", "kind": "cluster", "text": "Exponential decay method reduces stale counts."},
        {"id": "c", "kind": "cluster", "text": "Cache method alternatives for time-dependent traffic."},
    ]
    out = retrieve("Reduce cache misses", atoms)
    assert set(out) == {"flat", "facets"}
    for references in out.values():
        assert len({a["id"] for a in references}) == 2
        assert all(a in atoms for a in references)
