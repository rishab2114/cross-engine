import pytest
import numpy as np
from signed_rank import count_contrast


def test_equal_magnitudes_and_zero_cases():
    result = count_contrast([.4,.2]*20,[.3]*40)
    assert result==dict(p=1.,mean_diff=0.,rank_biserial=0.)
    assert count_contrast([.1],[.1])==result


def test_direction_and_denominator():
    a,b = np.arange(1,11)/10, np.zeros(10)
    forward, reverse = count_contrast(a,b),count_contrast(b,a)
    assert forward['p']==reverse['p']
    assert forward['mean_diff']==-reverse['mean_diff']
    assert forward['rank_biserial']==1
    with pytest.raises(ValueError):
        count_contrast([.13],[.1])


def test_pilot_sensitivity_and_refusals():
    import json
    from pathlib import Path
    from compare_counts import compare
    doc=json.loads((Path(__file__).resolve().parents[2]/'results/analysis_pilot.json').read_text())
    assert not any(x['decision_changed'] for x in compare(doc).values())
    with pytest.raises(ValueError):
        compare(dict(doc,status='PROVISIONAL'))
    with pytest.raises(ValueError):
        compare(dict(doc,qset='main'))


def test_absent_measurement():
    from discovery.analysis import _complete_mean
    assert _complete_mean([{},dict(count=3)],'count') is None
    assert _complete_mean([dict(count=0),dict(count=2)],'count')==1
