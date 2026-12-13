"""Assign two calendar labels to each Gregorian date without changing the study flags.

The release uses a calculated UTC+08:00 Chinese calendar and HijriDate's
Saudi Umm al-Qura table. Run with --audit-hko to check every lunar month
start against Hong Kong Observatory's public conversion tables.
"""

import csv
import json
from bisect import bisect_right
from collections import Counter
from datetime import date, datetime, timedelta
from itertools import pairwise
from pathlib import Path

import swisseph as swe
from hijridate import Gregorian
from scipy.optimize import brentq

ROOT = Path(__file__).resolve().parents[1]
FIRST = date(1932, 1, 1)
STOP = date(2026, 12, 13)
DAY = timedelta(days=1)
CHINA = timedelta(hours=8)
COLUMNS = [
    "date",
    "chinese_year",
    "chinese_month",
    "chinese_day",
    "leap_month",
    "hijri_year",
    "hijri_month",
    "hijri_day",
]
FESTIVALS = {
    "Chinese calendar": {
        (1, 15): "Lantern Festival",
        (5, 5): "Dragon Boat Festival",
        (8, 15): "Mid-Autumn Festival",
        (9, 9): "Double Ninth Festival",
    },
    "Islamic calendar": {(1, 10): "Ashura", (12, 9): "Day of Arafah"},
}


def angle(t, lunar):
    """Geocentric ecliptic longitudes of date, in degrees."""
    sun = swe.calc_ut(t, swe.SUN, swe.FLG_MOSEPH)[0][0]
    if lunar:
        moon = swe.calc_ut(t, swe.MOON, swe.FLG_MOSEPH)[0][0]
        return (moon - sun) % 360
    return sun


