"""Build individual M/X report rows and additional planetary alignment onsets."""

from __future__ import annotations

import csv
import hashlib
import json
import os
import re
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import numpy as np
import requests
from skyfield.api import load
from skyfield.framelib import ecliptic_frame

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RAW = Path(os.environ.get("SPACE_CACHE", ROOT.parent / "raw/space"))
CACHE = RAW / "swpc"
BASE = "https://www.ngdc.noaa.gov/stp/space-weather/swpc-products/daily_reports/solar_event_reports/"
FIRST = date(2017, 1, 1)
LAST = date(2026, 12, 12)
MODERN = [FIRST + timedelta(days=n) for n in range((LAST - FIRST).days + 1)]


def acquire(days=MODERN):
    """NCEI publishes one daily text file. Throttle four reusable sessions."""
    CACHE.mkdir(exist_ok=True, parents=True)

    def worker(chunk):
        with requests.Session() as session:
            for i, d in enumerate(chunk):
                file = d.strftime("%Y%m%devents.txt")
                p = CACHE / file
                if p.exists():
                    continue
                url = BASE + d.strftime("%Y/%m/") + file
                start = time.monotonic()
                try:
                    r = session.get(url, timeout=12)
                    if r.status_code == 429:
                        time.sleep(int(r.headers.get("Retry-After", "30")))
                    if (
                        r.status_code == 200
                        and b":Product:" in r.content
                        and file.encode() in r.content
                        and b"Edited Events" in r.content
                    ):
                        p.write_bytes(r.content)
                    elif r.status_code == 200 and not r.content:
                        # Keep a failed-empty receipt, never an observation.
                        p.with_suffix(".empty").write_bytes(b"")
                    else:
                        print(file, r.status_code, r.text[:50], flush=True)
                except requests.RequestException as e:
                    print(file, e, flush=True)
                if (i + 1) % 150 == 0:
                    print(f"{d} {i + 1} requests", flush=True)
                time.sleep(max(0, 0.36 - (time.monotonic() - start)))

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(worker, [days[i::4] for i in range(4)]))


def stamp(t):
    return t.isoformat() + "Z" if t is not None else None


def clock(d, field, start=None):
    raw = field.strip().lstrip("ABU")
    if not raw or raw == "////":
        return None
    if not re.fullmatch(r"\d{4}", raw) or int(raw[2:]) >= 60 or int(raw[:2]) >= 48:
        raise ValueError((d, field))
    t = datetime.combine(d, datetime.min.time()) + timedelta(
        hours=int(raw[:2]), minutes=int(raw[2:])
    )
    if start is not None and t < start:
        t += timedelta(days=1)
    return t


def event(d, source, number, level, start, maximum, end, observatory, quality):
    begin = clock(d, start)
    peak = clock(d, maximum, begin)
    stop = clock(d, end, begin)
    if peak is None:
        quality.append("missing maximum")
    elif (stop is not None and peak > stop) or (
        begin and peak - begin > timedelta(hours=8)
    ):
        quality.append(f"inconsistent maximum {maximum.strip()}")
        peak = None
    if peak is not None and peak.date() != d:
        quality.append("next-day maximum")
    if stop and begin and stop - begin > timedelta(hours=12):
        quality.append("long duration")
    return {
        "date": str(peak.date() if peak else d),
        "name": f"{level} solar flare",
        "group": "Sun",
        "utc": stamp(peak),
        "source": source,
        "class": level,
        "startUTC": stamp(begin),
        "endUTC": stamp(stop),
        "reportDate": str(d),
        "observatory": observatory,
        "line": number,
        "quality": ", ".join(quality) or "reported",
    }


def legacy(y, content):
    seen = {}
    for i, l in enumerate(content.splitlines(), 1):
        if l[59:60] not in ("M", "X"):
            continue
        if l in seen:
            seen[l]["duplicateLine"] = i
            continue
        assert l[5:7] == str(y)[2:] and l[:5] in ("31777", "33777")
        d = date(y, int(l[7:9]), int(l[9:11]))
        flags = []
        if l.startswith("33777"):
            flags.append("nonstandard data code 33")
        if y < 1997:
            flags.append("pre-1997 optical time possible")
        raw = l[60:63].strip()
        if not raw.isdecimal():
            raise ValueError(l)
        if len(raw) == 1:
            flags.append("single-digit class")
        level = l[59] + (raw if len(raw) == 1 else f"{int(raw) / 10:.1f}")
        codes = l[17] + l[22] + l[27]
        if codes.strip():
            flags.append("source flags " + codes.replace(" ", "-"))
        seen[l] = event(
            d,
            "NOAA GOES XRS",
            i,
            level,
            l[13:17],
            l[23:27],
            l[18:22],
            l[67:71].strip(),
            flags,
        )
    return list(seen.values())


