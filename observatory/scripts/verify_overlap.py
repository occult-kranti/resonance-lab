"""Independent UTC-hour scores and pair-overlap audit using Python standard library."""
from __future__ import annotations

import csv
from datetime import datetime, timezone, timedelta
from itertools import combinations
from pathlib import Path
from statistics import median

DATA = Path("data")
START = datetime(2000, 1, 1, tzinfo=timezone.utc)
HOUR = timedelta(hours=1)


def rows(path):
    with (DATA / path).open(newline="") as source:
        yield from csv.DictReader(source)


def hour(value):
    return (datetime.fromisoformat(value) - START) // HOUR


def stamps():
    maps = {(station, channel): {} for station in ("VER", "SOU", "SN") for channel in ("NS", "EW")}
    for row in rows("polar.csv"):
        key = hour(row["date"] + "T00:00+00:00") + int(row["hour"])
        item = maps[row["station"], row["channel"]]
        assert key not in item
        item[key] = float(row["hz"]) if row["hz"] else None
    for row in rows("sierra-hourly.csv"):
        for channel in ["NS", "EW"]:
            key = hour(row["timestamp"])
            item = maps["SN", channel]
            assert key not in item
            value = row[channel + "_f1"]
            item[key] = float(value) if value else None
    return maps


def score_one(observed):
    """No pandas offsets or sliding arrays. Look up each neighbor separately."""
    offsets = [24*d for d in range(-28, 29) if d]
    result = {}
    for t, value in observed.items():
        if value is None:
            continue
        sample = [v for offset in offsets if (v := observed.get(t + offset)) is not None]
        if len(sample) < 20:
            continue
        mid = median(sample)
        mad = median([abs(v - mid) for v in sample])
        if mad > 0:
            result[t] = (value-mid)/(1.4826*mad)
    return result


def flagged(z):
    return {t for t, value in z.items() if abs(value) > 3.5}


def verify():
    observed = stamps()
    z = {}
    published = {}
    for row in rows("scores.csv"):
        if row["metric"] == "frequency" and row["mode"] == "1":
            published.setdefault((row["station"], row["channel"]), {})[hour(row["start"])] = float(row["z"])
    for key, readings in observed.items():
        values = z[key] = score_one(readings)
        hits = flagged(values)
        assert hits == published[key].keys()
        assert all(abs(values[t] - published[key][t]) < 1e-7 for t in hits)
        print(*key, "scored", len(values), "verified flags", len(hits), flush=True)

    output = []
    for row in rows("overlap.csv"):
        a = row["first"], row["channel"]
        b = row["second"], row["channel"]
        lag = 24 * int(row["lag"])
        sa, sb = z[a], z[b]
        xa, xb = observed[a], observed[b]
        common = sa.keys() & {t-lag for t in sb}
        missing = {t for t, v in xa.items() if v is None and t+lag in xb and xb[t+lag] is None}
        joint = flagged(sa) & {t-lag for t in flagged(sb)}
        same = {t for t in joint if sa[t]*sb[t+lag] > 0}
        assert len(common) == int(row["scored"])
        assert len(joint) - len(same) == int(row["opposite"])
        assert len(same) == int(row["same"])
        assert len(missing) == int(row["simultaneous_missing"])
        if lag == 0:
            for t in sorted(missing | joint):
                label = ("missing" if t in missing else "opposite" if t not in same
                         else "high" if sa[t] > 0 else "low")
                start = START + t*HOUR
                output.append((a[0], b[0], a[1], label, start.isoformat(),
                               (start+HOUR).isoformat(), sa.get(t), sb.get(t)))
    with (DATA / "simultaneous.csv").open("w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["first", "second", "channel", "status", "start", "end",
                         "first_z", "second_z"])
        writer.writerows(sorted(output, key=lambda r: r[4]))


if __name__ == "__main__":
    verify()
