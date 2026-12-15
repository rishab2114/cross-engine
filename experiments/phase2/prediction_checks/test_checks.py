from checks import jaccard, leave_one_out, required_fields, same_prediction, source_swap

GOOD = """**Intervention:** Add sense-tagged relation pairs from Chen & de Melo to CBOW training.
**Assumption:** Relation pairs separate senses of polysemous words.
**Predicted Change:** Accuracy on the ambiguous MRPC subset rises by at least 2 points.
**Comparator:** Plain CBOW with identical tokens, vocabulary and dimension, and a shuffled-pair arm.
**Metric:** Paraphrase accuracy and F1 on held-out MRPC pairs.
**Failure Condition:** The paired 95% CI for the ambiguous-minus-unambiguous gain includes 0."""

TEMPLATE = """**Intervention:** Combine resources X and techniques Y for task Z.
**Assumption:** The combination of resources X and techniques Y will improve task Z.
**Predicted Change:** The combination of resources X and techniques Y will improve task Z.
**Comparator:** The combination will be compared with the traditional approach.
**Metric:** The combination will be evaluated using a set of metrics.
**Failure Condition:** The combination of resources X and techniques Y will fail to improve task Z."""


def test_good_passes_template_fails():
    g, t = required_fields(GOOD), required_fields(TEMPLATE)
    assert g["passes"] and g["passes_strict"] and g["metric_concrete"] and g["magnitude_stated"] and g["falsifier_has_threshold"]
    assert not t["passes"]
    assert t["falsifier_is_negated_prediction"] and t["prediction_restates_assumption"]
    assert not t["metric_concrete"] and not t["comparator_concrete"]


def test_plain_field_labels_parse():
    plain = GOOD.replace("**", "")
    assert required_fields(plain)["passes_strict"]


def test_missing_fields_reported():
    assert "metric" in required_fields("**Intervention:** x\n**Predicted Change:** y increases")["missing_fields"]


def test_harness_detects_template_and_restatement():
    always = lambda obj, srcs: TEMPLATE              # ignores its sources
    echo = lambda obj, srcs: GOOD if "s1" in srcs else TEMPLATE  # driven by source s1 alone
    assert source_swap(always, "o", ["s1", "s2"], ["d1", "d2"])["template_driven"]
    assert not source_swap(echo, "o", ["s1", "s2"], ["d1", "d2"])["template_driven"]
    assert leave_one_out(echo, "o", ["s1", "s2"])["restates_single_source"]


def test_unparsed_outputs_are_not_the_same_prediction():
    assert jaccard("", "") == 0.0
    assert not same_prediction("free text", "other free text")
    assert same_prediction(GOOD, GOOD)


def test_named_baseline_is_concrete():
    named = GOOD.replace("Plain CBOW with identical tokens, vocabulary and dimension, and a shuffled-pair arm.",
                         "The standard baseline BM25 on MS MARCO.")
    assert required_fields(named)["comparator_concrete"]
    assert not required_fields(TEMPLATE)["comparator_concrete"]
    cited = GOOD.replace("Plain CBOW with identical tokens, vocabulary and dimension, and a shuffled-pair arm.",
                         "Existing methods, such as the one described in [1].")
    assert not required_fields(cited)["comparator_concrete"]  # a citation marker is not a named comparator


def test_numeric_falsifier_is_not_a_negation():
    pred = GOOD.replace("The paired 95% CI for the ambiguous-minus-unambiguous gain includes 0.",
                        "Accuracy on the ambiguous MRPC subset does not rise by at least 2 points.")
    assert not required_fields(pred)["falsifier_is_negated_prediction"]


def test_signed_number_states_direction():
    f = required_fields(GOOD.replace("Accuracy on the ambiguous MRPC subset rises by at least 2 points.", "+2.0 accuracy points (a guess)."))
    assert f["direction_stated"] and f["passes_strict"]
    assert not required_fields(GOOD.replace("rises by at least 2 points", "changes in the range 2-3"))["direction_stated"]
