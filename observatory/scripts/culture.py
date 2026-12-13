"""Rebuild the event layers. See docs/calendar-protocol.md for the frozen definitions."""

import csv
import itertools
import json
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path

import swisseph as swe
from convertdate import hebrew
from dateutil.easter import EASTER_ORTHODOX, easter
from hijridate import Gregorian
from holidays.calendars.buddhist import _BuddhistLunisolar
from holidays.calendars.chinese import _ChineseLunisolar
from holidays.calendars.hindu import _HinduLunisolar
from scipy.optimize import brentq

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
START = date(1932, 1, 1)
STOP = date(2026, 12, 13)  # exclusive
DAY = timedelta(days=1)
T0 = swe.julday(START.year, 1, 1, 0)
T1 = T0 + (STOP - START).days
swe.set_sid_mode(swe.SIDM_LAHIRI)


def pos(t, body, extra=0):
    return swe.calc_ut(t, body, swe.FLG_MOSEPH | extra)[0]


def elong(t):
    return (pos(t, swe.MOON)[0] - pos(t, swe.SUN)[0]) % 360


def moment(t):
    """Swiss UT1 -> UTC. Before 1972 the library returns UT1."""
    y, m, d, h, mn, sec = swe.jdut1_to_utc(t)
    return datetime(y, m, d, h, mn) + timedelta(seconds=sec)


