from pathlib import Path
import runpy

import pytest

r = runpy.run_path(str(Path(__file__).with_name("run.py")))
row = dict(id="W1", year=2005, abstract="text", sampling_stratum="subfield_1234",
           primary_subfield_id="1234", primary_field_id="11", topic_id="T100",
           topic_assignments=[{"field": {"id":"17"}}], publication_date="2005-02-01",
           license=None, is_retracted=False, doi="https://doi.org/10.1/AbC")
filt = "primary_topic.subfield.id:1234,topics.field.id:17"


def check(rows, prior=()):
    return r["validate_shard"](rows, "subfield_1234", 2000, 2009, set(), len(rows), filt, prior)


@pytest.mark.parametrize("bad", [dict(primary_subfield_id="1502"),dict(topic_assignments=[]),
                                  dict(is_retracted=True),dict(publication_date="2010-01-01"),
                                  dict(abstract=" "),dict(year=2026)])
def test_invalid(bad):
    with pytest.raises(ValueError):
        check([dict(row, **bad)])


def test_identity():
    assert check([row]) == {"W1"}
    with pytest.raises(ValueError):
        check([row,dict(row,id="W2",doi="doi:10.1/abc")])
    with pytest.raises(ValueError):
        check([row], {"10.1/abc"})
    with pytest.raises(ValueError):
        check([row,row])


def test_checkpoint(tmp_path):
    path = tmp_path / "sample.jsonl"
    r["atomic_rows"](path,[row])
    r["atomic_json"](path.with_suffix(".json"),dict(spec=[filt],sha256=r["digest"](path)))
    assert r["verify_checkpoint"](path,[filt]) == [row]
    with pytest.raises(ValueError):
        r["verify_checkpoint"](path,["changed"])
    path.write_text("changed")
    with pytest.raises(ValueError):
        r["verify_checkpoint"](path,[filt])


def test_plan():
    names = sorted(set(r["COMBO_SUBFIELDS"].values()) | {r["COMBO_LAW"]})
    tax = [dict(id=str(i), display_name=names[i] if i<len(names) else str(i))
           for i in [*range(250),1502,3614]]
    for proxies in [{}, {"1502":["T123"]},{"1502":["T1"],"3614":["bad"]}]:
        with pytest.raises(ValueError):
            r["plans"](tax,proxies)
    plan = r["plans"](tax,{"1502":["T1"],"3614":["T2"]})
    assert sum(q for n,_,_,_,q in plan if n.startswith("subfield_")) == 100000
    assert r["matches"](row,"primary_topic.id:T100|T200")
    assert not r["matches"](row,"primary_topic.field.id:17")
