"""Release and hand-worked controls for the event-hour screen."""

import csv
import gzip
import json
from collections import Counter
from functools import lru_cache

import numpy as np
import pytest

from scripts.event_book import D
from scripts.event_hours import contrast


@lru_cache
def results():
    with (D / "event-hours.csv").open() as f:
        return list(csv.DictReader(f))


def test_hour_exclusions():
    a = np.arange(17 * 24, dtype=float).reshape(17, 24)
    # One good pair at hour 4. Exclude an orphan and an exposed pair.
    a[6, 4] = np.nan
    a[14, 4] = -10000
    a[8, 4] += 1
    r = contrast(
        a,
        np.array([8]),
        np.array([4]),
        np.array([[[7, 9], [6, 10], [2, 14]]]),
        np.array([[True, True, False]]),
        np.array([2016]),
    )
    assert r["matched"] == 1 and r["pairs"] == 1 and r["effect"] == 1
    assert r["p"] is None


def test_adjustments_and_outcome_denominators():
    panel = results()
    assert len(panel) == 2400
    assert Counter(r["design"] for r in panel) == {"weekly": 1200, "nonweekly": 1200}
    adjusted = [r for r in panel if r["p"]]
    assert len(adjusted) == 177
    for r in panel:

        def get(x, row=r):
            return int(row[x])

        assert get("matched") <= get("eligible") <= get("hours")
        assert (
            get("high") + get("low")
            <= get("scored")
            <= get("readings")
            <= get("hours") - get("absent")
        )
        assert (
            get("eligible")
            == {
                "level": get("readings"),
                "flag": get("scored"),
                "missing": get("hours") - get("absent"),
                "archive": get("hours"),
                "empty": get("hours"),
            }[r["outcome"]]
        )
        if get("matched"):
            assert float(r["target"]) - float(r["control"]) == pytest.approx(
                float(r["effect"]), abs=1e-8
            )
        else:
            assert not r["effect"]
        if r["p"]:
            assert (
                get("matched") >= 20 and get("years") >= 10 and get("informative") >= 5
            )
            assert float(r["p"]) <= float(r["holm"]) <= 1
    assert not any(
        float(r["holm"]) < 0.05
        for r in adjusted
        if r["outcome"] in ("archive", "empty", "missing")
    )


def test_source_time_denominators():
    raw = json.loads((D / "sky-events.json").read_text())
    peaks = {r["utc"][:13] for r in raw if r.get("class") and r["utc"]}
    data = json.loads(gzip.decompress((D / "traces/2.json.gz").read_bytes()))
    first, last = min(data), max(data)
    window = [k for k in peaks if first <= k[:10] <= last]
    hours = [data[k[:10]][0][int(k[-2:])] for k in window if k[:10] in data]
    row = next(
        r
        for r in results()
        if r["series"] == "VER EW 1 frequency" and r["event"] == "All M and X flares"
    )
    assert len(window) == int(row["hours"]) == 1408
    assert len(window) - len(hours) == int(row["absent"]) == 57
    assert sum(v is not None for v in hours) == int(row["readings"]) == 1344


def test_utc_bits_and_metadata():
    book = json.loads(gzip.decompress((D / "event-book.json.gz").read_bytes()))
    assert len(book["events"]) == 362
    assert len(book["calendar"]) == len(book["dates"]) == 34680
    for event in book["events"]:
        last = -1
        for date, *ids in event["rows"]:
            assert last < date < len(book["dates"])
            last = date
            for q in ids:
                assert book["records"][q]["date"] == book["dates"][date]
    days = json.loads(gzip.decompress((D / "event-days.json.gz").read_bytes()))
    for series in days:
        for r in series["dates"]:
            assert r[15] & r[16] == 0
            assert r[14] & r[13] == r[14]
            assert (r[15] | r[16]).bit_count() == r[6]
            if r[1] in (1, 24):
                assert r[13].bit_count() == r[2]
