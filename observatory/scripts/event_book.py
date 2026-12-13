"""Compact the release's independent event sources. No station outcomes select dates."""

import csv
import gzip
import json
from collections import defaultdict
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from scripts.sr_matching import numeric

D = Path(__file__).resolve().parents[1] / "data"


def read(name):
    return json.loads((D / name).read_text())


def csv_rows(name):
    with (D / name).open() as f:
        yield from csv.DictReader(f)


def pack(name, data):
    raw = json.dumps(
        data, ensure_ascii=False, allow_nan=False, separators=(",", ":")
    ).encode()
    (D / name).write_bytes(gzip.compress(raw, compresslevel=7, mtime=0))


def build():
    space = read("space.json")["days"]
    dates = list(space)
    assert (
        dates == sorted(dates)
        and len(dates)
        == (date.fromisoformat(dates[-1]) - date.fromisoformat(dates[0])).days + 1
    )
    number = {d: i for i, d in enumerate(dates)}
    series = read("days.json")

    def bitmap(a, test):
        return sum((1 << i) for i, v in enumerate(a) if v is not None and test(v))

    for j, entry in enumerate(series):
        traces = json.loads(gzip.decompress((D / f"traces/{j}.json.gz").read_bytes()))
        for r in entry["dates"]:
            v, _, z = traces[r[0]]
            bits = [
                bitmap(v, lambda x: True),
                bitmap(z, lambda x: True),
                bitmap(z, lambda x: x > 3.5),
                bitmap(z, lambda x: x < -3.5),
            ]
            assert (
                bits[1].bit_count() == r[5]
                and bits[2].bit_count() + bits[3].bit_count() == r[6]
            )
            r.extend(bits)
    pack("event-days.json.gz", series)
    meta = {}
    records = []
    rows = defaultdict(lambda: defaultdict(list))

    def category(group, label, d=None, record=None, **kw):
        key = (group, label)
        if key not in meta:
            meta[key] = dict(group=group, label=label, **kw)
        if d is not None:
            cell = rows[key][number[d]]
            if record is not None:
                cell.append(record)

    flags = numeric(pd.DatetimeIndex(dates))
    names = {
        "repeat": "All repeated dates",
        "roots369": "Roots 3, 6 and 9",
        "fibonacci": "Fibonacci month and day",
        "ABAB": "ABAB year",
        "same-year-digits": "Four identical year digits",
        "palindrome": "Palindrome · YYYYMMDD",
    }
    for name, mask in flags.items():
        label = names.get(
            name, "Digital root " + name[-1] if name.startswith("root") else name
        )
        group = (
            "Repeated dates" if "/" in name or name == "repeat" else "Number patterns"
        )
        category(
            group, label, key=name, descriptive=name in ("ABAB", "same-year-digits")
        )
        for i in np.flatnonzero(mask):
            category(group, label, dates[i])
    cal = {}
    for c in csv_rows("lunar-years.csv"):
        d = c["date"]
        a = space[d]
        lunar = [
            int(c[k]) if c[k] else None
            for k in (
                "chinese_year",
                "chinese_month",
                "chinese_day",
                "leap_month",
                "hijri_year",
                "hijri_month",
                "hijri_day",
            )
        ]
        cal[d] = lunar + [a[0], a[1], a[3], a[5], a[6]]
        category("Lunar years", "Every calendar day", d, descriptive=True)
        if lunar[5:] == [1, 1]:
            category("Lunar years", "Hijri New Year", d)
        if lunar[1:4] == [1, 1, 0]:
            category("Lunar years", "Chinese New Year", d, key="Lunar New Year")
    assert len(cal) == len(dates)
    unknown = {}
    for name in ["culture-flags.csv", "space-flags.csv"]:
        for i, row in enumerate(csv_rows(name)):
            assert row["date"] == dates[i]
            for field, value in row.items():
                if field == "date":
                    continue
                unknown.setdefault(field, [])
                if value == "":
                    unknown[field].append(i)
                if value != "1":
                    continue
                if (
                    field.startswith("Astro ")
                    and field.endswith(" retrograde")
                    and "turns" not in field
                ):
                    category("Retrograde days", field[6:], row["date"], key=field)
                if field in (
                    "Solar M/X report",
                    "Solar F10.7 >= 150",
                    "Dst <= -50",
                    "Kp >= 5",
                ):
                    category("Space weather", field, row["date"], key=field)
    covered = set()
    for c in csv_rows("sky-coverage.csv"):
        if c["available"] == "1":
            covered.add(c["date"])
    unknown["flare"] = [
        i
        for i, d in enumerate(dates)
        if not i or d not in covered or dates[i - 1] not in covered
    ]

    def add(e):
        if e["date"] not in number:
            return
        i = len(records)
        records.append(e)
        d, g, n = e["date"], e["group"], e["name"]

        def put(group, label, key=None):
            category(group, label, d, i, key=key)

        if e.get("class"):
            put("Solar flares", "All M and X flares", "flare")
            put("Solar flares", e["class"][0] + " class", "flare")
        elif g == "Planet":
            if n.startswith("Alignment"):
                put("Planetary alignments", "All cluster onsets")
                if "limitDeg" in e:
                    put(
                        "Planetary alignments",
                        f"{len(e['planets'])} planets within {e['limitDeg']}°",
                    )
                else:
                    put(
                        "Planetary alignments",
                        "At least 4 planets within 10°",
                        "Planet alignment",
                    )
            else:
                label = "Conjunctions" if n.endswith("conjunction") else "Oppositions"
                put(label, "All " + label.lower())
                put(label, n, n if n in unknown else None)
        elif g == "Moon":
            if n in ("Full Moon", "New Moon", "First Quarter", "Last Quarter"):
                put("Lunar cycle", "All four phases")
            put("Lunar cycle", n, "Lunar " + n.removeprefix("Lunar "))
        elif g == "Sun":
            if n != "X-class flare report":
                put(
                    "Space weather",
                    n,
                    "ICME onset" if n.startswith("ICME") else "Solar halo CME",
                )
        elif g == "Eclipse":
            put("Eclipses", n, "Solar eclipse" if "solar" in n else "Lunar eclipse")
        elif g == "Season":
            put("Seasons", n)
        elif g == "Geomagnetic":
            return
        elif g in ("Sidereal", "Tropical"):
            if " enters " in n:
                put(g, "All ingresses", "Astro " + g + " ingress")
            put(g, n, "Astro " + n if "Astro " + n in unknown else None)
        else:
            key = next((s for s in [n, "Lunar " + n] if s in unknown), None)
            if g in ("Chinese calendar", "Islamic calendar"):
                g = g.removesuffix(" calendar")
            put(g, n, key)

    for source in (
        "culture.json",
        "lunar-holidays.json",
        "astro.json",
        "sky-events.json",
    ):
        for e in read(source):
            add(e)
    groups = [
        "Christian",
        "Solar flares",
        "Lunar cycle",
        "Lunar years",
        "Planetary alignments",
        "Conjunctions",
        "Oppositions",
        "Repeated dates",
        "Number patterns",
        "Hindu",
        "Islamic",
        "Jewish",
        "Chinese",
        "Buddhist",
        "Tibetan Buddhist",
        "Tithi proxy",
        "Eclipses",
        "Space weather",
        "Seasons",
        "Retrograde days",
        "Tropical",
        "Sidereal",
    ]
    assert set(groups) == {k[0] for k in meta}
    order = [
        "Christmas",
        "All M and X flares",
        "Full Moon",
        "New Moon",
        "First Quarter",
        "Last Quarter",
        "All cluster onsets",
        "Every calendar day",
        "All conjunctions",
        "All oppositions",
        "All ingresses",
    ]

    def sort(k):
        label = k[1]
        return (
            groups.index(k[0]),
            order.index(label) if label in order else 20,
            list(meta).index(k) if k[0] in ["Repeated dates", "Number patterns"] else 0,
            label,
        )

    events = []
    for k in sorted(meta, key=sort):
        events.append(
            dict(**meta[k], rows=[[i, *a] for i, a in sorted(rows[k].items())])
        )
    flags_used = {m.get("key") for m in events}
    unknown = {k: v for k, v in unknown.items() if k in flags_used and v}
    print(len(events), "choices", len(records), "calendar entries", len(dates), "dates")
    pack(
        "event-book.json.gz",
        {
            "events": events,
            "records": records,
            "dates": dates,
            "calendar": list(cal.values()),
            "unknown": unknown,
        },
    )


if __name__ == "__main__":
    build()
