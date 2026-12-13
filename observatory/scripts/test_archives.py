"""Synthetic tests for the safeguards around image-only and secondary data."""

import hashlib
import json

import numpy as np
import pytest
from archive_validate import heartmath, wera
from tomsk_images import date_check, geometry, regions


def fixture(folder, key, content):
    (folder / key).write_text(content)
    (folder / (key + ".meta")).write_text(
        json.dumps({"sha256": hashlib.sha256(content.encode()).hexdigest()})
    )


def test_date_rollover():
    assert date_check("31.12.2023 01.01.2024 02.01.2024")
    assert date_check("18.06.2023 13.06.2023 20.06.2023") is None


def test_interior_and_future():
    img = np.random.default_rng(33).integers(30, 185, (400, 1440, 3), dtype=np.uint8)
    img[:, 10:18] = 0
    img[:, 500:505] = 255
    img[:, 700:] = 0
    a, b, c = list(regions(img))
    assert a == {"x": [10, 18], "flag": "interior black candidate"}
    assert b["flag"] == "whiteout candidate"
    assert c["flag"].startswith("trailing blank")
    assert c["x"] == [700, 1440]


def test_layout_guard():
    assert geometry(None) is None
    assert geometry(np.zeros((460, 1540, 3))) is None


def test_gci(tmp_path):
    row = [0, 1, 2, 3, 4, 5, 0]
    fixture(tmp_path, "gci2008", json.dumps([row, row, [7200000, *row[1:]]]))
    out = heartmath(tmp_path)
    assert out["rows"] == 2 and out["duplicates"] == 1
    assert out["missing_hours"] == 1 and out["zeroes_per_channel"][-1] == 2
    fixture(tmp_path, "gci2009", json.dumps([[0, 1, 2, 3, 4, 5, 7]]))
    with pytest.raises(ValueError, match="conflicting"):
        heartmath(tmp_path)


def test_wera_counter(tmp_path):
    fixture(tmp_path, "elf60", "1 32 46\n3 44 99\n")
    with pytest.raises(ValueError, match="non-consecutive"):
        wera(tmp_path, "elf60")


def test_wera_digest(tmp_path):
    fixture(tmp_path, "elf60", "1 32 46\n2 44 99\n")
    assert wera(tmp_path, "elf60").shape == (2, 2)
    (tmp_path / "elf60").write_text("altered")
    with pytest.raises(ValueError, match="checksum"):
        wera(tmp_path, "elf60")


def test_psd_bin():
    from archive_analysis import estimate

    fs = 180
    t = np.arange(300 * fs) / fs
    # The 24 Hz interference is stronger but outside the target interval.
    y = np.sin(2 * np.pi * 7.86 * t) + 100 * np.sin(2 * np.pi * 24 * t)
    for seconds in (10, 20, 30):
        centers, power, idx = estimate(y, fs, seconds)
        assert centers[idx] == 7.75 and power[idx] > 0


def test_feed_period_split(tmp_path):
    import csv

    from archive_analysis import feed_periods

    feed_periods(
        {
            "firstUTC": "2023-12-31T22:00:00Z",
            "lastUTC": "2024-01-01T01:00:00Z",
            "ranking": [{"start_utc": "2023-12-31T23:00:00Z", "hours": 2, "id": "g"}],
            "missingHours": 2,
        },
        tmp_path,
    )
    with (tmp_path / "gci-coverage.csv").open() as f:
        rows = list(csv.DictReader(f))
    years = [r for r in rows if r["group"] == "year"]
    assert len(years) == 2 and all(int(r["absent"]) == 1 for r in years)
    repeated = [r for r in rows if r["group"] == "repeated date"]
    assert len(repeated) == 1 and repeated[0]["UTC_period"] == "2024-01-01"


def test_digit_layout_rejects_missing_evidence():
    from wera_read import decode

    assert decode(None, None) == "blank"
    assert decode([], None) == "unread"


@pytest.mark.parametrize("color", [0, 255])
def test_reject_empty_calendar(tmp_path, color):
    import cv2
    from wera_read import cells

    chart = tmp_path / "ela7-2014-01.png"
    cv2.imwrite(str(chart), np.full((1036, 1589, 3), color, dtype=np.uint8))
    with pytest.raises(ValueError, match="header check failed"):
        list(cells(chart))


def test_wera_corrupt(tmp_path):
    from wera_read import cells

    path = tmp_path / "ela7-2014-01.png"
    path.write_bytes(b"404 file not found")
    with pytest.raises(ValueError, match="geometry"):
        list(cells(path))


def test_mechanical_coupling():
    from archive_challenge import fixed_line_control

    audit = fixed_line_control(seed=22, n=125, cohorts=5)
    assert audit["simulationOnly"]
    for row in audit["correlationQuantiles"]:
        assert row["sameSpectrum"][1] > 0.5
        assert abs(row["independentSpectrum"][1]) < 0.2


def test_gap_inventory():
    import csv
    import datetime as dt

    from archive_validate import root

    data = root / "data"
    gaps = list(csv.DictReader((data / "gci-gaps.csv").open()))
    checks = json.loads((data / "archive-checks.json").read_text())["gci"]
    short = json.loads((data / "archive-challenge.json").read_text())["feed"]
    sources = json.loads((data / "archive-discovery.json").read_text())
    assert len(gaps) == len({r["id"] for r in gaps}) == len(short)
    assert sum(int(r["hours"]) for r in gaps) == checks["missing_hours"]
    for row in gaps:
        a, b = [dt.datetime.fromisoformat(row[key]) for key in ("start_utc", "end_utc")]
        previous = dt.datetime.fromisoformat(row["previous_present"])
        assert a - previous == dt.timedelta(hours=1)
        assert row["end_utc"] == row["next_present"]
        assert (
            (b - a).total_seconds()
            == int(row["seconds"])
            == int(row["minutes"]) * 60
            == float(row["days"]) * 86400
        )
        assert "gci" + str(previous.year) in row["source_keys"]
        source = sources["narrow-" + str(int(previous.timestamp()))]
        assert source["url"] == row["short_query"]
        assert any(
            s["url"] == row["short_query"] and s["expectedBoundariesOnly"]
            for s in short
        )


def test_monthly_chart_accounting():
    import csv

    from archive_validate import root

    data = root / "data"
    rows = list(csv.DictReader((data / "wera-index.csv").open()))
    record = json.loads((data / "archive-summary.json").read_text())["wera"]
    assert len(rows) == record["indexed"] == len({r["url"] for r in rows})
    screened = [r for r in rows if r["status"] == "screened"]
    assert len(screened) == record["screened"]
    for field in (
        "numeric",
        "days",
        "blank",
        "unresolved",
        "below288",
        "equal288",
        "above288",
    ):
        assert sum(int(r[field]) for r in screened) == record[field]
    for r in screened:
        assert int(r["numeric"]) + int(r["blank"]) + int(r["unresolved"]) == int(
            r["days"]
        )
        assert int(r["numeric"]) == sum(
            int(r[k]) for k in ("below288", "equal288", "above288")
        )
        assert len(r["sha256"]) == 64 and int(r["bytes"]) > 0
