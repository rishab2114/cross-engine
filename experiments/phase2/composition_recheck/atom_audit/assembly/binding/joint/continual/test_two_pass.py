from two_pass import changes


def test_churn():
    before = [{"qualified": {"a", "b", "x"}}, {"qualified": {"c"}}]
    after = [{"qualified": {"b", "c", "y"}}, {"qualified": set()}]
    gold = [{"qualified": {"a", "b", "c"}}, {"qualified": {"c"}}]
    assert changes(before, after, gold)["qualified"] == dict(
        gained=1, lost=2, kept=1, removed_wrong=1, added_wrong=1
    )
    assert changes(before, before, gold)["qualified"] == dict(
        gained=0, lost=0, kept=3, removed_wrong=0, added_wrong=0
    )