def phases():
    # A four-day bracket never spans two adjacent lunar quarters.
    with (DATA / "phase-checks.csv").open("w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["utc", "phase"])
        t = T0 - 1
        a = elong(t)
        while t < T1:
            b = elong(t + 4)
            if int(a // 90) != int(b // 90):
                target = 90 * int(b // 90)
                root = brentq(
                    lambda x, target=target: (elong(x) - target + 180) % 360 - 180,
                    t,
                    t + 4,
                )
                event = moment(root)
                if START <= event.date() < STOP:
                    writer.writerow(
                        [event.isoformat(timespec="milliseconds") + "Z", target]
                    )
            t += 4
            a = b


def labels(day):
    """Return numeric conventions separately, to avoid counting these as cultural events."""
    y = str(day.year)
    s = day.strftime("%Y%m%d")
    root = 1 + (sum(map(int, s)) - 1) % 9
    fib = {1, 2, 3, 5, 8, 13, 21}
    yield f"Root {root}"
    if root in (3, 6, 9):
        yield "Root 3/6/9"
    if day.month == day.day:
        yield "Repeated date"
        yield f"{day.day}/{day.day}"
    if s == s[::-1]:
        yield "Palindrome"
    if y[:2] == y[2:]:
        yield "Year ABAB"
    if len(set(y)) == 1:
        yield "Year AAAA"
    if day.month in fib and day.day in fib:
        yield "Fibonacci"


def clock_labels(hour, minute):
    if hour == minute:
        yield "HH=MM"
    if (hour, minute) in ((11, 11), (12, 12), (22, 22), (3, 33)):
        yield f"{hour:02}:{minute:02}"


def days():
    for offset in range((STOP - START).days):
        yield START + DAY * offset


def civil(add):
    for year in range(START.year, STOP.year + 1):
        west = easter(year)
        east = easter(year, EASTER_ORTHODOX)
        for day, title, region in (
            (west, "Western Easter", "Western"),
            (west - 2 * DAY, "Good Friday", "Western"),
            (west + 49 * DAY, "Pentecost", "Western"),
            (east, "Orthodox Easter", "Julian paschalion"),
            (date(year, 12, 25), "Christmas", "Gregorian"),
        ):
            add(day, title, "Christian", region, "computus")
        for month, day, title in (
            (1, 15, "Passover"),
            (7, 1, "Rosh Hashanah"),
            (7, 10, "Yom Kippur"),
            (9, 25, "Hanukkah"),
        ):
            # Nisan is month 1. The year number advances in Tishri (month 7).
            dy = date(*hebrew.to_gregorian(year + 3760 + (month >= 7), month, day))
            assert dy.year == year
            add(dy, title, "Jewish", "Hebrew calendar", "hebrew")
        for table, attr, title, group, region in (
            (_HinduLunisolar, "maha_shivaratri", "Maha Shivaratri", "Hindu", "India"),
            (
                _HinduLunisolar,
                "chaitra_navratri",
                "Chaitra Navaratri",
                "Hindu",
                "India",
            ),
            (_HinduLunisolar, "sharad_navratri", "Sharad Navaratri", "Hindu", "India"),
            (_HinduLunisolar, "diwali_india", "Diwali", "Hindu", "India"),
            (_HinduLunisolar, "holi", "Holi", "Hindu", "India"),
            (_HinduLunisolar, "guru_purnima", "Guru Purnima", "Hindu", "India"),
            (_HinduLunisolar, "makar_sankranti", "Makar Sankranti", "Hindu", "India"),
            (_HinduLunisolar, "buddha_purnima", "Buddha Purnima", "Buddhist", "India"),
            (
                _HinduLunisolar,
                "gyalpo_losar",
                "Gyalpo Losar",
                "Tibetan Buddhist",
                "Nepal",
            ),
            (_BuddhistLunisolar, "vesak", "Vesak", "Buddhist", "Regional estimate"),
            (_ChineseLunisolar, "lunar_new_year", "Lunar New Year", "Chinese", "China"),
            (_ChineseLunisolar, "winter_solstice", "Dongzhi", "Chinese", "China"),
        ):
            dy, estimated = getattr(table(), attr + "_date")(year)
            if dy:
                add(dy, title, group, region, "tables", estimated=estimated)
    # Documentary exceptions, fixed to the dates explicitly identified in the cited sources.
    for year, mmdd in enumerate(
        ("05-19", "05-10", "04-29", "04-19", "04-07", "03-28", "03-17"), 2020
    ):
        add(
            date.fromisoformat(f"{year}-{mmdd}"),
            "Laylat al-Qadr",
            "Islamic",
            "Bangladesh",
            "dhaka",
        )
    for i in range(45):
        add(
            date(2025, 1, 13) + i * DAY,
            "Maha Kumbh Mela",
            "Hindu",
            "Prayagraj",
            "kumbh",
        )
    for day in days():
        h = Gregorian(day.year, day.month, day.day).to_hijri()
        label = {1: "Muharram", 9: "Ramadan"}.get(h.month)
        label = label or {(10, 1): "Eid al-Fitr", (12, 10): "Eid al-Adha"}.get(
            (h.month, h.day)
        )
        if label:
            add(day, label, "Islamic", "Saudi Arabia", "umm", day=h.day)
        tithi = int(elong(T0 + (day - START).days + 0.5 / 24) // 12) + 1
        title = {11: "Ekadashi", 15: "Purnima", 26: "Ekadashi", 30: "Amavasya"}.get(
            tithi
        )
        if title:
            add(day, title, "Tithi proxy", "India", "morning", tithi=tithi)


SIGNS = [
    "Aries",
    "Taurus",
    "Gemini",
    "Cancer",
    "Leo",
    "Virgo",
    "Libra",
    "Scorpio",
    "Sagittarius",
    "Capricorn",
    "Aquarius",
    "Pisces",
]
STARS = [
    "Ashwini",
    "Bharani",
    "Krittika",
    "Rohini",
    "Mrigashira",
    "Ardra",
    "Punarvasu",
    "Pushya",
    "Ashlesha",
    "Magha",
    "Purva-Phalguni",
    "Uttara-Phalguni",
    "Hasta",
    "Chitra",
    "Swati",
    "Vishakha",
    "Anuradha",
    "Jyeshtha",
    "Mula",
    "Purva-Ashadha",
    "Uttara-Ashadha",
    "Shravana",
    "Dhanishtha",
    "Shatabhisha",
    "Purva-Bhadrapada",
    "Uttara-Bhadrapada",
    "Revati",
]


def crossings(body, sidereal, n):
    """Bracket each switch daily, splitting around direction changes to catch double crossings."""
    flags = (swe.FLG_SIDEREAL if sidereal else 0) | swe.FLG_SPEED
    longitude = lambda t: pos(t, body, flags)[0]
    speed = lambda t: pos(t, body, flags)[3]
    step = 360 / n
    left = T0 - 1
    x = pos(left, body, flags)
    while left < T1:
        # The Moon can cross two 13.33-degree boundaries within one day.
        right = left + (0.5 if body == swe.MOON else 1)
        y = pos(right, body, flags)
        knots = [(left, x), (right, y)]
        if x[3] * y[3] < 0:
            t = brentq(speed, left, right, xtol=1e-7)
            knots.insert(1, (t, pos(t, body, flags)))
            yield moment(t), "station", y[3] < 0
        for (a, u), (b, v) in itertools.pairwise(knots):
            i, j = int(u[0] / step), int(v[0] / step)
            if i != j:
                target = (i if (i - j) % n == 1 else j) * step
                t = brentq(
                    lambda z, target=target: (longitude(z) - target + 180) % 360 - 180,
                    a,
                    b,
                    xtol=1e-7,
                )
                yield moment(t), "ingress", j
        left, x = right, y


def transits(add):
    with (DATA / "nakshatra.csv").open("w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["utc", "nakshatra"])
        for at, kind, idx in crossings(swe.MOON, True, 27):
            if START <= at.date() < STOP:
                assert kind == "ingress"
                out.writerow([at.isoformat(timespec="seconds") + "Z", STARS[idx]])
    with (DATA / "retrograde.csv").open("w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(
            ["planet", "start_utc", "end_utc", "left_truncated", "right_truncated"]
        )
        for body in (
            swe.SUN,
            swe.MERCURY,
            swe.VENUS,
            swe.MARS,
            swe.JUPITER,
            swe.SATURN,
            swe.URANUS,
            swe.NEPTUNE,
        ):
            planet = swe.get_planet_name(body)
            begin = (
                START.isoformat() + "T00:00:00Z"
                if pos(T0, body, swe.FLG_SPEED)[3] < 0
                else None
            )
            partial = begin is not None
            for sid in (False, True):
                frame = "Sidereal" if sid else "Tropical"
                for at, kind, val in crossings(body, sid, 12):
                    if not START <= at.date() < STOP:
                        continue
                    utc = at.isoformat(timespec="seconds") + "Z"
                    if kind == "ingress":
                        label = planet + " enters " + SIGNS[val]
                    elif sid:
                        continue
                    else:
                        label = planet + (
                            " turns retrograde" if val else " turns direct"
                        )
                        if val:
                            assert begin is None
                            begin = utc
                        else:
                            assert begin
                            out.writerow([planet, begin, utc, int(partial), 0])
                            begin, partial = None, False
                    add(at.date(), label, frame, "Geocentric", "moshier", utc=utc)
            if begin:
                out.writerow(
                    [planet, begin, STOP.isoformat() + "T00:00:00Z", int(partial), 1]
                )


def build():
    rows = []

    def add(d, name, group, region, source, **meta):
        if START <= d < STOP:
            rows.append(
                dict(
                    date=str(d),
                    name=name,
                    group=group,
                    region=region,
                    source=source,
                    **meta,
                )
            )

    civil(add)
    transits(add)
    rows.sort(key=lambda x: (x["date"], x["group"], x["name"]))
    assert len({(r["date"], r["name"], r["group"]) for r in rows}) == len(rows)
    (DATA / "culture.json").write_text(
        json.dumps(rows, separators=(",", ":"), ensure_ascii=False) + "\n"
    )
    print(len(rows), Counter(r["group"] for r in rows))


if __name__ == "__main__":
    phases()
    build()
