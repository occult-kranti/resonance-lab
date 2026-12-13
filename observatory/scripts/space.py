"""Rebuild space-weather and astronomical context. Input cache lives outside the site."""

import csv
import hashlib
import json
import os
import re
import sys
from collections import Counter
from datetime import UTC, date, datetime, timedelta
from itertools import combinations
from pathlib import Path

import numpy as np
import requests
from skyfield import almanac
from skyfield.api import load
from skyfield.framelib import ecliptic_frame
from urllib3.util.retry import Retry

ROOT = Path(__file__).resolve().parents[1]
RAW = Path(os.environ.get("SPACE_CACHE", ROOT.parent / "raw/space"))
RAW.mkdir(exist_ok=True, parents=True)
ACCESS = ROOT / "reports/1-space-access.csv"
REPORT = ROOT / "reports/2-space-inputs.csv"
DATA = ROOT / "data"
START, STOP = date(1932, 1, 1), date(2026, 12, 13)
DAYS = [(START + timedelta(days=i)).isoformat() for i in range((STOP - START).days)]
SOURCES = {r["file"]: r["URL"] for r in csv.DictReader(ACCESS.open())}
INPUTS = [
    "de440s.bsp",
    "gfz.txt",
    "omnidaily.dat",
    "lasco.html",
    "cmecatalog.txt",
    "usno1984.json",
    "usno.json",
    "seasons.json",
]
SOURCES["tai-utc.dat"] = "https://maia.usno.navy.mil/ser7/tai-utc.dat"
INPUTS.extend(["tai-utc.dat", "silso_cycles", "glm.nc"])
for century in (1901, 2001):
    for kind in ("solar", "lunar"):
        INPUTS.append(f"{kind}{century}.html")
for y in range(1975, 2017):
    filename = f"goes{y}.txt"
    SOURCES[filename] = SOURCES["goes.html"] + f"goes-xrs-report_{y}.txt"
    INPUTS.append(filename)
SOURCES["goes2015fix.txt"] = (
    SOURCES["goes.html"] + "goes-xrs-report_2015_modifiedreplacedmissingrows.txt"
)
INPUTS.append("goes2015fix.txt")


def download():
    from concurrent.futures import ThreadPoolExecutor

    def fetch(k):
        p = RAW / k
        if not p.exists():
            retries = Retry(
                total=2, backoff_factor=1, status_forcelist=(429, 500, 502, 503, 504)
            )
            with requests.Session() as session:
                session.mount(
                    "https://", requests.adapters.HTTPAdapter(max_retries=retries)
                )
                r = session.get(SOURCES[k], timeout=90)
                r.raise_for_status()
            if not r.content or (
                r.content.lstrip().startswith(b"<") and k.startswith("goes")
            ):
                raise ValueError(f"Unexpected response {k}")
            tmp = p.with_suffix(p.suffix + ".partial")
            tmp.write_bytes(r.content)
            tmp.replace(p)
        return [
            k,
            SOURCES[k],
            datetime.fromtimestamp(p.stat().st_mtime, UTC).date(),
            p.stat().st_size,
            hashlib.sha256(p.read_bytes()).hexdigest(),
        ]

    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(fetch, INPUTS))
    if REPORT.exists():
        previous = {row["file"]: row for row in csv.DictReader(REPORT.open())}
        changed = [
            row[0] for row in rows if previous.get(row[0], {}).get("sha256") != row[-1]
        ]
        if not changed:
            return
        if changed and "--update" not in sys.argv:
            raise ValueError(
                f"Inputs changed, inspect and explicitly refresh with --update: {changed}"
            )
        for row in rows:
            if row[0] not in changed:
                row[2] = previous[row[0]]["retrieved_utc"]
    return rows


def write_ledger(rows):
    if rows:
        with REPORT.open("w") as f:
            w = csv.writer(f)
            w.writerow(["file", "URL", "retrieved_utc", "bytes", "sha256"])
            w.writerows(rows)


def historical_offset(mjd):
    """TAI minus UTC in seconds before leap seconds started (1961-1971)."""
    rows = []
    for line in (RAW / "tai-utc.dat").read_text().splitlines():
        fields = line.split()
        if int(fields[0]) >= 1972:
            break
        rows.append(
            [
                float(fields[4]) - 2400000.5,
                float(fields[6]),
                float(fields[11].strip(")")),
                float(fields[13].rstrip("S")),
            ]
        )
    rows = np.array(rows)
    row = rows[np.searchsorted(rows[:, 0], mjd, side="right") - 1]
    return row[..., 1] + (mjd - row[..., 2]) * row[..., 3]


