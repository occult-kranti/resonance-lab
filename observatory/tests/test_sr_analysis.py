"""Integration checks on synthetic, UTC fixtures without archive access."""
import numpy as np
import pandas as pd
import pytest

from scripts.sr_analysis import (
    Record, annual_monthly, event_table, exposures, extract, repeat_table, screen,
    supporting_stations, write_csv
)


def station(name="SOU", start="2020-12-01", n_days=65, cadence="h"):
    marks = 24 if cadence == "h" else 48
    index = pd.date_range(start, periods=n_days * marks, freq=cadence, tz="UTC")
    data = pd.Series(7.7 + np.arange(len(index)) // marks / 1000, index=index)
    return Record(name, "NS", 1, "frequency", data, cadence, pd.Series("source", index=index))


def test_two_calendar_days_one_episode(tmp_path):
    record = station()
    record.values.loc["2020-12-31 23:00":"2021-01-01 01:00"] = np.nan
    raw, scores, day, sensitivity = extract(record)
    gap = event_table(record, raw, scores)
    assert gap.hours.to_list() == [3]
    rpt = repeat_table(record, raw, scores)
    jan1 = rpt[pd.Timestamp("2021-01-01", tz="UTC")]
    assert jan1["gaps"] == 1 and jan1["gapSeconds"] == 7200
    assert rpt[pd.Timestamp("2021-03-03", tz="UTC")]["gaps"] is None
    assert len(sensitivity) == 9
    annual = next(annual_monthly(record, raw, scores))
    assert annual.missing.to_list() == [1, 2] and annual.starts.to_list() == [1, 0]
    write_csv(gap, tmp_path / "events.csv")
    assert "2020-12-31T23:00:00+00:00" in (tmp_path / "events.csv").read_text()


def test_other_station_half_open_overlap():
    a, b = station(), station("VER")
    a.values.iloc[:2] = np.nan
    b.values.iloc[2:4] = np.nan
    raw, scores, *_ = extract(a)
    other = extract(b)[0]
    event = event_table(a, raw, scores)
    supporting_stations(event, "SOU", 1, "frequency", [(a, raw), (b, other)])
    assert event.other.tolist() == ["VER.NS 2/2"]


def test_half_hour_daily_summary():
    r = station("NCK", "2021-01-01", 11, "30min")
    r.values.iloc[0] = np.nan
    native, score, day, _ = extract(r)
    assert day.expected.sum() == 11*48 and day.valid.sum() == 11*48-1
    assert day.missing_rate.iloc[0] == pytest.approx(1/48)
    assert score.value.count() == 11*24
    assert day.eligible.sum() == 0
    d = repeat_table(r, native, score)[native.index[0]]
    assert d["anomalies"] is None and d["gapSeconds"] == 1800


def test_event_shifts_no_unobserved_controls():
    t = pd.date_range("2021-01-01", periods=10, tz="UTC")
    flags = pd.DataFrame({"Solar flare": [np.nan] + [0, 0, 1] + [0]*6,
                          "Solar eclipse": np.zeros(10)}, index=t)
    rows = list(exposures(t, {"space": flags}))
    solar = [r for r in rows if r[1] == "Solar flare"]
    assert len(solar) == 5
    assert solar[-1][3][7] and solar[-1][4][:5].all()
    eclipse = [r for r in rows if r[1] == "Solar eclipse"]
    assert len(eclipse) == 1 and eclipse[0][-1]


def test_repeat_effect_and_disclosure():
    r = station()
    native, scores, day, _ = extract(r)
    rpt = repeat_table(r, native, scores)
    rows = list(screen(r, day, rpt, pd.Series(0., index=day.index), {}))
    jan1 = pd.Timestamp("2021-01-01", tz="UTC")
    estimate = rpt[jan1]["level"]
    assert len(estimate["controls"]) == 8
    assert estimate["effect"] == pytest.approx(0)
    assert estimate["pairMin"] == estimate["pairMax"] == 0
    assert all(row.get("p") is None for row in rows)
