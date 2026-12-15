"""Amendment 8: the integer-count sensitivity removes float tie-splitting without changing the estimand."""
import numpy as np

from discovery import analysis as an


def test_balanced_differences_are_tied_under_integer_counts():
    # 20 questions at 4/10 vs 3/10 and 20 at 2/10 vs 3/10: exactly balanced differences of one slot
    x = np.array([0.4] * 20 + [0.2] * 20)
    y = np.array([0.3] * 40)
    arr = {m: y.copy() for m in an.METHODS}
    arr["G"], arr["R"] = x, y
    sens = an.integer_count_sensitivity(arr, list(range(40)))
    assert abs(sens["G_vs_R"]["p"] - 1.0) < 1e-9  # balanced: no evidence of a difference
    assert sens["G_vs_R"]["rank_biserial"] == 0.0
    reg = an.paired_test(x, y)
    assert reg["mean_diff"] == np.mean(np.rint(x * 10) - np.rint(y * 10)) / 10 or abs(reg["mean_diff"]) < 1e-12


def test_decision_change_is_flagged():
    t = {"p": 0.01}
    sens = {k: {"p": 0.5} for k in ["G_vs_R", "G_vs_P", "G_vs_RN"]}
    sens.update({k: {"p": 0.5, "p_holm": 0.5} for k in ["G_vs_B", "R_vs_B", "RN_vs_B"]})
    others = {k: {"p": 0.5, "p_holm": 0.9} for k in ["G_vs_B", "R_vs_B", "RN_vs_B"]}
    d = an.sensitivity_decisions(t, {"G_vs_P": {"p": 0.5}, "G_vs_RN": {"p": 0.5}}, others, sens)
    assert d["by_comparison"]["G_vs_R"]["decision_changes"] and d["any_decision_change"]


def test_non_integer_rates_are_refused():
    arr = {m: np.array([0.3, 0.2]) for m in an.METHODS}
    arr["G"] = np.array([0.35, 0.2])
    try:
        an.integer_count_sensitivity(arr, [0, 1])
    except ValueError:
        return
    raise AssertionError("expected refusal")