def civil(t):
    # Modern UTC, the earlier linear UTC segments, then UT1 for pre-UTC dates.
    if t.tt >= 2441317.501:
        return t.utc_iso(places=3)
    if t.tt < 2437300.5:
        return t.ut1_strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
    delta = historical_offset(t.tai - 2400000.5)
    return (t + (10 - delta) / 86400).utc_iso(places=3)


def local_solar_cycles(sn):
    # Month of cycle minimum. Keep the WDC-SILSO series in the external cache.
    bounds = []
    for line in (RAW / "silso_cycles").read_text().splitlines():
        w = line.split()
        if w and w[0].isdigit():
            bounds.append((w[1] + "-" + w[2], int(w[0])))
    series = {d: [sn[d], max(n for month, n in bounds if month <= d[:7])] for d in DAYS}
    (RAW / "sunspot-nc.json").write_text(json.dumps(series))


def add(events, utc, name, group, **extra):
    if DAYS[0] <= utc[:10] <= DAYS[-1]:
        d = {"date": utc[:10], "name": name, "group": group}
        if len(utc) > 10:
            d["utc"] = utc
        events.append(dict(d, **extra))


def ephemeris():
    ts = load.timescale()
    eph = load(str((RAW / "de440s.bsp").resolve()))
    earth, moon, sun = eph["earth"], eph["moon"], eph["sun"]
    events = []
    for y in range(START.year, STOP.year + 1, 5):
        print("phases", y, flush=True)
        lo, hi = ts.utc(y, 1, 1), ts.utc(y + 5, 1, 1)
        t, code = almanac.find_discrete(lo, hi, almanac.moon_phases(eph))
        for instant, p, km in zip(
            map(civil, t), code, (moon - earth).at(t).distance().km
        ):
            add(events, instant, almanac.MOON_PHASES[p], "Moon", km=round(km))
            if p == 2 and (km < 360000 or km > 405000):
                add(
                    events,
                    instant,
                    "Supermoon" if km < 360000 else "Micromoon",
                    "Moon",
                    km=round(km),
                )
        t, code = almanac.find_discrete(lo, hi, almanac.seasons(eph))
        for instant, p in zip(map(civil, t), code):
            add(events, instant, almanac.SEASON_EVENTS[p].capitalize(), "Season")

    # Pad the ends for bracketing. Daily samples at 12:00 UTC.
    grid = np.arange(-2, len(DAYS) + 2)
    t = ts.utc(START.year, 1, 1 + grid, 12)
    early = t.tt < 2437300.5
    drift = (t.tt >= 2437300.5) & (t.tt < 2441317.5)
    corrections = np.zeros_like(t.tt)
    corrections[early] = t.delta_t[early] - 42.184
    corrections[drift] = historical_offset(t.tai[drift] - 2400000.5) - 10
    t = t + corrections / 86400
    body = (moon - earth).at(t)
    dist = body.distance().km
    sun_au = (sun - earth).at(t).distance().au

    # Geometric radial velocity roots, corrected by direct ephemeris evaluation.
    def radial(t):
        b = (moon - earth).at(t)
        return np.sum(b.position.km * b.velocity.km_per_s, axis=0) / b.distance().km

    dr = radial(t)
    k = np.flatnonzero(np.diff(np.sign(dr)))
    a, b = t.tt[k], t.tt[k + 1]
    for _ in range(21):
        mid = (a + b) * 0.5
        left = np.sign(radial(ts.tt_jd(mid))) == np.sign(dr[k])
        a, b = np.where(left, mid, a), np.where(left, b, mid)
    time = ts.tt_jd((a + b) * 0.5)
    for utc, sign, km in zip(
        map(civil, time), dr[k], (moon - earth).at(time).distance().km
    ):
        add(
            events,
            utc,
            "Lunar perigee" if sign < 0 else "Lunar apogee",
            "Moon",
            km=round(km),
        )

    observer = earth.at(t)

    def longitude(target):
        return (
            observer.observe(target).apparent().frame_latlon(ecliptic_frame)[1].degrees
        )

    lon = {"Sun": longitude(sun)}
    angle = (longitude(moon) - lon["Sun"]) % 360
    for name in ("Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune"):
        print("planet", name, flush=True)
        lon[name] = longitude(eph[name.lower() + " barycenter"])
    for i, j in combinations(lon, 2):
        # Apparent relative longitude crosses 0 or 180. Ignore touching events.
        phi = (lon[j] - lon[i]) * np.pi / 180
        f = np.sin(phi)
        crossing = np.flatnonzero(f[:-1] * f[1:] < 0)
        left = t.tt[crossing]
        right = t.tt[crossing + 1]
        # Directly solve each sign-changing bracket. Daily splines were
        # inaccurate close to solar conjunctions where deflection changes fast.
        targets = [
            eph["sun" if p == "Sun" else p.lower() + " barycenter"] for p in (i, j)
        ]
        for _ in range(22):
            midpoint = (left + right) * 0.5
            view = earth.at(ts.tt_jd(midpoint))
            x, y = [
                view.observe(obj).apparent().frame_latlon(ecliptic_frame)[1].radians
                for obj in targets
            ]
            move_left = np.sign(np.sin(y - x)) == np.sign(f[crossing])
            left = np.where(move_left, midpoint, left)
            right = np.where(move_left, right, midpoint)
        for idx, root in zip(crossing, (left + right) * 0.5, strict=True):
            kind = "conjunction" if np.cos(phi[idx]) > 0 else "opposition"
            add(events, civil(ts.tt_jd(root)), f"{i}–{j} {kind}", "Planet")
    # Alignment runs require at least four planets spanning <= 10 degrees at noon.
    planets = list(lon)[1:]
    degrees = np.array([lon[p] % 360 for p in planets]).T
    alignment = None
    for d, row in zip(DAYS, degrees[2:-2]):
        candidates = [
            tuple(
                sorted(planets[v] for v in np.flatnonzero((row - origin) % 360 <= 10))
            )
            for origin in row
        ]
        current = max(candidates, key=len)
        if len(current) >= 4 and current != alignment:
            add(events, d + "T12:00:00Z", "Alignment · " + ", ".join(current), "Planet")
        alignment = current
    return events, [
        [round(a, 3) % 360, round(m), round(s, 7)]
        for a, m, s in zip(angle[2:-2], dist[2:-2], sun_au[2:-2])
    ]