def modern(d, content):
    assert d.strftime(":Date: %Y %m %d") in content
    for i, l in enumerate(content.splitlines(), 1):
        if l[43:46] != "XRA":
            continue
        level = l[58:65].strip()
        if level[:1] not in ("M", "X"):
            continue
        if not re.fullmatch(r"[MX]\d+(?:\.\d+)?", level):
            raise ValueError((d, i, l))
        flags = []
        times = [l[10:15], l[17:22], l[27:32]]
        for field, timecode in zip(["start", "peak", "end"], times, strict=True):
            if timecode[0] in "ABU":
                flags.append(field + " flag " + timecode[0])
        if l[39] != "5":
            flags.append("source quality " + l[39])
        row = event(d, "NOAA SWPC", i, level, *times, l[34:37].strip(), flags)
        row["swpcEvent"] = l[:4].strip()
        row["selected"] = l[5] == "+"
        yield row


def combine_spacecraft(rows):
    """Cross-spacecraft reports can share a peak. Preserve alternate readings."""
    grouped = defaultdict(list)
    for row in rows:
        grouped[row["utc"] or row["line"]].append(row)
    for group in grouped.values():
        distinct_craft = len({row["observatory"] for row in group}) == len(group)
        same_event = len({(row["startUTC"], row["class"]) for row in group}) == 1
        if len(group) == 1 or not (distinct_craft or same_event):
            yield from group
            continue
        choices = sorted(
            group,
            key=lambda row: (
                "long duration" in row["quality"],
                not row["selected"],
                row["line"],
            ),
        )
        selected = choices[0]
        selected["alternates"] = choices[1:]
        selected["quality"] += (
            ", same peak from multiple spacecraft"
            if distinct_craft
            else ", duplicate start and maximum"
        )
        yield selected


def reports():
    previous = {
        r["file"]: r
        for r in csv.DictReader((ROOT / "reports/2-space-inputs.csv").open())
    }
    files = {}
    by_day = defaultdict(list)
    for y in range(1975, 2017):
        name = "goes2015fix.txt" if y == 2015 else f"goes{y}.txt"
        record = previous[name]
        p = RAW / name
        assert hashlib.sha256(p.read_bytes()).hexdigest() == record["sha256"]
        files[y] = record
        for row in legacy(y, p.read_text()):
            by_day[row["reportDate"]].append(row)
    ledger = []
    first = date(1975, 9, 1)
    for i in range((LAST - first).days + 1):
        d = first + timedelta(days=i)
        if d < FIRST:
            source = "NOAA GOES XRS"
            info = files[d.year]
            status = "annual"
            url = info["URL"]
            size = info["bytes"]
            checksum = info["sha256"]
            retrieved = info["retrieved_utc"]
        else:
            source = "NOAA SWPC"
            p = CACHE / d.strftime("%Y%m%devents.txt")
            url = BASE + d.strftime("%Y/%m/") + p.name
            status = "unavailable"
            size = checksum = retrieved = ""
            if p.exists():
                content = p.read_bytes()
                text = content.decode("ascii", errors="replace")
                by_day[str(d)].extend(combine_spacecraft(modern(d, text)))
                size = len(content)
                checksum = hashlib.sha256(content).hexdigest()
                retrieved = (
                    datetime.fromtimestamp(p.stat().st_mtime, UTC).date().isoformat()
                )
                status = (
                    "daily" if "NO EVENT REPORTS" not in text.upper() else "no reports"
                )
            elif p.with_suffix(".empty").exists():
                status = "empty file"
                size = 0
                checksum = hashlib.sha256(b"").hexdigest()
                retrieved = (
                    datetime.fromtimestamp(p.with_suffix(".empty").stat().st_mtime, UTC)
                    .date()
                    .isoformat()
                )
        rows = by_day[str(d)]
        got = status not in ("unavailable", "empty file")
        ledger.append(
            [
                str(d),
                source,
                int(got),
                len(rows) if got else "",
                sum(not r["utc"] for r in rows) if got else "",
                status,
                size,
                checksum,
                url,
                retrieved,
            ]
        )
    events = [r for rows in by_day.values() for r in rows]
    peaks = Counter(r["utc"] for r in events if r["utc"])
    for row in events:
        if peaks[row["utc"]] > 1:
            row["quality"] += ", shared peak minute"
    return events, ledger


PLANETS = ("Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune")
CLUSTERS = ((3, 3), (5, 30), (6, 60), (7, 90))


def span_degrees(values):
    """Length of the shortest enclosing circular arc for each input row."""
    ordered = np.sort(values, axis=-1)
    closed = np.concatenate([ordered, ordered[..., :1] + 360], axis=-1)
    return 360 - np.diff(closed, axis=-1).max(axis=-1)


