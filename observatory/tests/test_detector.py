"""Synthetic fixtures only. None of these values enter an observation product."""
import numpy as np
import pandas as pd
import pytest

from scripts.sr_detector import days, episodes, score


def fixture(n=61, cadence="h"):
    stride = 24 if cadence == "h" else 1
    index = pd.date_range("2023-03-01", periods=n*stride, tz="UTC", freq=cadence)
    return pd.Series(np.arange(n*stride, dtype=float) // stride, index=index)


@pytest.mark.parametrize("cadence", ["h", "D"])
def test_excludes_self_and_centers_on_same_hour(cadence):
    s = fixture(cadence=cadence)
    if cadence == "h":
        s.loc[s.index.hour != 0] = -999
    s.loc["2023-03-31 00:00"] = 1000
    row = score(s, cadence).loc["2023-03-31 00:00"]
    assert row.comparators == 56
    assert row.baseline == 30 and row.mad == 14.5
    assert row.z == pytest.approx(970 / (1.4826 * 14.5)) and row.flag
    assert row.status == "high"


def test_zero_mad_is_unscorable():
    s = fixture() * 0
    s.iloc[34] = 100
    assert score(s, "h").z.isna().all()


def test_minimum_twenty():
    assert score(fixture(20), "h").z.isna().all()
    assert score(fixture(21), "h").z.notna().all()


def test_signed_strict_threshold():
    s = fixture()
    s.iloc[6] = -100
    z = score(s, "h").z.iloc[6]
    assert score(s, "h", threshold=-z).status.iloc[6] == "valid"
    assert score(s, "h", threshold=-z - 1e-6).status.iloc[6] == "low"


def test_invalid_distinct_and_excluded():
    s = fixture()
    s.iloc[:2] = [np.inf, np.nan]
    bad = s == 1
    a = score(s, "h", invalid=bad)
    assert a.status.iloc[:2].tolist() == ["invalid", "missing"]
    assert a.comparators.iloc[0] == 27
    assert a.status.iloc[24] == "invalid"
    assert len(episodes(a, "h")) == 3


def test_documented_missing_day():
    s = fixture()
    s.iloc[0:24] = np.nan
    slots = score(s, "h")
    day = days(slots, "h").iloc[0]
    assert day.missing_rate == 1 and not day.eligible and np.isnan(day.flag_rate)
    assert slots.iloc[24].comparators == 28


def test_eligibility_at_threshold():
    s = fixture()
    s.iloc[0:4] = np.nan
    s.iloc[24:29] = np.nan
    s.iloc[48:54] = np.nan
    table = days(score(s, "h"), "h")
    assert table.eligible.iloc[:3].tolist() == [True, False, False]
    assert table.bins.iloc[:3].tolist() == [4, 4, 3]


def test_partial_coverage_not_daily_sample():
    s = fixture().iloc[1:]
    day = days(score(s, "h"), "h").iloc[0]
    assert day.scored == 23 and not day.eligible and np.isnan(day.missing_rate)


def test_unknown_slots_split_at_boundaries():
    s = fixture()
    s.iloc[20:28] = np.nan
    s = s.drop(s.index[23:25])
    a = score(s, "h")
    assert len(a) == len(s)
    e = episodes(a, "h")
    assert e.hours.tolist() == [3, 3] and e.seconds.tolist() == [10800]*2
    assert e.left_censored.tolist() == [False, True]
    assert e.right_censored.tolist() == [True, False]
    assert e.iloc[1].previous == s.index[19] and e.iloc[0].next == s.index[26]
    assert e.iloc[0].end == s.index[22] + pd.Timedelta(hours=1)


def test_daylight_saving_and_midnight():
    s = fixture()
    s.loc["2023-03-11 23:00":"2023-03-12 07:00"] = np.nan
    row = episodes(score(s, "h"), "h", local_zone="America/New_York").iloc[0]
    assert row.hours == 9 and row.local_start.hour == 18 and row.local_end.hour == 4
    assert row.end.hour == 8


def test_daily_only():
    s = fixture(10, "D")
    s.iloc[-2:] = np.nan
    a = score(s, "D")
    assert days(a, "D").eligible.sum() == 8 and a.z.isna().all()
    row = episodes(a, "D").iloc[0]
    assert row.days == 2 and row.right_censored and pd.isna(row.next)


def test_no_episodes():
    assert episodes(score(fixture(), "h"), "h", local_zone="UTC").empty


def test_all_missing():
    s = fixture()
    s[:] = np.nan
    row = episodes(score(s, "h"), "h").iloc[0]
    assert row.left_censored and row.right_censored and row.days == 61


def test_malformed_grid():
    s = fixture()
    for series in [s[::-1], s.tz_localize(None), s.shift(freq="15min"),
                   pd.concat([s, s]), s.iloc[:0]]:
        with pytest.raises(ValueError):
            score(series, "h")
    with pytest.raises(ValueError):
        score(s, "unknown")


def test_sparse_against_direct_medians():
    sample = fixture(180).sample(frac=.8, random_state=56).sort_index()
    for radius in (14, 28, 56):
        result = score(sample, "h", radius=radius)
        for t, row in result.iloc[::100].iterrows():
            delta = abs(sample.index - t)
            values = sample[(sample.index.hour == t.hour) & (delta.days <= radius)
                            & (delta.days > 0)]
            median = np.median(values)
            assert row.comparators == len(values)
            assert row.baseline == median and row.mad == np.median(abs(values - median))


def test_half_hourly():
    from scripts.sr_detector import half_hourly
    x = pd.Series([1., np.nan, np.nan, 3., np.nan, np.nan, 3., 4.],
                  index=pd.date_range("2023-01-01", periods=8, freq="30min", tz="UTC"))
    native, hourly = half_hourly(x)
    assert hourly.iloc[[0, 1, 3]].tolist() == [1., 3., 3.5]
    assert pd.isna(hourly.iloc[2])
    event = episodes(native, "30min")
    assert event.hours.tolist() == [1., 1.]
    assert event.iloc[0].start.minute == 30
    with pytest.raises(ValueError):
        score(x, "30min")