def eclipses(events):
    ts = load.timescale()
    for century in (1901, 2001):
        for kind in ("solar", "lunar"):
            source = RAW / f"{kind}{century}.html"
            plain = re.sub("<[^>]+>", "", source.read_text(errors="replace"))
            pattern = r"(?m)^\s*\d{5}\s+(\d{4}\s+\w{3}\s+\d+\s+\d\d:\d\d:\d\d)\s+(-?\d+)\s+(-?\d+)\s+\d+\s+(\S+)"
            hits = re.findall(pattern, plain)
            assert len(hits) > 200, (source, len(hits))
            for label, dt, _, code in hits:
                td = datetime.strptime(label, "%Y %b %d %H:%M:%S")
                if td.year >= 1961:
                    leap = ts.tt(
                        td.year, td.month, td.day, td.hour, td.minute, td.second
                    )
                    stamp = civil(leap)
                else:
                    stamp = (td - timedelta(seconds=int(dt))).isoformat() + "Z"
                typ = {
                    "A": "Annular",
                    "T": "Total",
                    "P": "Partial",
                    "N": "Penumbral",
                    "H": "Hybrid",
                }[code[0]]
                add(events, stamp, typ + " " + kind + " eclipse", "Eclipse")


def solar_counts(events):
    cme = Counter()
    icme = Counter()
    flares = Counter()
    xray = Counter()
    for line in (RAW / "lasco.html").read_text(errors="replace").splitlines():
        if re.match(r"\d{4}/\d{2}/\d{2}", line):
            stamp = line[:10].replace("/", "-")
            date.fromisoformat(stamp)
            cme[stamp] += 1
            if line.split()[2] == "Halo":
                add(
                    events,
                    stamp + "T" + line.split()[1] + "Z",
                    "Halo CME report",
                    "Sun",
                )
    table = (RAW / "cmecatalog.txt").read_text(encoding="latin1")
    for row in re.split(r"<tr\b[^>]*>", table, flags=re.IGNORECASE):
        stamps = re.findall(r"(\d{4}/\d{1,2}/\d{1,2})\s+(\d{4})", row)
        if len(stamps) >= 3:
            t = datetime.strptime(" ".join(stamps[1]), "%Y/%m/%d %H%M")
            icme[t.date().isoformat()] += 1
            add(events, t.isoformat() + "Z", "ICME plasma onset", "Sun")
    for yr in range(1975, 2017):
        report = "goes2015fix.txt" if yr == 2015 else f"goes{yr}.txt"
        for line in (RAW / report).read_text(errors="replace").splitlines():
            if line[59:60] in ("M", "X"):
                day = (
                    datetime.strptime(f"{yr}" + line[7:11], "%Y%m%d").date().isoformat()
                )
                flares[day] += 1
                if line[59] == "X":
                    xray[day] += 1
    for day, count in xray.items():
        add(events, day, "X-class flare report", "Sun", count=count)
    print(
        "CME / ICME / M+X reports",
        [(sum(x.values()), min(x), max(x)) for x in (cme, icme, flares)],
    )
    windows = [
        (cme, min(cme), max(cme)),
        (icme, min(icme), max(icme)),
        (flares, "1975-09-01", "2016-12-31"),
    ]
    return [[x[d] if lo <= d <= hi else None for x, lo, hi in windows] for d in DAYS]


