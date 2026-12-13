"""Descriptive UTC calendar overlap. Do not read signal values or select by outcomes."""

import csv
import json
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np
from culture import clock_labels, labels

DATA = Path(__file__).resolve().parents[1] / "data"


def read(name):
    with (DATA / name).open() as f:
        yield from csv.DictReader(f)


def write(name, rows):
    with (DATA / name).open("w", newline="") as f:
        out = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def mean_month_demo(new, full):
    """Post hoc demonstration of date arithmetic using no station data."""
    # Epoch from independent Moshier phase, rounded to minute. Constant
    # mean month at J2000 from NASA calendars.html, without periodic terms.
    epoch, month, rows = datetime(2000, 1, 6, 18, 14), 29.5305888531, []
    synthetic = [
        {
            (epoch + timedelta(days=(n + shift) * month)).date().isoformat()
            for n in range(-900, 350)
        }
        for shift in [0, 0.5]
    ]
    for start, end in [
        (1932, 1960),
        (1961, 1992),
        (1993, 2025),
        (1961, 2025),
        (1932, 2026),
    ]:
        counts = []
        for events in [new, full, *synthetic]:
            counts.append(
                Counter(
                    1 + (int(d.replace("-", "")) - 1) % 9
                    for d in events
                    if start <= int(d[:4]) <= end and d <= "2026-12-12"
                )
            )
        for r in range(1, 10):
            rows.append(
                {
                    "start": start,
                    "end": end,
                    "root": r,
                    "new": counts[0][r],
                    "full": counts[1][r],
                    "mean_month_new": counts[2][r],
                    "mean_month_full": counts[3][r],
                }
            )
    write("calendar-root-alias.csv", rows)
    print(
        "Annual and monthly residuals",
        1 - 27 * 365.2425 / month + 333,
        1 - 27 * 365.2425 / 12 / month + 27,
    )


def build():
    inputs = {r["date"]: r for r in read("culture-flags.csv")}
    space = json.loads((DATA / "space.json").read_text())
    ast = json.loads((DATA / "astro.json").read_text())
    new = {r["date"] for r in ast if r["name"] == "New Moon"}
    full = {r["date"] for r in ast if r["name"] == "Full Moon"}
    mean_month_demo(new, full)
    station = defaultdict(set)
    for r in read("polar.csv"):
        station[r["station"]].add(r["date"])
    station["HRN"] = {r["date"] for r in read("hrn.csv")}
    station["NCK"] = {r["timestamp"][:10] for r in read("nck.csv")}
    station["SN"] = {r["timestamp"][:10] for r in read("sierra-hourly.csv")}
    station["NCK_dpfv"] = {r["date"] for r in read("nck-dpfv.csv")}
    times = Counter(r["SR_max_ts"][11:16] for r in read("hrn.csv") if r["SR_max_ts"])
    print(
        "Timestamp grid",
        len(times),
        sorted({t[3:] for t in times}),
        sum(times.values()),
    )
    print(
        "Repeating clock maximum labels",
        {t: n for t, n in times.items() if any(clock_labels(int(t[:2]), int(t[3:])))},
    )
    keys = sorted(
        set().union(*(labels(date.fromisoformat(d)) for d in inputs))
        | {"All", "Year AAAA", "Palindrome"}
    )
    columns = [x for x in next(iter(inputs.values())) if x != "date"]
    repeated, summary, overlaps, alias = [], [], [], []
    by_day = defaultdict(list)
    for r in json.loads((DATA / "culture.json").read_text()):
        by_day[r["date"]].append(r["group"] + " / " + r["name"])
    for cohort, lo, hi in (
        ("replication", "1961-01-01", "2025-12-31"),
        ("extended", "1932-01-01", "2026-12-12"),
    ):
        dates = [d for d in inputs if lo <= d <= hi]
        angles = np.asarray(
            [space["days"][d][space["fields"].index("angle")] for d in dates]
        )
        assert np.isfinite(angles).all()
        by_tag = defaultdict(list)
        for i, d in enumerate(dates):
            tags = list(labels(date.fromisoformat(d)))
            for tag in ["All", *tags]:
                by_tag[tag].append(i)
            if cohort == "extended" and "Repeated date" in tags:
                rx = sorted(
                    x.split()[1]
                    for x in columns
                    if x.endswith("retrograde")
                    and "turns" not in x
                    and inputs[d][x] == "1"
                )
                repeated.append(
                    {
                        "date": d,
                        "numeric": " | ".join(tags),
                        "new": int(d in new),
                        "full": int(d in full),
                        "labels": " | ".join(by_day[d]),
                        "retrograde_noon": " | ".join(rx),
                        "days_in_source": " | ".join(
                            k for k, v in station.items() if d in v
                        ),
                    }
                )
        for tag in keys:
            targets = [dates[i] for i in by_tag[tag]]
            counts = Counter(x for d in targets for x in by_day[d])
            summary.append(
                dict(
                    cohort=cohort,
                    label=tag,
                    days=len(targets),
                    years=len({d[:4] for d in targets}),
                    new=len(set(targets) & new),
                    full=len(set(targets) & full),
                    culture_rows=sum(counts.values()),
                    any_label=sum(bool(by_day[d]) for d in targets),
                    mercury_retrograde_noon=sum(
                        inputs[d]["Astro Mercury retrograde"] == "1" for d in targets
                    ),
                    **{k: len(set(targets) & v) for k, v in station.items()},
                )
            )
            for event in columns:
                c = Counter(inputs[d][event] for d in targets)
                overlaps.append(
                    {
                        "cohort": cohort,
                        "label": tag,
                        "event": event,
                        "days": len(targets),
                        "covered": c["0"] + c["1"],
                        "unavailable": c[""],
                        "coincident": c["1"],
                    }
                )
        for gap in (5, 7, 11, 14, 17, 21, 23, 28):
            # Include both members only. A phase difference near 180 also
            # preserves the pooled new-or-full exposure.
            selected = set(by_tag["Repeated date"])
            pairs = [
                (i - gap, i, i + gap)
                for i in sorted(selected)
                if i >= gap
                and i + gap < len(dates)
                and i - gap not in selected
                and i + gap not in selected
            ]
            a, m, b = np.array(pairs).T
            diffs = np.abs(
                (angles[np.r_[a, b]] - angles[np.r_[m, m]] + 180) % 360 - 180
            )
            alias.append(
                {
                    "cohort": cohort,
                    "lag": gap,
                    "pairs": len(pairs),
                    "comparisons": len(diffs),
                    "mean_degrees": round(float(diffs.mean()), 3),
                    "near_same_15": int((diffs <= 15).sum()),
                    "near_opposite_15": int((diffs >= 165).sum()),
                }
            )
    write("calendar-numerics.csv", summary)
    write("calendar-coincidences.csv", overlaps)
    write("calendar-repeated.csv", repeated)
    write("calendar-alias.csv", alias)


if __name__ == "__main__":
    build()
