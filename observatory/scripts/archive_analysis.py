"""Descriptive, limited-support station cases. Public outputs contain statistics only."""

import argparse
import csv
import datetime as dt
import json
from pathlib import Path

import numpy as np
from archive_validate import afq, heartmath, root, wera
from scipy.signal import welch
from scipy.stats import spearmanr
from wera_read import summarize


def metrics(x):
    q1, median, q3 = np.quantile(x, [0.25, 0.50, 0.75])
    return {
        k: round(float(v), 4)
        for k, v in [
            ("min", x.min()),
            ("max", x.max()),
            ("mean", x.mean()),
            ("median", median),
            ("sd", x.std(ddof=1)),
            ("iqr", q3 - q1),
            ("mad", np.median(np.abs(x - median))),
        ]
    }


def tomsk(cache):
    times, values = afq(cache)
    modes = []
    hrs = np.array([t.hour for t in times])
    for mode in range(4):
        a, f, q = values[:, 3 * mode : 3 * mode + 3].T
        drop = [np.median(f[hrs != h]) for h in np.unique(hrs)]
        modes.append(
            {
                "mode": mode + 1,
                "amplitude": metrics(a),
                "fHz": metrics(f),
                "quality": metrics(q),
                "frequencyMedianDropOneHour": [
                    round(float(min(drop)), 4),
                    round(float(max(drop)), 4),
                ],
                "spearmanAmplitudeFrequency": round(
                    float(spearmanr(a, f).statistic), 3
                ),
                "spearmanAmplitudeQuality": round(float(spearmanr(a, q).statistic), 3),
            }
        )
    return {
        "date": times[0].date().isoformat(),
        "first": times[0].strftime("%H:%M"),
        "last": times[-1].strftime("%H:%M"),
        "rows": len(times),
        "internalGaps": 0,
        "earlyEndSlots": 480 - len(times),
        "modes": modes,
        "caveat": "Partial AFQ example. Zone and amplitude units unverified. Q dimensionless.",
        "source": "https://sos70.ru/?page_id=1079",
    }


def estimate(signal, fs, seconds):
    width = round(seconds * fs)
    f, p = welch(
        signal,
        fs=fs,
        window="hann",
        nperseg=width,
        noverlap=width // 2,
        detrend="constant",
        scaling="density",
        average="mean",
    )
    centers = np.arange(4.25, 40, 0.5)
    power = np.array([p[(f >= c - 0.25) & (f < c + 0.25)].mean() for c in centers])
    selected = (centers >= 6) & (centers < 10)
    idx = np.flatnonzero(selected)[np.argmax(power[selected])]
    return centers, power, int(idx)


def hylaty(cache):
    channels = []
    for key, device in [("elf60", "Ela7"), ("elf300", "Ela10")]:
        data = wera(cache, key)
        fs = len(data) / 300
        for i, label in enumerate(["NS", "EW"]):
            x = data[:, i]
            centers, power, idx = estimate(x, fs, 20)
            sensitivity = [centers[estimate(x, fs, s)[2]] for s in (10, 30)]
            neighbors = ((centers >= 4) & (centers < 6)) | (
                (centers >= 10) & (centers < 12)
            )
            ratio = 10 * np.log10(power[idx] / power[neighbors].mean())
            channels.append(
                {
                    "device": device,
                    "axis": label,
                    "rows": len(x),
                    "sampleHz": round(fs, 5),
                    "peakHz": float(centers[idx]),
                    "peakPower": round(float(power[idx]), 3),
                    "peakContrastDb": round(float(ratio), 2),
                    "alternativePeakHz": [float(hz) for hz in sensitivity],
                    "bandMean": [round(float(v), 3) for v in power],
                }
            )
    return {
        "startUTC": "2014-07-10T14:00:00Z",
        "seconds": 300,
        "channels": channels,
        "binCentersHz": centers.tolist(),
        "units": "ADC counts²/Hz",
        "caveat": "Two co-located receivers. Peak is the strongest 0.5 Hz bin within 6–10 Hz. No field calibration.",
        "source": "https://www.oa.uj.edu.pl/elf/index/data1.htm",
    }


def feed(cache):
    record = heartmath(cache)
    ranking = sorted(record["gaps"], key=lambda g: (-g["hours"], g["start_utc"]))
    total = record["rows"] + record["missing_hours"]
    return {
        "firstUTC": record["first_utc"],
        "lastUTC": record["last_utc"],
        "rows": record["rows"],
        "internalGaps": len(ranking),
        "missingHours": record["missing_hours"],
        "coveragePct": round(record["rows"] / total * 100, 2),
        "ranking": [
            {k: v for k, v in g.items() if k in ("id", "start_utc", "end_utc", "hours")}
            for g in ranking
        ],
        "caveat": "Feed row availability only. Six columns, station mapping and zero semantics unverified.",
    }