def weather(events, sky):
    gfz = {}
    kp3 = {}
    sn = {}
    for line in (RAW / "gfz.txt").read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        w = line.split()
        assert len(w) == 28
        day = "-".join(w[:3])
        assert day not in gfz
        kp = [float(z) if float(z) >= 0 else None for z in w[7:15]]
        kp3[day] = kp
        sn[day] = int(w[24]) if int(w[24]) >= 0 else None
        peak = max(kp) if None not in kp else None
        gfz[day] = [
            peak,
            int(w[23]) if int(w[23]) >= 0 else None,
            float(w[25]) if float(w[25]) >= 0 else None,
            int(w[27]),
        ]
        if peak is not None and peak >= 5:
            add(events, day, "Geomagnetic storm day", "Geomagnetic", kp=peak)
    assert all(d in gfz for d in DAYS)
    local_solar_cycles(sn)
    omni = {}
    indices = [
        (41, 99999, int),
        (25, 9999, int),
        (9, 999.9, float),
        (17, 999.9, float),
        (7, 999, int),
        (8, 999, int),
    ]
    for line in (RAW / "omnidaily.dat").read_text().splitlines():
        w = line.split()
        assert len(w) == 55
        day = (date(int(w[0]), 1, 1) + timedelta(days=int(w[1]) - 1)).isoformat()
        assert day not in omni
        omni[day] = [
            cast(float(w[k - 1])) if float(w[k - 1]) != missing else None
            for k, missing, cast in indices
        ]
    counts = solar_counts(events)
    fields = [
        "angle",
        "moonKm",
        "sunAU",
        "kp",
        "ap",
        "f107",
        "dst",
        "wind",
        "imf",
        "bz",
        "definitive",
        "imfHours",
        "windHours",
        "cme",
        "icme",
        "flaresMX",
    ]
    days = {}
    for d, row, counts_day in zip(DAYS, sky, counts, strict=True):
        vals = omni.get(d, [None] * 6)
        days[d] = row + gfz[d][:3] + vals[:4] + [gfz[d][3]] + vals[4:] + counts_day
    print(
        "Non-null",
        {
            f: sum(row[i] is not None for row in days.values())
            for i, f in enumerate(fields)
        },
    )
    return {"fields": fields, "days": days}, {"days": {d: kp3[d] for d in DAYS}}


def save(name, obj):
    (DATA / name).write_text(
        json.dumps(obj, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
        + "\n"
    )


if __name__ == "__main__":
    rows = download()
    if rows or "--cached-sky" not in sys.argv or not (RAW / "sky.json").exists():
        (RAW / "sky.json").write_text(json.dumps(ephemeris()))
    events, sky = json.loads((RAW / "sky.json").read_text())
    eclipses(events)
    daily, kp3 = weather(events, sky)
    events.sort(key=lambda e: (e["date"], e.get("utc", ""), e["name"]))
    print(Counter(e["group"] for e in events))
    save("space.json", daily)
    save("astro.json", events)
    save("kp3.json", kp3)
    write_ledger(rows)
