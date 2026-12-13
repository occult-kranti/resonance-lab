"""Check published day labels, leap transitions and event linkage."""

import csv
import json
from collections import Counter
from datetime import date, timedelta
from itertools import pairwise
from pathlib import Path

from hijridate import Hijri

from scripts.lunar_years import COLUMNS, chinese_dates, hijri_date, holidays, rows

DATA = Path(__file__).resolve().parents[1] / "data"


def table():
    with (DATA / "lunar-years.csv").open() as f:
        reader = csv.reader(f)
        assert next(reader) == COLUMNS
        return [[r[0], *map(int, r[1:])] for r in reader]


def test_all_dates_and_rebuild():
    days = table()
    assert len(days) == 34680
    assert days[0] == ["1932-01-01", 1931, 11, 24, 0, 1350, 8, 22]
    assert days[-1] == ["2026-12-12", 2026, 11, 4, 0, 1448, 7, 3]
    assert days == list(rows(chinese_dates()))
    for i, r in enumerate(days):
        assert r[0] == str(date(1932, 1, 1) + timedelta(days=i))
        assert str(Hijri(*r[5:]).to_gregorian()) == r[0]
    assert hijri_date(date(1880, 1, 1)) == (None, None, None)
    blank = next(rows({}))
    assert blank[1:5] == [None] * 4
    assert not list(holidays(["1932-01-01", *[None] * 7]))


def test_months_and_year_boundaries():
    days = table()
    assert len({r[1] for r in days}) == 96
    assert len({r[5] for r in days}) == 99
    assert sum(r[4] for r in days) == 1024
    assert sum(r[4] for r in days if r[3] == 1) == 35
    short = []
    for prev, curr in pairwise(days):
        _, y, m, d, l, hy, hm, hd = prev
        _, ny, nm, nd, nl, nhy, nhm, nhd = curr
        if nd == 1:
            assert d in (29, 30)
            if nl:
                assert (ny, nm, l) == (y, m, 0)
            else:
                assert (ny, nm) == (y + (m == 12), m % 12 + 1)
        else:
            assert (ny, nm, nd, nl) == (y, m, d + 1, l)
        if nhd == 1:
            assert (nhy, nhm) == (hy + (hm == 12), hm % 12 + 1)
            if hd not in (29, 30):
                short.append(prev[5:])
        else:
            assert (nhy, nhm, nhd) == (hy, hm, hd + 1)
    assert short == [[1364, 8, 28]]


def test_external_anchors_and_legacy_events():
    values = {r[0]: r[1:] for r in table()}
    # Hong Kong Observatory and the Utrecht Umm al-Qura month-start table.
    assert values["1937-03-14"][4:] == [1356, 1, 1]
    assert values["1945-08-07"][4:] == [1364, 8, 28]
    assert values["1945-08-08"][4:] == [1364, 9, 1]
    assert values["1984-11-23"][:4] == [1984, 10, 1, 1]
    assert values["2023-03-22"][:4] == [2023, 2, 1, 1]
    assert values["2024-02-10"][:4] == [2024, 1, 1, 0]
    assert values["2025-07-25"][:4] == [2025, 6, 1, 1]
    original = json.loads((DATA / "culture.json").read_text())
    by_name = {
        label: {e["date"] for e in original if e["name"] == label}
        for label in (
            "Lunar New Year",
            "Ramadan",
            "Muharram",
            "Eid al-Fitr",
            "Eid al-Adha",
        )
    }
    assert by_name["Lunar New Year"] == {
        d for d, v in values.items() if v[1:4] == [1, 1, 0]
    }
    for label, month, day in [
        ("Ramadan", 9, None),
        ("Muharram", 1, None),
        ("Eid al-Fitr", 10, 1),
        ("Eid al-Adha", 12, 10),
    ]:
        assert by_name[label] == {
            d for d, v in values.items() if v[5] == month and (not day or v[6] == day)
        }


def test_supplement_preserves_original_calendar():
    events = json.loads((DATA / "lunar-holidays.json").read_text())
    assert events == [e for r in table() for e in holidays(r)]
    assert len({(e["date"], e["name"]) for e in events}) == 576
    assert Counter(e["group"] for e in events) == {
        "Chinese calendar": 380,
        "Islamic calendar": 196,
    }
    assert {e["name"]: e["date"] for e in events if e["date"].startswith("2024")} == {
        "Lantern Festival": "2024-02-24",
        "Dragon Boat Festival": "2024-06-10",
        "Mid-Autumn Festival": "2024-09-17",
        "Double Ninth Festival": "2024-10-11",
        "Day of Arafah": "2024-06-15",
        "Ashura": "2024-07-16",
    }
    # A repeated lunar month must not trigger a second regular festival.
    assert not list(holidays(["synthetic", 2000, 5, 5, 1, None, None, None]))
    original = json.loads((DATA / "culture.json").read_text())
    assert not {e["name"] for e in events} & {e["name"] for e in original}


def test_independent_festival_anchors():
    """Check compiled Chinese tables and the day preceding Saudi Eid al-Adha."""
    from holidays.calendars.chinese import _ChineseLunisolar

    extra = json.loads((DATA / "lunar-holidays.json").read_text())

    def dates(name):
        return {date.fromisoformat(e["date"]) for e in extra if e["name"] == name}

    c = _ChineseLunisolar()
    for name, f in [
        ("Double Ninth Festival", c.double_ninth_date),
        ("Dragon Boat Festival", c.dragon_boat_date),
        ("Mid-Autumn Festival", c.mid_autumn_date),
    ]:
        assert dates(name) == {f(y)[0] for y in range(1932, 2027)}
    original = json.loads((DATA / "culture.json").read_text())
    assert dates("Day of Arafah") == {
        date.fromisoformat(e["date"]) - timedelta(days=1)
        for e in original
        if e["name"] == "Eid al-Adha"
    }
    assert dates("Ashura") == {
        date.fromisoformat(e["date"])
        for e in original
        if e["name"] == "Muharram" and e["day"] == 10
    }
