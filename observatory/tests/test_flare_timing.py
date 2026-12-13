"""Synthetic boundaries plus independent cross-checks of the station release."""

import numpy as np
import pandas as pd
import pytest

from scripts.flare_timing import LAGS, D, catalog, clear, intervals, series, windows


def fixture():
    # A 14-day grid each side with room to fit both 13-hour windows.
    hour = 15 * 24 + 23
    calendar = ([hour * 60 + 59], {15}, {day: 0 for day in range(-1, 32)})
    return hour, calendar, np.zeros(31 * 24)


def test_cross_midnight_and_full_window():
    t, cal, v = fixture()
    v[t - 6 : t + 7] = np.arange(13) + 100
    v[t - 168 - 6 : t - 168 + 7] = 10
    v[t + 168 - 6 : t + 168 + 7] = 12
    # A missing side at the last offset invalidates a whole pair at all lags.
    v[t + 336 + 6] = np.nan
    counts, _, minutes, values, control = windows(0, v, cal, "all")
    assert counts["pairs"] == 1 and minutes[0] == 59
    assert values[0, 6:8].tolist() == [106, 107]
    assert (control[0] == 11).all()
    v[t - 6] = np.nan
    with pytest.raises(ValueError):
        windows(0, v, cal, "all")


def test_exposure_collapses_and_strict_isolation():
    t, cal, v = fixture()
    cal[0].insert(0, t * 60)
    counts, _, minutes, *_ = windows(0, v, cal, "all")
    assert counts["events"] == 1 and minutes[0] == -1
    with pytest.raises(ValueError):
        windows(0, v, cal, "isolated")


@pytest.mark.parametrize("offset", [-720, 720, -721, 721])
def test_isolation_minute_boundary(offset):
    t, cal, _ = fixture()
    anchor = t * 60 + 59
    cal[0].append(anchor + offset)
    cal[0].sort()
    assert clear(anchor, cal, "isolated", target=True) == (abs(offset) > 720)


def test_catalog_holes_and_controls():
    _t, cal, v = fixture()
    # Control day +7 has no prior file. Its opposite member cannot be reused.
    del cal[2][21]
    assert windows(0, v, cal, "all")[0]["pairs"] == 1
    # A peak outside the 13 hours yet on the control center date blocks that pair.
    cal[1].add(1)
    with pytest.raises(ValueError):
        windows(0, v, cal, "all")
    cal[1].remove(1)
    # Last lag after midnight requires the following date's catalog too.
    cal[2][30] = 1
    with pytest.raises(ValueError):
        windows(0, v, cal, "all")


def test_ci_support_and_resampling():
    years = np.repeat(np.arange(2010, 2020), 2)
    constant = np.full((len(years), 3), 0.05)
    assert np.allclose(intervals(constant, years), 0.05)
    assert intervals(constant[:-2], years[:-2]) == [(None, None)] * 3


def test_hourly_source_values():
    # Independently aggregate Sierra Nevada's six ten-minute labels per hour.
    raw = pd.read_csv(
        D / "sierra.csv.gz",
        usecols=["timestamp", "EW_f1", "NS_f1"],
        index_col="timestamp",
    )
    raw.index = pd.to_datetime(raw.index, utc=True)
    grouped = raw.resample("h")
    hourly = grouped.median().where(grouped.count() >= 3)
    levels = pd.read_csv(
        D / "sierra-hourly.csv",
        usecols=["timestamp", "EW_f1", "NS_f1"],
        index_col="timestamp",
    )
    levels.index = pd.to_datetime(levels.index, utc=True)
    assert hourly.index.equals(levels.index)
    assert np.allclose(hourly, levels, equal_nan=True, atol=1e-7, rtol=0)


def test_independently_reproduce_peak_and_profiles():
    reference = pd.read_csv(D / "event-hours.csv")
    prof = pd.read_csv(D / "flare-timing.csv")
    assert len(prof) == 6 * 2 * 13
    cal = catalog()
    for (station, channel), start, v in series():
        counts, _, _, t, c = windows(start, v, cal, "original")
        row = reference[
            (reference.series == f"{station} {channel} 1 frequency")
            & (reference.event == "All M and X flares")
            & (reference.design == "weekly")
            & (reference.outcome == "level")
        ].iloc[0]
        assert (
            counts["events"],
            counts["complete"],
            counts["matched"],
            counts["pairs"],
        ) == (row.hours, row.eligible, row.matched, row.pairs)
        assert abs((t - c).mean() - row.effect) < 1e-8
        for mode in ("all", "isolated"):
            items = prof[
                (prof.station == station)
                & (prof.channel == channel)
                & (prof.selection == mode)
            ]
            assert np.array_equal(items.lag, LAGS)
            n, _, _, t, c = windows(start, v, cal, mode)
            for field, count in n.items():
                assert (items[field] == count).all()
            expected = (t - c).mean(axis=0)
            assert np.allclose(items.effect, expected)
            assert np.allclose(items.vsPre, expected - expected[:6].mean())
            assert np.allclose(items.target - items.control, items.effect, atol=1e-8)
