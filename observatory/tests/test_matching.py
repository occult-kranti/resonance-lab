import numpy as np
import pandas as pd
import pytest

from scripts.sr_matching import adjust, estimate, numeric, pairs


def test_numeric():
    t = pd.to_datetime(["2020-02-02", "2019-03-03", "2222-01-01"], utc=True)
    x = numeric(t)
    assert x["palindrome"].tolist() == [True, False, False]
    assert x["fibonacci"].all() and x["repeat"].all()
    assert x["ABAB"].tolist() == [True, False, True]
    assert x["same-year-digits"].tolist() == [False, False, True]
    assert x["root8"][0] and x["root9"][1] and x["roots369"][1]


def test_historical_population():
    index = pd.date_range("1961-01-01", "2025-12-31", tz="UTC")
    repeat = numeric(index)["repeat"]
    t, controls, delta = pairs(np.ones(len(index)), repeat, repeat)
    assert len(t) == 779 and np.sum(controls != -1) == 3114 * 2
    assert (delta == 0).all()


def test_complete_pairs_only():
    x = np.arange(100, dtype=float)
    target = np.arange(100) == 50
    x[43] = np.nan
    other = np.arange(100) == 36
    x[71] += 4
    t, c, d = pairs(x, target, target | other)
    assert c.tolist() == [[-1, -1, -1, -1, 29, 71, 22, 78]]
    assert d.tolist() == [-1]
    assert pairs(x, target, target | other, "nonweekly")[2].tolist() == [0]


def test_phase_wrap_and_missing_side():
    x = np.arange(100, dtype=float)
    angle = np.full(100, 180.)
    angle[[1, 20, 50]] = 355
    angle[[12, 70]] = 8
    target = np.isin(x, [1, 50])
    t, c, d = pairs(x, target, target, "phase", angle)
    assert t.tolist() == [50] and c.tolist() == [[20, 70]]
    assert d.tolist() == [5]


def test_resampling():
    assert estimate(np.arange(19), np.ones(19))["p"] is None
    assert estimate(np.repeat(np.arange(9), 5), np.ones(45))["p"] is None
    y = np.repeat(np.arange(12), 3)
    e = estimate(y, np.ones(36))
    assert e["p"] < .01 and e["lower"] == e["upper"] == 1
    assert estimate(y, np.ones(36)) == e
    assert estimate(y, np.zeros(36))["p"] == 1


def test_adjustment():
    out = adjust(pd.DataFrame(dict(p=[None, .02, .01, .4])))
    assert np.isnan(out.holm.iloc[0])
    assert out.holm.iloc[1] == pytest.approx(.04)
    assert out.bh.iloc[1] == pytest.approx(.03)
