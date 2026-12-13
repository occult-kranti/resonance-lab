"""Normalize civil and astronomical dates into a ternary study design matrix."""

import csv
import json
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
FIRST = date(1932, 1, 1)
STOP = date(2026, 12, 13)
DAY = timedelta(days=1)


def build():
    by_day = defaultdict(set)
    starts, stops = {}, {}
    for e in json.loads((DATA / "culture.json").read_text()):
        group, name = e["group"], e["name"]
        start, stop = FIRST.year, STOP.year
        if group in ("Tropical", "Sidereal"):
            label = f"Astro {group} ingress" if " enters " in name else "Astro " + name
        else:
            if e["source"] == "tables":
                if group in ("Hindu", "Buddhist") and name != "Vesak":
                    start = 2001
                if group == "Tibetan Buddhist":
                    start = 2010
            if e["source"] == "kumbh":
                start = stop = 2025
            if e["source"] == "dhaka":
                start = 2020
            lunar = name not in ("Christmas", "Dongzhi", "Makar Sankranti")
            label = ("Lunar " if lunar and not name.startswith("Lunar ") else "") + name
        starts[label], stops[label] = start, stop
        by_day[e["date"]].add(label)
    # Evaluate state at UTC noon to avoid double-counting both directions on a transition day.
    with (DATA / "retrograde.csv").open() as f:
        for row in csv.DictReader(f):
            key = "Astro " + row["planet"] + " retrograde"
            starts[key], stops[key] = FIRST.year, STOP.year
            start = datetime.fromisoformat(row["start_utc"])
            stop = datetime.fromisoformat(row["end_utc"])
            t = start.replace(hour=12, minute=0, second=0)
            while t < stop:
                if t >= start:
                    by_day[t.date().isoformat()].add(key)
                t += DAY
    names = sorted(starts)
    with (DATA / "culture-flags.csv").open("w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["date", *names])
        for idx in range((STOP - FIRST).days):
            d = FIRST + DAY * idx
            present = by_day[d.isoformat()]
            out.writerow(
                [
                    d,
                    *(
                        int(k in present) if starts[k] <= d.year <= stops[k] else ""
                        for k in names
                    ),
                ]
            )
    print(len(names), "columns", (STOP - FIRST).days, "days")


if __name__ == "__main__":
    build()