def arc_rows(days, lon):
    """Distinct combinations, evaluated once per civil day at noon."""
    from itertools import combinations

    existing = {
        (e["date"], tuple(sorted(e["name"].split(" · ")[1].split(", "))))
        for e in json.loads((DATA / "astro.json").read_text())
        if e["name"].startswith("Alignment · ")
    }
    for size, threshold in CLUSTERS:
        for group in combinations(range(len(PLANETS)), size):
            names = [PLANETS[k] for k in group]
            arc = span_degrees(lon[:, group])
            mask = arc <= threshold
            edges = np.flatnonzero(np.diff(np.r_[False, mask, False]))
            for start, stop in edges.reshape(-1, 2):
                tightest = int(start + np.argmin(arc[start:stop]))
                key = (days[start], tuple(sorted(names)))
                if key in existing:
                    continue
                yield {
                    "date": days[start],
                    "utc": days[start] + "T12:00:00Z",
                    "name": f"Alignment ≤{threshold}° · " + ", ".join(names),
                    "group": "Planet",
                    "source": "JPL DE440s",
                    "planets": names,
                    "arcDeg": round(float(arc[start]), 4),
                    "limitDeg": threshold,
                    "days": int(stop - start),
                    "lastDate": days[stop - 1],
                    "tightestDate": days[tightest],
                    "minArcDeg": round(float(arc[tightest]), 4),
                    "quality": "boundary truncated"
                    if start == 0 or stop == len(days)
                    else "noon sample",
                }


def alignments():
    if __package__:
        from .space import DAYS, historical_offset
    else:
        from space import DAYS, historical_offset
    # Follow the same geocentric noon grid and civil clocks as astro.json.
    for row in csv.DictReader((ROOT / "reports/2-space-inputs.csv").open()):
        if row["file"] in ("de440s.bsp", "tai-utc.dat"):
            assert (
                hashlib.sha256((RAW / row["file"]).read_bytes()).hexdigest()
                == row["sha256"]
            )
    ts = load.timescale()
    eph = load(str((RAW / "de440s.bsp").resolve()))
    t = ts.utc(1932, 1, 1 + np.arange(len(DAYS)), 12)
    early = t.tt < 2437300.5
    drift = (t.tt >= 2437300.5) & (t.tt < 2441317.5)
    corrections = np.zeros_like(t.tt)
    corrections[early] = t.delta_t[early] - 42.184
    corrections[drift] = historical_offset(t.tai[drift] - 2400000.5) - 10
    earth = eph["earth"].at(t + corrections / 86400)
    lon = np.stack(
        [
            earth.observe(eph[p.lower() + " barycenter"])
            .apparent()
            .frame_latlon(ecliptic_frame)[1]
            .degrees
            for p in PLANETS
        ],
        axis=1,
    )
    return list(arc_rows(DAYS, lon))


def run():
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--offline", action="store_true", help="Read only existing SWPC cache files"
    )
    parser.add_argument(
        "--update",
        action="store_true",
        help="Allow an explicitly inspected source revision",
    )
    parser.add_argument(
        "--allow-partial",
        action="store_true",
        help="Record unavailable modern days as unavailable",
    )
    args = parser.parse_args()
    if not args.offline:
        acquire()
    flares, ledger = reports()
    destination = DATA / "sky-coverage.csv"
    if destination.exists():
        previous = {row["date"]: row for row in csv.DictReader(destination.open())}
        changed = [r[0] for r in ledger if previous.get(r[0], {}).get("sha256") != r[7]]
        for r in ledger:
            if r[0] in previous and previous[r[0]]["sha256"] == r[7]:
                r[9] = previous[r[0]]["retrieved_utc"]
        if changed and not args.update:
            raise ValueError(
                f"Inspect changes before --update, {len(changed)} dates, first {changed[0]}"
            )
    gaps = [r[0] for r in ledger if not r[2]]
    if gaps and not args.allow_partial:
        raise ValueError(
            f"{len(gaps)} missing inputs, retry or record explicitly with --allow-partial"
        )
    groups = alignments()
    entries = sorted(
        flares + groups, key=lambda e: (e["date"], e["utc"] or "", e["name"])
    )
    assert all(not e["utc"] or e["utc"].startswith(e["date"]) for e in entries)
    print(
        len(flares),
        "flare reports",
        len(groups),
        "alignment runs",
        len(gaps),
        "unavailable report dates",
    )
    with destination.open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            [
                "date",
                "source",
                "available",
                "reports",
                "peakMissing",
                "status",
                "bytes",
                "sha256",
                "url",
                "retrieved_utc",
            ]
        )
        writer.writerows(ledger)
    (DATA / "sky-events.json").write_text(
        json.dumps(entries, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        + "\n"
    )


if __name__ == "__main__":
    run()
