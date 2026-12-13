"""Validate Tomsk, HeartMath and Hylaty cache. Publish metadata, never restricted archive content."""

import argparse
import csv
import datetime as dt
import hashlib
import itertools
import json
import re
from pathlib import Path

import numpy as np
from tomsk_images import process

root = Path(__file__).resolve().parents[1]


def checked(cache, name):
    payload = (cache / name).read_bytes()
    desc = json.loads((cache / (name + ".meta")).read_text())
    if hashlib.sha256(payload).hexdigest() != desc["sha256"]:
        raise ValueError(f"{name} checksum mismatch")
    return cache / name


def afq(cache):
    lines = checked(cache, "afq").read_text().splitlines()
    columns = lines[0].split()[2:]
    if columns != [f"{key}{mode}" for mode in range(1, 5) for key in "AFQ"]:
        raise ValueError("unexpected AFQ schema")
    times = [dt.datetime.fromisoformat(line[:16]) for line in lines[1:]]
    if not all((t - s).total_seconds() == 180 for s, t in itertools.pairwise(times)):
        raise ValueError("AFQ grid changed, review intervals")
    values = np.loadtxt(cache / "afq", skiprows=1, usecols=range(2, 14))
    if len(values) != len(times) or not (
        np.isfinite(values).all() and np.all(values > 0)
    ):
        raise ValueError("AFQ values need review")
    if np.any(np.diff(values[:, 1::3], axis=1) <= 0):
        raise ValueError("unordered AFQ frequencies")
    return times, values


def wera(cache, key):
    data = np.loadtxt(checked(cache, key))
    if data.shape[1] != 3 or not np.array_equal(
        data[:, 0], np.arange(1, len(data) + 1)
    ):
        raise ValueError(f"non-consecutive sample numbers in {key}")
    if not (
        (data[:, 1:] == data[:, 1:].astype(np.uint16)).all()
        and np.std(data[:, 1:], axis=0).min() > 0
    ):
        raise ValueError("invalid 16-bit field")
    return data[:, 1:]


def stamp(ms):
    return (
        dt.datetime.fromtimestamp(int(ms) / 1000, dt.UTC)
        .isoformat()
        .replace("+00:00", "Z")
    )


def heartmath(cache):
    arrays = []
    empty = []
    for path in sorted(cache.glob("gci20??")):
        rows = json.loads(checked(cache, path.name).read_text())
        if rows == [[0]]:
            empty.append(path.name)
            continue
        a = np.array(rows)
        if (
            a.ndim != 2
            or a.shape[1] != 7
            or not np.isfinite(a).all()
            or not (a[:, 0] % 3600000 == 0).all()
        ):
            raise ValueError("GCI schema or timing unknown")
        arrays.append(a)
    rows = np.vstack(arrays)
    unique = np.unique(rows, axis=0)
    t = unique[:, 0]
    if min(np.diff(t)) <= 0:
        raise ValueError("conflicting GCI values")
    gaps = []
    for p in np.flatnonzero(np.diff(t) > 3600000):
        start, end = t[p] + 3600000, t[p + 1]
        hours = int((end - start) / 3600000)
        gaps.append(
            {
                "id": "GCI-feed-" + stamp(start)[:13],
                "start_utc": stamp(start),
                "end_utc": stamp(end),
                "seconds": hours * 3600,
                "minutes": hours * 60,
                "hours": hours,
                "days": hours / 24,
                "previous_row": stamp(t[p]),
                "next_row": stamp(end),
                "channels": "all six",
                "status": "GCI feed missing rows, inferred hourly cadence",
                "confidence": "high for feed only",
                "evidence": [
                    f"gci{year}"
                    for year in range(int(stamp(t[p])[:4]), int(stamp(end)[:4]) + 1)
                ],
                "possible_causes": "export, processing or monitoring coverage unknown",
            }
        )
    return {
        "first_utc": stamp(t[0]),
        "last_utc": stamp(t[-1]),
        "rows": len(t),
        "duplicates": len(rows) - len(t),
        "empty_requests": empty,
        "zeroes_per_channel": (unique[:, 1:] == 0).sum(0).tolist(),
        "gaps": gaps,
        "missing_hours": sum(g["hours"] for g in gaps),
    }


def catalogue(cache):
    d = {}
    for source in sorted(cache.glob("*.meta")):
        key = source.stem
        if re.match(r"ela\d+-", key):
            continue
        item = json.loads(source.read_text())
        if (cache / key).exists():
            item["bytes"] = checked(cache, key).stat().st_size
        item.setdefault(
            "retrieved_utc",
            dt.datetime.fromtimestamp(source.stat().st_mtime, dt.UTC).isoformat(),
        )
        item["rights"] = "Redistribution not verified, metadata only"
        if any(
            host in item["url"]
            for host in ["sos70.ru", "sosrff.tsu.ru", "www.oa.uj.edu.pl"]
        ):
            item["rights"] = "All rights reserved at source, metadata only"
        if key.startswith("greek"):
            item["rights"] = (
                "Repository MIT, original data ownership not independently confirmed"
            )
        d[key] = item
    return d


def review(cache, out):
    out.mkdir(parents=True, exist_ok=True)
    times, values = afq(cache)
    samples = {key: len(wera(cache, key)) for key in ("elf60", "elf300")}
    summary = {
        "afq": {
            "start": times[0].isoformat(),
            "last": times[-1].isoformat(),
            "rows": len(times),
            "interval_seconds": 180,
            "fields": int(values.size),
            "full_day_slots": 480,
            "time_zone": "unresolved",
            "status": "truncated example",
        },
        "hylaty": {
            "start_utc": "2014-07-10T14:00:00Z",
            "end_utc": "2014-07-10T14:05:00Z",
            "rows": samples,
            "sample_hz": {k: n / 300 for k, n in samples.items()},
            "status": "two receivers at one site, ADC counts",
        },
        "gci": heartmath(cache),
        "tomsk_images": process(cache),
    }
    (out / "archive-checks.json").write_text(
        json.dumps(summary, indent=2, allow_nan=False) + "\n"
    )
    (out / "archive-discovery.json").write_text(
        json.dumps(catalogue(cache), indent=2, allow_nan=False) + "\n"
    )
    with (out / "tomsk-index.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "series",
                "wayback_capture_utc",
                "source",
                "mime",
                "http",
                "cdx_digest",
                "cdx_length",
                "replay_url",
            ]
        )
        for key in ("ia", "iasra", "iasrf", "iasrq"):
            for _, s, url, mime, http, digest, size in json.loads(
                checked(cache, key).read_text()
            )[1:]:
                w.writerow(
                    [
                        key[2:] or "shm",
                        s,
                        url,
                        mime,
                        http,
                        digest,
                        size,
                        f"https://web.archive.org/web/{s}id_/{url}",
                    ]
                )
    print(
        samples,
        len(times),
        summary["gci"]["rows"],
        summary["gci"]["missing_hours"],
        len(summary["gci"]["gaps"]),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("--out", type=Path, default=root / "data")
    args = parser.parse_args()
    review(args.cache, args.out)
