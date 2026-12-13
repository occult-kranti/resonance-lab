"""Sensitivity to nominal 00:00 UTC midpoint labels in Sierra Nevada data.

The original hourly rows use 00, 10, 20, 30, 40, 50 minute labels within each
hour. Drop the midnight marker in a separate sensitivity analysis without
assigning it to a different date or changing the three-value support rule.
"""

import csv
from datetime import datetime, timedelta
from gzip import open as gzip_open
from itertools import islice
from statistics import mean, median

from challenge_calendar import DATA, DAY, daily, read, root, write


def aggregate(values):
    known = [float(v) for v in values if v]
    return median(known) if len(known) >= 3 else None


def rebuild():
    products = {
        (channel, rule): {} for channel in ("NS", "EW") for rule in ("all", "omit")
    }
    changes = {channel: [0, 0] for channel in ("NS", "EW")}
    with gzip_open(DATA / "sierra.csv.gz", "rt") as f:
        raw = csv.DictReader(f)
        expected = datetime.fromisoformat("2013-03-01T00:00:00Z")
        for row in read("sierra-hourly.csv"):
            samples = list(islice(raw, 6))
            t = datetime.fromisoformat(row["timestamp"])
            assert len(samples) == 6 and t == expected
            for i, s in enumerate(samples):
                assert datetime.fromisoformat(s["timestamp"]) == t + timedelta(
                    minutes=i * 10
                )
            for channel, count in changes.items():
                key = channel + "_f1"
                values = [s[key] for s in samples]
                a = aggregate(values)
                b = aggregate(values[1:]) if t.hour == 0 else a
                assert a == (float(row[key]) if row[key] else None)
                if a != b:
                    count[0] += 1
                    count[1] += int(b is None)
                for rule, v in (("all", a), ("omit", b)):
                    hours = products[(channel, rule)].setdefault(t.date(), {})
                    if v is not None:
                        hours[t.hour] = v
            expected += timedelta(hours=1)
        assert next(raw, None) is None
        assert expected == datetime.fromisoformat("2018-08-16T00:00:00Z")
    return products, changes


def audit():
    products, changes = rebuild()
    reference = {
        (r["channel"], r["event"]): r
        for r in read("calendar-sierra.csv")
        if r["design"] == "weekly"
    }
    output = []
    for (channel, rule), hours in products.items():
        levels = daily(hours)
        for event in ["repeat", "roots369"]:
            targets = {
                d
                for d in hours
                if (d.month == d.day if event == "repeat" else root(d) in (3, 6, 9))
            }
            controls = levels.keys() - targets
            deltas = []
            for d in sorted(targets & levels.keys()):
                baseline = []
                for n in (7, 14, 21, 28):
                    a, b = d - n * DAY, d + n * DAY
                    if a in controls and b in controls:
                        baseline.append((levels[a] + levels[b]) / 2)
                if baseline:
                    deltas.append(levels[d] - mean(baseline))
            if rule == "all":
                r = reference[channel, event]
                assert (
                    len(deltas) == int(r["matched"])
                    and abs(mean(deltas) - float(r["effect"])) < 1e-10
                )
            output.append(
                {
                    "channel": channel,
                    "rule": rule,
                    "event": event,
                    "hours_changed": changes[channel][0] if rule == "omit" else 0,
                    "hours_lost": changes[channel][1] if rule == "omit" else 0,
                    "targets": len(targets),
                    "eligible": len(targets & levels.keys()),
                    "matched": len(deltas),
                    "effect": mean(deltas),
                }
            )
    write("calendar-midnight.csv", output)


if __name__ == "__main__":
    audit()