def crossings(start, stop, lunar):
    """New moons or solar longitudes multiple of 30 degrees.

    A four-day bracket spans less than a lunar cycle and less than one major solar term.
    Before 1972, Swiss Ephemeris UTC conversion returns UT1 as the civil proxy.
    """
    step = 360 if lunar else 30
    a = angle(start, lunar)
    t = start
    while t < stop:
        b = angle(t + 4, lunar)
        if int(a // step) != int(b // step) or b < a:
            target = int(b // step) * step
            at = brentq(
                lambda u, target=target: (angle(u, lunar) - target + 180) % 360 - 180,
                t,
                t + 4,
            )
            y, m, d, h, mn, s = swe.jdut1_to_utc(at)
            local = datetime(y, m, d, h, mn) + timedelta(seconds=s) + CHINA
            yield local.date(), target
        t += 4
        a = b


def chinese_dates():
    # Include the solstice and lunations on both sides of the requested range.
    start = swe.julday(FIRST.year - 2, 10, 1, 0)
    stop = swe.julday(STOP.year + 2, 2, 1, 0)
    moons = [d for d, _ in crossings(start, stop, True)]
    terms = list(crossings(start, stop, False))
    # Month 11 contains the winter solstice. Date ordering deliberately
    # places a same-day principal term in the month beginning that day.
    solstices = [(d.year, bisect_right(moons, d) - 1) for d, deg in terms if deg == 270]
    contains_term = {bisect_right(moons, d) - 1 for d, _ in terms}
    days = {}
    for (year, first), (_, end) in pairwise(solstices):
        assert end - first in (12, 13)
        leap = (
            next(i for i in range(first + 1, end) if i not in contains_term)
            if end - first == 13
            else None
        )
        month = 11
        for i in range(first, end):
            if i > first and i != leap:
                month = month % 12 + 1
                if month == 1:
                    year += 1
            span = (moons[i + 1] - moons[i]).days
            assert span in (29, 30)
            for offset in range(span):
                d = moons[i] + offset * DAY
                days[d] = (year, month, offset + 1, int(i == leap))
    return days


def hijri_date(d):
    try:
        h = Gregorian(d.year, d.month, d.day).to_hijri()
    except OverflowError:
        return (None,) * 3
    return h.year, h.month, h.day


def rows(chinese):
    d = FIRST
    while d < STOP:
        yield [d.isoformat(), *chinese.get(d, (None,) * 4), *hijri_date(d)]
        d += DAY


def holidays(row):
    d, _, cm, cd, leap, _, hm, hd = row
    for group, key, region, source in [
        ("Chinese calendar", (cm, cd), "China", "chinese-rule"),
        ("Islamic calendar", (hm, hd), "Saudi Arabia", "umm-rule"),
    ]:
        name = FESTIVALS[group].get(key)
        if name and (group != "Chinese calendar" or leap == 0):
            yield {
                "date": d,
                "name": name,
                "group": group,
                "region": region,
                "source": source,
                "estimated": True,
            }


def build():
    chinese = chinese_dates()
    output = list(rows(chinese))
    events = [e for row in output for e in holidays(row)]
    with (ROOT / "data/lunar-years.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(COLUMNS)
        writer.writerows(output)
    (ROOT / "data/lunar-holidays.json").write_text(
        json.dumps(events, separators=(",", ":")) + "\n"
    )
    print(len(output), "dates", Counter(x["name"] for x in events))


def audit_hko():
    """Read and compare HKO's tables in memory without storing upstream text."""
    import re
    import time
    from concurrent.futures import ThreadPoolExecutor
    from hashlib import sha256

    import requests

    def fetch(year):
        url = f"https://www.hko.gov.hk/en/gts/time/calendar/text/files/T{year}e.txt"
        for i in range(3):
            try:
                r = requests.get(url, timeout=20)
                r.raise_for_status()
                return r.content
            except requests.RequestException:
                if i == 2:
                    raise
                time.sleep(i + 1)

    dates = chinese_dates()
    count = 0
    mismatches = []
    fingerprint = sha256()
    prev = None
    ref_year, ref_month, ref_leap = FIRST.year - 1, 11, 0
    byte_count = 0
    with ThreadPoolExecutor(max_workers=3) as pool:
        for year, content in zip(
            range(FIRST.year, STOP.year + 1),
            pool.map(fetch, range(FIRST.year, STOP.year + 1)),
            strict=True,
        ):
            byte_count += len(content)
            fingerprint.update(content)
            for line in content.decode("ascii", errors="replace").splitlines():
                entry = re.match(
                    r"^\s*(\d{4})/(\d{1,2})/(\d{1,2})\s+(\d+)(st|nd|rd|th)?",
                    line,
                    re.IGNORECASE,
                )
                if not entry:
                    continue
                d = date(*[int(entry[i]) for i in (1, 2, 3)])
                if d >= STOP:
                    break
                if d != FIRST + count * DAY:
                    raise ValueError(f"Gap after {prev} at {d} in source {year}")
                # A month begins with an ordinal (e.g. 2nd Lunar Month).
                number = int(entry[4])
                if entry[5]:
                    ref_leap = int(number == ref_month)
                    ref_month = number
                    if ref_month == 1 and not ref_leap:
                        ref_year += 1
                    number = 1
                if dates[d] != (ref_year, ref_month, number, ref_leap):
                    mismatches.append((d, line[:48], dates[d]))
                prev = d
                count += 1
    print(
        "Rows",
        count,
        "bytes",
        byte_count,
        "SHA256 of concatenated HKO texts",
        fingerprint.hexdigest(),
    )
    print("Disagreements", len(mismatches), mismatches[:12])
    if count != (STOP - FIRST).days or mismatches:
        raise ValueError("Review HKO date differences before relying on the calendar")


def audit_umm():
    """Validate the overlapping Utrecht table without executing remote JavaScript."""
    import re
    from hashlib import sha256

    import requests

    url = "https://webspace.science.uu.nl/~gent0113/islam/addfiles/islamcalendar_dat.js"
    response = requests.get(url, timeout=25)
    response.raise_for_status()
    match = re.search(r"ummalqura_dat\s*=\s*new Array\(([\s,0-9]+)\)", response.text)
    if not match:
        raise ValueError("Utrecht calendar table unavailable")
    starts = list(map(int, match[1].split(",")))
    if starts[0] != 28607 or any(a >= b for a, b in pairwise(starts)):
        raise ValueError("Review Utrecht epoch or month ordering")
    # R. van Gent's table begins with 1 Muharram 1356 AH. Its modified
    # chronological Julian day equals the Gregorian ordinal minus 678575.
    n = 0
    d = FIRST
    while d < STOP:
        offset = d.toordinal() - 678575
        if starts[0] <= offset < starts[-1]:
            i = bisect_right(starts, offset) - 1
            y, m = divmod(i, 12)
            ref = (1356 + y, m + 1, offset - starts[i] + 1)
            if ref != hijri_date(d):
                raise ValueError(f"Calendar disagreement on {d}, reference {ref}")
            n += 1
        d += DAY
    if n != 32781:
        raise ValueError(f"Review changed reference coverage, {n} days")
    print(
        "Rows",
        n,
        "bytes",
        len(response.content),
        "SHA256 of Utrecht data",
        sha256(response.content).hexdigest(),
    )


if __name__ == "__main__":
    import argparse

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "--audit-hko",
        action="store_true",
        help="Compare to Hong Kong Observatory tables online",
    )
    cli.add_argument(
        "--audit-umm",
        action="store_true",
        help="Compare to the Utrecht Umm al-Qura month starts online",
    )
    args = cli.parse_args()
    if args.audit_hko:
        audit_hko()
    if args.audit_umm:
        audit_umm()
    if not (args.audit_hko or args.audit_umm):
        build()
