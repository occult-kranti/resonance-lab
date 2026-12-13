"""Check the compressed profiles, observation grids, flags and daily summaries."""

from __future__ import annotations

import gzip
import json
from datetime import datetime, timedelta
from pathlib import Path
from statistics import median

import numpy as np
import pandas as pd
import pytest

from scripts.hourly_profiles import compress, profile
from scripts.sr_analysis import Record

DATA = Path(__file__).resolve().parents[1] / "data"
TRACES = DATA / "traces"


def daily_fixture():
    dates = pd.date_range("2020-01-01", periods=33, freq="D", tz="UTC")
    dates = dates.delete(13)
    s = pd.Series(np.arange(len(dates), dtype=float), index=dates)
    s.iloc[10] = np.nan
    s.iloc[19] = 2000.0
    rec = Record("HRN", "EW", 1, "peak", s, "D", pd.Series("file", index=dates))
    rows = [
        [day.strftime("%Y-%m-%d"), 1, None, None, None, int(i != 10), int(i == 19)]
        for i, day in enumerate(dates)
    ]
    return rec, dict(**rec.header, dates=rows)


def test_missing_measurement_retains_its_comparison_median():
    rec, daily = daily_fixture()
    trace = profile(rec, daily)
    assert "2020-01-14" not in trace
    missing = trace["2020-01-11"]
    assert missing[0] == [None] and missing[2] == [None]
    assert missing[1] == [median(rec.values.dropna())]
    assert trace["2020-01-21"][2][0] > 3.5


def test_rejects_inconsistent_series_dates_and_flags():
    rec, daily = daily_fixture()
    with pytest.raises(ValueError, match="series"):
        profile(rec, dict(daily, mode=2))
    with pytest.raises(ValueError, match="grid"):
        profile(rec, dict(daily, dates=daily["dates"][:-1]))
    daily["dates"][19][6] = 0
    with pytest.raises(ValueError, match="counts"):
        profile(rec, daily)


def test_compression_is_repeatable_and_preserves_threshold_neighbors():
    high = float(np.nextafter(3.5, np.inf))
    sample = {"2021-01-01": [[1.0, None, 2.0], [None, 0.0, 1.0], [high, 3.5, -high]]}
    packed = compress(sample)
    assert packed == compress(sample)
    assert json.loads(gzip.decompress(packed)) == sample
    with pytest.raises(ValueError):
        compress({"invalid": [float("nan")]})


def check_daily_summary(rows, source, z):
    """Independent statistics. days.json retains seven decimal places."""
    valid = np.isfinite(source)
    n = valid.sum(axis=1)
    scored = np.isfinite(z).sum(axis=1)
    flags = (abs(z) > 3.5).sum(axis=1)
    expected = np.column_stack(
        [
            np.full(len(n), source.shape[1]),
            n,
            source.shape[1] - n,
            np.zeros(len(n)),
            scored,
            flags,
        ]
    )
    np.testing.assert_array_equal(expected, [r[1:7] for r in rows])
    stats = np.full((len(n), 5), np.nan)
    x = source[n > 0]
    stats[n > 0, :4] = np.column_stack(
        [
            np.nanmedian(x, axis=1),
            np.nanmean(x, axis=1),
            np.nanmin(x, axis=1),
            np.nanmax(x, axis=1),
        ]
    )
    if (n > 1).any():
        stats[n > 1, 4] = np.nanstd(source[n > 1], ddof=1, axis=1)
    np.testing.assert_allclose(
        stats,
        np.array([r[7:12] for r in rows], float),
        atol=5.1e-8,
        rtol=0,
        equal_nan=True,
    )
    if z.shape[1] == 1:
        eligible = n == 1
    else:
        bins = np.isfinite(z).reshape(len(n), 4, 6).any(axis=2)
        eligible = (scored >= 20) & bins.all(axis=1)
    np.testing.assert_array_equal(eligible, [r[12] for r in rows])


def check_direct_medians(trace):
    """Reconstruct selected UTC date windows without importing the detector."""
    dates = list(trace)
    for key in [dates[0], dates[len(dates) // 2], dates[-1]]:
        target = datetime.fromisoformat(key)
        peers = [
            (target + timedelta(days=d)).date().isoformat() for d in range(-28, 29) if d
        ]
        actual, baseline, z = trace[key]
        for hour, value in enumerate(actual):
            sample = [
                trace[p][0][hour]
                for p in peers
                if p in trace and trace[p][0][hour] is not None
            ]
            center = median(sample) if sample else None
            assert baseline[hour] == center
            mad = median(abs(x - center) for x in sample) if sample else None
            if value is None or len(sample) < 20 or not mad:
                assert z[hour] is None
            else:
                assert z[hour] == (value - center) / (1.4826 * mad)


def test_all_trace_files_against_native_sources_days_and_score_register():
    daily = json.loads((DATA / "days.json").read_text())
    assert len(daily) == 25
    assert {p.name for p in TRACES.glob("*.json.gz")} == {
        f"{i}.json.gz" for i in range(25)
    }
    nck = pd.read_csv(DATA / "nck.csv")
    hrn = pd.read_csv(DATA / "hrn.csv")
    sn = pd.read_csv(DATA / "sierra-hourly.csv")
    polar = pd.read_csv(DATA / "polar.csv")
    flags = pd.read_csv(DATA / "scores.csv")
    matched = 0
    for i, series in enumerate(daily):
        trace = json.loads(gzip.decompress((TRACES / f"{i}.json.gz").read_bytes()))
        rows = series["dates"]
        assert list(trace) == [row[0] for row in rows]
        station, channel, mode, metric = [
            series[key] for key in ("station", "channel", "mode", "metric")
        ]
        array = np.asarray(list(trace.values()), dtype=float)
        width = 1 if station == "HRN" else 24
        assert array.shape == (len(rows), 3, width)
        assert not np.isinf(array).any()
        values, baseline, z = array.transpose(1, 0, 2)
        if station == "NCK":
            native = nck[metric[0] + str(mode)].to_numpy().reshape(-1, 48)
            readings = np.nanmedian(native.reshape(-1, 24, 2), axis=2)
        elif station == "HRN":
            native = readings = hrn.SR_max.to_numpy().reshape(-1, 1)
        elif station == "SN":
            field = f"{metric[0]}{mode}" if mode else "psi"
            native = readings = sn[channel + "_" + field].to_numpy().reshape(-1, 24)
        else:
            selected = polar[(polar.station == station) & (polar.channel == channel)]
            native = readings = selected.pivot(
                index="date", columns="hour", values="hz"
            ).to_numpy()
        np.testing.assert_array_equal(values, readings)
        assert not (np.isnan(values) & np.isfinite(z)).any()
        check_daily_summary(rows, native, z)
        check_direct_medians(trace)
        flagged = flags[
            (flags.station == station)
            & (flags.channel == channel)
            & (flags["mode"] == mode)
            & (flags.metric == metric)
        ].sort_values("start")
        day_index, hour_index = np.where(abs(z) > 3.5)
        dates = list(trace)
        times = [
            f"{dates[d]}T{h:02}:00:00+00:00" for d, h in zip(day_index, hour_index)
        ]
        assert times == flagged.start.tolist()
        assert (
            np.where(z[day_index, hour_index] > 0, "high", "low").tolist()
            == flagged.status.tolist()
        )
        for key, vector in [("value", values), ("baseline", baseline), ("z", z)]:
            np.testing.assert_allclose(
                vector[day_index, hour_index],
                flagged[key].to_numpy(),
                rtol=5.1e-10,
                atol=1e-12,
            )
        matched += len(times)
    assert matched == len(flags)
