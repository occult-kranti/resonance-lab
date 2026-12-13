"""Round 4 diagnostics. Independent calendar, date-shift and frequency calculations."""

import csv
import json
from datetime import date, datetime, timedelta
from pathlib import Path
from statistics import mean, median
from zoneinfo import ZoneInfo

DATA = Path(__file__).resolve().parents[1] / "data"
DAY = timedelta(days=1)


def read(name):
    with (DATA / name).open() as f:
        yield from csv.DictReader(f)


def write(name, rows):
    with (DATA / name).open("w", newline="") as f:
        out = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def root(d):
    n = sum(int(c) for c in d.strftime("%Y%m%d"))
    while n > 9:
        n = sum(map(int, str(n)))
    return n


def phase_dates():
    rows = []
    moshier = list(read("phase-checks.csv"))
    for zone in [
        "UTC",
        "America/New_York",
        "Europe/Madrid",
        "Asia/Kolkata",
        "Asia/Tomsk",
    ]:
        for source, phase in [("New", 0), ("Full", 180)]:
            days = [
                datetime.fromisoformat(r["utc"]).astimezone(ZoneInfo(zone)).date()
                for r in moshier
                if int(r["phase"]) == phase
            ]
            for start, end in [(1933, 1960), (1961, 2025), (2013, 2018)]:
                selected = [d for d in days if start <= d.year <= end]
                counts = [sum(root(d) == i for d in selected) for i in range(1, 10)]
                rows.append(
                    dict(
                        zone=zone,
                        phase=source,
                        start=start,
                        end=end,
                        dates=len(selected),
                        repeats=sum(d.month == d.day for d in selected),
                        **{f"root{i + 1}": v for i, v in enumerate(counts)},
                    )
                )
    write("calendar-zones.csv", rows)


def shifts():
    flags = list(read("culture-flags.csv"))
    rows = []
    repeat = {date(y, m, m) for y in range(1961, 2026) for m in range(1, 13)}
    for key in flags[0]:
        if key == "date" or key.startswith("Astro "):
            continue
        valid = {date.fromisoformat(r["date"]): r[key] for r in flags if r[key] != ""}
        covered = [d for d in repeat if all(d + t * DAY in valid for t in (-1, 0, 1))]
        # Event +1 means the observation is on the following day.
        counts = [sum(valid[d - t * DAY] == "1" for d in covered) for t in (-1, 0, 1)]
        rows.append(
            {
                "event": key,
                "common": len(covered),
                "prior": counts[0],
                "same": counts[1],
                "after": counts[2],
            }
        )
    write("calendar-shifts.csv", rows)


