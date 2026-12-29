import json
from pathlib import Path

from alignment import align, scores
from run import ARMS, PAIRS, make_prompt, parse, review_packet

SOURCES = json.loads(Path("sources.v1.json").read_text())


def test_source_anchors_and_fixed_pairs():
    for source in SOURCES.values():
        for row in source["quote"]:
            assert row["quote"] in source["raw"]
    for pair in PAIRS:
        for arm in ARMS:
            evidence, prompt = make_prompt(SOURCES, *pair, arm)
            assert len(evidence) == 2 and all(s in prompt for s in evidence)
            assert prompt.count("Source A:") == prompt.count("Source B:") == 1


def test_alignment_keeps_unmatched_candidates():
    assert len(scores(SOURCES)) == 12
    result = align({"condition": "finite budget"}, {"method": "finite budget"})
    assert result["score"] == 0 and result["unmatched_donor"] == ["condition"]
    result = align({"condition": "finite budget"}, {"condition": "finite budget"})
    assert result["score"] == 1 and not result["unmatched_donor"]


def test_blind_packet_and_malformed_responses():
    assert parse('{"question":"x"}') is None
    answer = parse('{"question":"q","comparator":"c","metric":"m","assumption":"a"}')
    records = [
        {"pair": pair, "arm": arm, "parsed": answer, "response": ""}
        for pair in PAIRS
        for arm in ARMS
    ]
    packet, key = review_packet(SOURCES, records)
    assert len(packet) == len(key) == 9
    assert all("arm" not in row and "pair" not in row for row in packet)
    assert all(all(v is None for v in row["assessment"].values()) for row in packet)


def test_review_scorer_rejects_blank_or_duplicate_reviews():
    from score_reviews import CRITERIA, score

    key = {"Q01": {"arm": "raw"}}
    labels = dict.fromkeys(CRITERIA, "yes")
    row = {"code": "Q01", "assessment": labels}
    assert score(key, [[row], [row]])["agreement"]["donor_grounded"] == {
        "equal": 1,
        "total": 1,
    }
    for bad in [[row, row], [{"code": "Q01", "assessment": {}}]]:
        try:
            score(key, [bad])
        except ValueError:
            continue
        raise AssertionError("Invalid review was accepted")
