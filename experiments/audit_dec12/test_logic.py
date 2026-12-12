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
