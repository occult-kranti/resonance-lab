"""Run independent checks on astronomical and daily context outputs."""

import csv
import json
from datetime import datetime

import numpy as np
from space import DATA, DAYS, RAW

events = json.loads((DATA / "astro.json").read_text())
daily = json.loads((DATA / "space.json").read_text())
kp3 = json.loads((DATA / "kp3.json").read_text())["days"]
assert list(daily["days"]) == DAYS and list(kp3) == DAYS
for d, row in daily["days"].items():
    assert len(row) == len(daily["fields"])
    assert 0 <= row[0] < 360 and 350000 < row[1] < 410000 and 0.98 < row[2] < 1.02
    assert len(kp3[d]) == 8 and row[3] == max(kp3[d]) and 0 <= row[3] <= 9
    assert row[4] >= 0 and row[10] in (0, 1, 2)
    assert all(hours is None or 0 <= hours <= 24 for hours in row[11:13])
assert daily["days"]["2024-05-11"][3:5] == [9, 271]
assert daily["days"]["1932-01-01"][5:10] == [None] * 5
assert len({e["date"] for e in events if e["group"] == "Eclipse"}) == 428
assert any(
    e["name"] == "Total solar eclipse" and e["date"] == "2024-04-08" for e in events
)


def stamp(iso):
    return datetime.fromisoformat(iso)


labels = ["New Moon", "First Quarter", "Full Moon", "Last Quarter"]
phases = [e for e in events if e["name"] in labels]
check = list(csv.DictReader((DATA / "phase-checks.csv").open()))
assert len(phases) == len(check) == 4698
delta = []
for e, c in zip(phases, check, strict=True):
    assert e["name"] == labels[int(c["phase"]) // 90]
    delta.append(abs((stamp(e["utc"]) - stamp(c["utc"])).total_seconds()))
    if e["date"] != c["utc"][:10]:
        print("Day mismatch", e, c)
        raise AssertionError
print(
    "Independent Swiss Ephemeris comparison, n, median, max absolute seconds",
    len(delta),
    np.median(delta),
    max(delta),
)
assert max(delta) < 10
assert any(
    e["utc"].startswith("1984-10-09T23:58:09") and e["name"] == "Full Moon"
    for e in phases
)
# USNO times are reported to a minute. Skip unavailable distance extrema.
for filename in ("usno1984.json", "usno.json", "seasons.json"):
    source = json.loads((RAW / filename).read_text())
    delta = []
    for row in source.get("phasedata", source.get("data")):
        name = row.get("phase", row.get("phenom"))
        if name in ("Perihelion", "Aphelion"):
            continue
        time = stamp(
            f"{row['year']:04}-{row['month']:02}-{row['day']:02}T{row['time']}:00Z"
        )
        offset = min(
            abs((stamp(e["utc"]) - time).total_seconds())
            for e in events
            if e["name"].lower().endswith(name.lower())
        )
        delta.append(offset)
    print(filename, len(delta), max(delta))
    assert max(delta) < 60

# Validate join keys, nominal cross-field checks and uniqueness.
assert len({(e["name"], e.get("utc", e["date"])) for e in events}) == len(events)
assert all(e["date"] in daily["days"] for e in events)
assert all(
    stamp(e["utc"]).date().isoformat() == e["date"] for e in events if "utc" in e
)
assert all(daily["days"][e["date"]][3] == e["kp"] for e in events if "kp" in e)
assert sum(e["name"] == "ICME plasma onset" for e in events) == sum(
    r[14] or 0 for r in daily["days"].values()
)
assert all(e["count"] <= daily["days"][e["date"]][15] for e in events if "count" in e)
print("Join, uniqueness, Kp, plasma and flare checks passed.")


def check_modern_crossings():
    """Validate the numerically located crossings against the kernel after 1972."""
    from collections import defaultdict

    from skyfield.api import load
    from skyfield.framelib import ecliptic_frame

    ts = load.timescale()
    eph = load(str((RAW / "de440s.bsp").resolve()))
    pairs = defaultdict(list)
    for e in events:
        if (
            e["group"] == "Planet"
            and e["date"] >= "1972"
            and not e["name"].startswith("Alignment")
        ):
            pair, kind = e["name"].split()
            pairs[tuple(pair.split("–"))].append(
                (stamp(e["utc"]), 0 if kind == "conjunction" else 180)
            )
    residual = []
    for (left, right), rows in pairs.items():
        observer = eph["earth"].at(ts.from_datetimes([dt for dt, _ in rows]))

        def evaluate(body, view=observer):
            obj = eph["sun" if body == "Sun" else body.lower() + " barycenter"]
            return view.observe(obj).apparent().frame_latlon(ecliptic_frame)[1].degrees

        angle = evaluate(left) - evaluate(right) - np.array([deg for _, deg in rows])
        errors = abs((angle + 180) % 360 - 180) * 3600
        for i in np.flatnonzero(errors > 1):
            print(left, right, rows[i], errors[i])
        residual.extend(errors)
    print(
        "Planet crossings, n and max angular residual in arcseconds",
        len(residual),
        max(residual),
    )
    assert max(residual) < 1


check_modern_crossings()