def feed_periods(record, out):
    """Count internal absent feed rows once in UTC, clipping partial periods."""
    first = dt.datetime.fromisoformat(record["firstUTC"])
    stop = dt.datetime.fromisoformat(record["lastUTC"]) + dt.timedelta(hours=1)
    membership = {}
    for event in record["ranking"]:
        tick = dt.datetime.fromisoformat(event["start_utc"])
        for hour in range(event["hours"]):
            membership[tick + dt.timedelta(hours=hour)] = event["id"]
    periods = {}
    t = first
    while t < stop:
        for group in ["year", "month", "hour", "month-day", "repeated date"]:
            if group == "repeated date" and t.month != t.day:
                continue
            label = t.strftime(
                {
                    "year": "%Y",
                    "month": "%Y-%m",
                    "hour": "%H",
                    "month-day": "%m-%d",
                    "repeated date": "%Y-%m-%d",
                }[group]
            )
            row = periods.setdefault((group, label), [0, 0, set()])
            row[0] += 1
            if t in membership:
                row[1] += 1
                row[2].add(membership[t])
        t += dt.timedelta(hours=1)
    with (out / "gci-coverage.csv").open("w", newline="") as stream:
        w = csv.writer(stream)
        w.writerow(
            [
                "group",
                "UTC_period",
                "span_hours",
                "present",
                "absent",
                "gap_intersections",
                "row_coverage_pct",
            ]
        )
        for (group, label), (size, absent, ids) in sorted(periods.items()):
            w.writerow(
                [
                    group,
                    label,
                    size,
                    size - absent,
                    absent,
                    len(ids),
                    round(100 * (size - absent) / size, 3),
                ]
            )
    for name in ("year", "month", "hour", "month-day"):
        if (
            sum(r[1] for (g, _), r in periods.items() if g == name)
            != record["missingHours"]
        ):
            raise ValueError("GCI accounting mismatch")


def gap_register(cache, out, context):
    """Write feed-level absences. Context labels do not establish causation."""
    record = heartmath(cache)
    ranked = sorted(record["gaps"], key=lambda g: (-g["hours"], g["start_utc"]))
    aligned = {}
    for path in ("culture-flags.csv", "space-flags.csv"):
        with (context / path).open() as f:
            aligned[path] = {r["date"]: r for r in csv.DictReader(f)}
    series = json.loads((context / "days.json").read_text())
    slots = {
        (s["station"], s["channel"]): {d[0]: (d[1], d[2]) for d in s["dates"]}
        for s in series
        if s["mode"] == 1 and s["metric"] == "frequency"
    }
    records = []
    from collections import Counter

    for rank, g in enumerate(ranked, 1):
        start = dt.datetime.fromisoformat(g["start_utc"])
        end = dt.datetime.fromisoformat(g["end_utc"])
        if start.time() != dt.time() or end.time() != dt.time():
            raise ValueError("recheck day-level context for subdaily boundaries")
        dates = [
            (start.date() + dt.timedelta(days=i)).isoformat()
            for i in range((end - start).days)
        ]
        labels = {}
        for name, rows in aligned.items():
            flags = Counter()
            unknown = 0
            for d in dates:
                for key, value in rows[d].items():
                    if key == "date":
                        continue
                    if value == "1":
                        flags[key] += 1
                    elif value == "":
                        unknown += 1
            group = name.split("-")[0]
            labels[group + "_flag_days"] = " | ".join(
                f"{k} ({n})" for k, n in sorted(flags.items())
            )
            labels[group + "_unknown_cells"] = unknown
        others = []
        for (site, axis), lookup in sorted(slots.items()):
            matched = [lookup[d] for d in dates if d in lookup]
            if matched:
                expected, valid = map(sum, zip(*matched))
                others.append(
                    f"{site} {axis} {valid}/{expected} slots on {len(matched)}/{len(dates)} days"
                )
        previous = dt.datetime.fromisoformat(g["previous_row"])
        key = f"narrow-{int(previous.timestamp())}"
        link = ""
        if (cache / (key + ".meta")).exists():
            link = json.loads((cache / (key + ".meta")).read_text())["url"]
        records.append(
            dict(
                rank=rank,
                id=g["id"],
                station="GCI feed (network export)",
                channels=g["channels"],
                modes="unresolved power fields",
                start_utc=g["start_utc"],
                end_utc=g["end_utc"],
                local_start="",
                local_end="",
                time_note="Unix milliseconds in UTC, no unique site time zone",
                seconds=g["seconds"],
                minutes=g["minutes"],
                hours=g["hours"],
                days=g["days"],
                previous_present=g["previous_row"],
                next_present=g["next_row"],
                start_truncated=False,
                end_truncated=False,
                status=g["status"],
                confidence=g["confidence"],
                cause=g["possible_causes"],
                source_keys=" | ".join(g["evidence"]),
                short_query=link,
                other_mode1_frequency=" | ".join(others)
                or "No intersecting series in days.json",
                **labels,
            )
        )
    with (out / "gci-gaps.csv").open("w", newline="") as stream:
        w = csv.DictWriter(stream, fieldnames=list(records[0]))
        w.writeheader()
        w.writerows(records)
    return records


def main(cache, out):
    out.mkdir(parents=True, exist_ok=True)
    summary = {
        "tomsk": tomsk(cache),
        "hylaty": hylaty(cache),
        "feed": feed(cache),
        "wera": summarize(cache, out),
    }
    feed_periods(summary["feed"], out)
    gap_register(cache, out, root / "data")
    (out / "archive-summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, allow_nan=False, indent=2) + "\n"
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cache", type=Path)
    p.add_argument("--out", type=Path, default=root / "data")
    args = p.parse_args()
    main(args.cache, args.out)
