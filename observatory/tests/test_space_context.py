"""Calendar definitions, versioned outputs and contradictory boundary cases."""

import csv
import json
from datetime import date, timedelta

from scripts.context_analysis import DATA, matched_rows, summarize
from scripts.solar_plot import diagram


def test_invalid_one_sided_pairs():
    d = date(2000, 1, 1)
    w = timedelta(days=7)
    dates = {
        d: 1,
        d + w: 0,
        d + 2 * w: 0,
        d - 2 * w: None,
        d + 3 * w: 1,
        d - 3 * w: 0,
        d + 4 * w: 0,
        d - 4 * w: 0,
    }
    assert dict(matched_rows(dates, [7, 14, 21, 28]))[d] == [d - 4 * w, d + 4 * w]


def test_weight_targets_not_pairs():
    rows = [(date(2000, 1, 1), 1, 0, 1), (date(2001, 1, 1), 0, 1, 4)]
    result = summarize(rows, test=False)
    assert result["effect"] == 0
    assert result["pairs"] == 5


def test_lunar_replication():
    first, extended = json.loads((DATA / "calendar.json").read_text())["periods"]
    assert (first["repeats"], first["new"], first["full"]) == (780, 29, 27)
    assert first["rows"][11]["fullYears"] == [1970, 1989, 2008, 2019]
    assert first["rows"][11]["newYears"] == [1966, 1985, 2004, 2023]
    assert 1984 not in first["rows"][9]["fullYears"]
    assert first["comparisons"][0]["pairs"] == 778 * 4 + 2
    assert extended["repeats"] == 95 * 12
    assert extended["comparisons"][0]["unmatched"] == ["1932-01-01", "2026-12-12"]


def test_all_audited_pairs():
    with (DATA / "calendar-pairs.csv").open() as f:
        for r in csv.DictReader(f):
            target = date.fromisoformat(r["target"])
            controls = [date.fromisoformat(s) for s in r["controlsUTC"].split()]
            assert len(controls) == 2 * int(r["pairs"])
            assert all(d.month != d.day for d in controls)
            for left, right in zip(controls[::2], controls[1::2], strict=True):
                assert (target - left) == (right - target)


def test_calendar_missing_context_and_cme():
    with (DATA / "space-flags.csv").open() as f:
        rows = {r["date"]: r for r in csv.DictReader(f)}
    assert rows["1932-01-01"]["Solar M/X report"] == ""
    assert rows["2024-05-11"]["Kp >= 5"] == "1"
    assert rows["2026-03-03"]["Lunar Full Moon"] == "1"
    assert rows["1984-10-10"]["Lunar Full Moon"] == "0"


def test_all_lags_and_plot():
    delay = json.loads((DATA / "solar-delay.json").read_text())
    for exposure in delay["exposures"]:
        assert [lag["lag"] for lag in exposure["lags"]] == list(range(-4, 5))
        assert len({lag["eligible"] for lag in exposure["lags"]}) == 1
        assert all(item["p"] <= item["holm"] <= 1 for item in exposure["lags"])
    assert diagram(delay) == (DATA / "solar-delay.svg").read_text()


def test_context_sensitivities():
    result = json.loads((DATA / "context-challenge.json").read_text())
    reference = json.loads((DATA / "calendar.json").read_text())
    for row in result["phaseShifts"]:
        period = next(p for p in reference["periods"] if p["start"] == row["start"])
        before = next(c for c in period["comparisons"] if c["design"] == row["design"])
        assert abs(row["effect"] - before["effect"]) < 1e-10
        assert row["tailCount"] / row["days"] == row["p"]
    for exposure in result["isolatedSolar"]:
        assert exposure["isolatedDays"] > exposure["lags"][0]["eligible"]
        assert len(exposure["lags"]) == 9
    station = result["VER_NS"]
    with (DATA / "contrasts.csv").open() as f:
        reference = next(
            row
            for row in csv.DictReader(f)
            if row["station"] == "VER"
            and row["channel"] == "NS"
            and row["event"] == "Kp >= 5"
            and row["design"] == "weekly"
            and row["outcome"] == "level"
        )
    assert int(reference["matched"]) == station["groups"]["all"]["n"]
    assert abs(float(reference["effect"]) - station["groups"]["all"]["meanHz"]) < 1e-10
    assert diagram(station, station=True) == (DATA / "ver-timing.svg").read_text()