def daily(hourly):
    # Exclusion + support + positive median absolute deviation determine
    # whether a z-score exists. No amplitude or anomaly thresholds here.
    dates = sorted(hourly)
    eligible = {}
    for i, d in enumerate(dates):
        hours = set()
        if len(hourly[d]) < 20:
            continue
        neighbors = dates[max(0, i - 28) : i] + dates[i + 1 : i + 29]
        for h in hourly[d]:
            other = [hourly[day][h] for day in neighbors if h in hourly[day]]
            if len(other) >= 20:
                center = median(other)
                if median([abs(x - center) for x in other]) > 0:
                    hours.add(h)
        if len(hours) >= 20 and len({h // 6 for h in hours}) == 4:
            eligible[d] = median(hourly[d].values())
    return eligible


def sunrise(dayset):
    import swisseph as swe

    output = [
        r for r in read("culture-flags.csv") if date.fromisoformat(r["date"]) in dayset
    ]
    base = {date.fromisoformat(r["date"]) for r in output if r["Lunar Ekadashi"] == "1"}
    yield "06:00 IST", base
    bins = {i: set() for i in range(1, 16)}
    for d in sorted(dayset):
        t = swe.julday(d.year, d.month, d.day, 0.5)
        sun, moon = [
            swe.calc_ut(t, body, swe.FLG_MOSEPH)[0][0] for body in (swe.SUN, swe.MOON)
        ]
        bins[int((moon - sun) % 180 // 12) + 1].add(d)
    assert bins[11] == base
    for i, selected in bins.items():
        yield f"Tithi {i}+{i + 15}", selected
    for city, lon, lat in [
        ("Delhi", 77.21, 28.61),
        ("Mumbai", 72.88, 19.08),
        ("Kolkata", 88.36, 22.57),
    ]:
        selected = set()
        for d in sorted(dayset):
            start = swe.julday(d.year, d.month, d.day, 0) - 5.5 / 24
            status, result = swe.rise_trans(
                start,
                swe.SUN,
                swe.CALC_RISE,
                (lon, lat, 0),
                1013.25,
                15,
                flags=swe.FLG_MOSEPH,
            )
            assert status == 0 and start < result[0] < start + 1
            sun, moon = [
                swe.calc_ut(result[0], body, swe.FLG_MOSEPH)[0][0]
                for body in (swe.SUN, swe.MOON)
            ]
            if int((moon - sun) % 360 // 12) + 1 in (11, 26):
                selected.add(d)
        yield city, selected


def station():
    docs = json.loads((DATA / "space.json").read_text())
    phase = {
        date.fromisoformat(d): v[docs["fields"].index("angle")]
        for d, v in docs["days"].items()
    }
    results, variants = [], []
    for channel in ("NS", "EW"):
        hourly = {}
        for row in read("sierra-hourly.csv"):
            t = datetime.fromisoformat(row["timestamp"])
            values = hourly.setdefault(t.date(), {})
            if row[channel + "_f1"]:
                values[t.hour] = float(row[channel + "_f1"])
        assert max(hourly) - min(hourly) == (len(hourly) - 1) * DAY
        levels = daily(hourly)
        if channel == "NS":
            choices = dict(sunrise(hourly))
        for city, selected in choices.items():
            controls = levels.keys() - selected
            means = []
            for d in sorted(selected & levels.keys()):
                paired = []
                for n in (7, 14, 21, 28):
                    a, b = d - n * DAY, d + n * DAY
                    if a in controls and b in controls:
                        paired.append((levels[a] + levels[b]) / 2)
                if paired:
                    means.append(levels[d] - mean(paired))
            variants.append(
                {
                    "channel": channel,
                    "clock": city,
                    "targets": len(selected),
                    "changed": len(selected ^ choices["06:00 IST"]),
                    "eligible": len(selected & levels.keys()),
                    "matched": len(means),
                    "effect": mean(means),
                }
            )
        for k in (
            "repeat",
            "root1",
            "root2",
            "root3",
            "root4",
            "root5",
            "root6",
            "root7",
            "root8",
            "root9",
            "roots369",
        ):
            targets = (
                {d for d in hourly if d.day == d.month}
                if k == "repeat"
                else {d for d in hourly if str(root(d)) in k}
            )
            controls = set(levels) - targets
            for design, lags in [
                ("weekly", (7, 14, 21, 28)),
                ("nonweekly", (5, 11, 17, 23)),
                ("phase", ()),
            ]:
                deltas = []
                for d in sorted(targets & levels.keys()):
                    if lags:
                        others = []
                        for n in lags:
                            pair = [d - n * DAY, d + n * DAY]
                            if all(x in controls for x in pair):
                                others.extend(pair)
                    else:
                        others = []
                        for sign in (-1, 1):
                            for n in range(1, 41):
                                x = d + sign * n * DAY
                                if (
                                    x in controls
                                    and abs((phase[d] - phase[x] + 180) % 360 - 180)
                                    <= 15
                                ):
                                    others.append(x)
                                    break
                    if len(others) >= 2:
                        deltas.append(levels[d] - mean(levels[x] for x in others))
                results.append(
                    {
                        "channel": channel,
                        "event": k,
                        "design": design,
                        "targets": len(targets),
                        "eligible": len(targets & levels.keys()),
                        "matched": len(deltas),
                        "effect": mean(deltas) if deltas else None,
                    }
                )
    write("calendar-sierra.csv", results)
    write(
        "calendar-sunrise.csv",
        [v for v in variants if not v["clock"].startswith("Tithi")],
    )
    write("calendar-tithi.csv", [v for v in variants if v["clock"].startswith("Tithi")])
    ref = {
        (r["channel"], r["event"], r["design"]): r
        for r in read("contrasts.csv")
        if r["station"] == "SN"
        and r["mode"] == "1"
        and r["metric"] == "frequency"
        and r["outcome"] == "level"
        and r["shift"] == "0"
    }
    for row in results + [
        dict(r, event="Lunar Ekadashi", design="weekly")
        for r in variants
        if r["clock"] == "06:00 IST"
    ]:
        r = ref[row["channel"], row["event"], row["design"]]
        assert all(row[k] == int(r[k]) for k in ("targets", "eligible", "matched"))
        assert abs(row["effect"] - float(r["effect"])) < 1e-10
    print("Compared 6 repeated date, 60 root and 2 tithi rows to contrasts.csv")


if __name__ == "__main__":
    phase_dates()
    shifts()
    station()
