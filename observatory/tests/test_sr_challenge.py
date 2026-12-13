"""Synthetic null and reference implementation checks for the diagnostic analyses."""
import numpy as np
import pandas as pd
import pytest
import statsmodels.api as sm

from scripts.sr_challenge import exact_signs, regression, rotation_test
from scripts.verify_overlap import score_one


def test_exact_sign_count_includes_ties():
    out = exact_signs(np.array([2000, 2000, 2001, 2002]), np.array([.75, .25, 1., 0.]))
    assert out["assignments"] == 8 and out["extreme"] == 4
    assert out["positive"] == 2 and out["zero"] == 1


def test_rotation_keeps_constant_outcome_null():
    t = pd.date_range("1999-01-01", "2001-12-31", tz="UTC")
    events = pd.Series((t.month == t.day).astype(int), index=t)
    out = rotation_test(t, np.ones(len(t)), events, "weekly", 0., n=37)
    assert out["rotations"] == 37 and out["tail_fraction"] == 1
    assert out["null_lower"] == out["null_upper"] == 0


def test_calendar_hac_agrees_with_statsmodels_on_full_grid():
    rng = np.random.default_rng(731)
    dates = pd.date_range("1999-01-01", "2001-12-31", tz="UTC")
    frame = pd.DataFrame(rng.normal(size=(len(dates), 4)), index=dates,
                         columns=["kp", "flux", "level", "support"])
    year = pd.get_dummies(dates.year, drop_first=True, dtype=float)
    month = pd.get_dummies(dates.month, drop_first=True, dtype=float)
    X = sm.add_constant(np.column_stack([frame[["kp", "flux", "support"]], year, month]))
    fit = sm.OLS(frame.level.to_numpy(), X).fit(cov_type="HAC",
                                                cov_kwds={"maxlags":28, "use_correction":False})
    actual = regression(frame, add_support=True)
    assert actual["coefficient"] == pytest.approx(fit.params[1])
    assert actual["standard_error"] == pytest.approx(fit.bse[1])


def test_independent_standard_library_recomputation():
    data = {24*h: h for h in range(57)}
    data[24*28] = 50
    data[24*28+1] = 2000
    scores = score_one(data)
    assert scores[24*28] == pytest.approx(22 / (1.4826 * 14.5))
    assert 24*28+1 not in scores
