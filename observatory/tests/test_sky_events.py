"""Supplement tests use source examples and the packaged release, no network."""

import csv
import itertools
import json
from collections import Counter
from datetime import date, datetime, timedelta

import numpy as np
import pytest

from scripts.sky_events import (
    CLUSTERS,
    DATA,
    clock,
    combine_spacecraft,
    event,
    legacy,
    modern,
    span_degrees,
)


def test_start_and_peak_across_midnight():
    day = date(1998, 8, 21)
    start = clock(day, "2357")
    assert clock(day, "0009", start) == datetime(1998, 8, 22, 0, 9)
    assert clock(day, "2409", start) == datetime(1998, 8, 22, 0, 9)
    assert clock(day, "////") is None
    with pytest.raises(ValueError):
        clock(day, "1268")
    result = event(day, "example", 1, "X1", "2357", "0009", "0016", "GOES", [])
    assert result["date"] == "1998-08-22" and result["reportDate"] == "1998-08-21"


def test_absent_or_inconsistent_maximum_never_gains_timestamp():
    for code in ("////", "    ", "1640"):
        result = event(
            date(1999, 1, 1), "example", 1, "M3", "1330", code, "1340", "GOES", []
        )
        assert result["utc"] is None
        assert "maximum" in result["quality"]


def test_legacy_identical_reports():
    row = "31777060406  0522 0536 0533                                M 14    GOES 3.8E-03 10865"
    (entry,) = legacy(2006, row + "\n" + row)
    assert entry["duplicateLine"] == 2 and entry["class"] == "M1.4"
    assert entry["utc"] == "2006-04-06T05:33:00Z"


def test_modern_shared_peak():
    text = """:Date: 2023 05 22
5020       1330   1337      0655  G16  5   XRA  1-8A      M1.9    8.2E-03
4990       1331   1337      1343  G18  5   XRA  1-8A      M1.9    9.8E-03   3311
5000       1410   1414      1419  G18  5   XRA  1-8A      C6.3    2.7E-03   3311"""
    (entry,) = combine_spacecraft(modern(date(2023, 5, 22), text))
    assert entry["observatory"] == "G18" and len(entry["alternates"]) == 1
    assert "long duration" in entry["alternates"][0]["quality"]


def test_wrap():
    assert np.allclose(span_degrees(np.array([[359, 0, 1], [10, 100, 190]])), [2, 180])


def test_released_coverage():
    sky = json.loads((DATA / "sky-events.json").read_text())
    flares = [e for e in sky if e["group"] == "Sun"]
    with (DATA / "sky-coverage.csv").open() as f:
        ledger = list(csv.DictReader(f))
    dates = [date.fromisoformat(r["date"]) for r in ledger]
    assert dates[0] == date(1975, 9, 1) and dates[-1] == date(2026, 12, 12)
    assert all(b - a == timedelta(days=1) for a, b in itertools.pairwise(dates))
    n = Counter(e["reportDate"] for e in flares)
    gaps = Counter(e["reportDate"] for e in flares if not e["utc"])
    for row in ledger:
        if row["available"] == "0":
            assert (
                row["reports"] == "" and row["peakMissing"] == "" and not n[row["date"]]
            )
        else:
            assert int(row["reports"]) == n[row["date"]]
            assert int(row["peakMissing"]) == gaps[row["date"]]
            assert len(row["sha256"]) == 64 and int(row["bytes"]) > 0
    assert sum(e["source"] == "NOAA GOES XRS" for e in flares) == 6829
    assert all(e["class"][0] in {"M", "X"} for e in flares)
    assert any(
        e["class"] == "X9.3" and e["utc"] == "2017-09-06T12:02:00Z" for e in flares
    )
    assert any(
        e["class"] == "X28.0" and e["utc"] == "2003-11-04T19:50:00Z" for e in flares
    )
    for e in flares:
        if e["utc"]:
            assert e["date"] == e["utc"][:10]
            assert not e["startUTC"] or e["startUTC"] <= e["utc"]
            assert not e["endUTC"] or e["utc"] <= e["endUTC"]
        else:
            assert e["reportDate"] == e["date"]


def test_alignment_ledger():
    sky = json.loads((DATA / "sky-events.json").read_text())
    old = json.loads((DATA / "astro.json").read_text())
    earlier = {
        (e["date"], tuple(sorted(e["name"].split(" · ")[1].split(", "))))
        for e in old
        if e["name"].startswith("Alignment · ")
    }
    groups = [e for e in sky if e["group"] == "Planet"]
    assert len(groups) == 179
    for e in groups:
        assert (len(e["planets"]), e["limitDeg"]) in CLUSTERS
        assert e["minArcDeg"] <= e["arcDeg"] <= e["limitDeg"]
        assert e["date"] <= e["tightestDate"] <= e["lastDate"]
        assert (
            e["days"]
            == (date.fromisoformat(e["lastDate"]) - date.fromisoformat(e["date"])).days
            + 1
        )
        assert (e["date"], tuple(sorted(e["planets"]))) not in earlier
