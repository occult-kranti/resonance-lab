#!/usr/bin/env python3
"""Reduce the first 180 seconds of local CARISMA 00 UT FCHU 100 Hz data to two spectra.

Usage: python fchu_daily.py INPUT_DIRECTORY OUTPUT_DIRECTORY --jobs 4
All inputs must be named YYYYMMDD.bz2. No network requests are made.
"""

from __future__ import annotations

import argparse
import bz2
import json
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from functools import lru_cache
from hashlib import sha256
from pathlib import Path

import numpy as np
from scipy.signal import periodogram

VERSION = 3
FS = 100
DURATION = 180  # seconds from 00:00:00 UTC
PREFIX = 100_000  # compressed bytes, HTTP Range: bytes=0-99999
SAMPLES = DURATION * FS
SEGMENT = 20 * FS
STRIDE = SEGMENT // 2
# One fixed-width row, including the final newline.
RECORD = np.dtype(
    [
        ("t", "S10"),
        ("H", "S13"),
        ("D", "S13"),
        ("space", "S1"),
        ("flag", "S1"),
        ("newline", "S1"),
    ]
)


def _date(stem):
    if not re.fullmatch(r"[0-9]{8}", stem):
        raise ValueError("expected YYYYMMDD.bz2")
    return datetime.strptime(stem, "%Y%m%d").date().isoformat()


def source_url(stem):
    return (
        f"https://data.carisma.ca/ICM/100Hz/{stem[:4]}/{stem[4:6]}/"
        f"{stem[6:8]}/{stem}FCHU00.ICM100.bz2"
    )


@lru_cache(maxsize=1)
def _time_grid():
    """Canonical ASCII labels allow exact checks without floating-point error."""
    b = b"".join(
        b"00%02d%02d.%02d0" % (minute, second, tick)
        for minute in range(DURATION // 60)
        for second in range(60)
        for tick in range(FS)
    )
    return np.frombuffer(b, dtype="S10")


def _rows(body):
    if b"\r" in body:
        body = body.replace(b"\r\n", b"\n")
    # The available BZ2 block can end mid-row after the requested interval.
    length = RECORD.itemsize * SAMPLES
    if len(body) < length:
        raise ValueError(f"expected at least {SAMPLES} complete 100 Hz data records")
    a = np.frombuffer(body, RECORD, count=SAMPLES)
    if not np.all(a["newline"] == b"\n") or not np.all(a["space"] == b" "):
        raise ValueError("malformed CARISMA record")
    if not np.array_equal(_time_grid(), a["t"]):
        raise ValueError(
            "expected strictly consecutive timestamps from 000000.000 to 000259.990"
        )
    flags, counts = np.unique(a["flag"], return_counts=True)
    info = {x.decode("ascii"): int(n) for x, n in zip(flags, counts)}
    if set(info) - set("0123456789XGP"):
        raise ValueError(f"unknown CARISMA clock flag in {list(info)}")
    values = {}
    for channel in ("H", "D"):
        x = a[channel].astype(np.float64)
        # Reject fill codes and nonfinite values before computing periodograms.
        x[(np.abs(x) >= 9999999) | ~np.isfinite(x)] = np.nan
        values[channel] = x
    return values, len(a), info


def _decibels(power):
    """Convert density to JSON-compatible levels without inventing a floor."""
    valid = np.isfinite(power) & (power > 0)
    db = np.full(power.shape, np.nan)
    np.log10(power, out=db, where=valid)
    result = np.round(db * 10, 2).astype(object)
    result[~valid] = None
    return result.tolist()


def _spectrum(x):
    """Return median Welch levels, usable count and unpooled time columns."""
    windows = np.lib.stride_tricks.sliding_window_view(x, SEGMENT)[::STRIDE]
    keep = np.all(np.isfinite(windows), axis=1)
    timeline = np.full((120, len(windows)), np.nan)
    n = int(keep.sum())
    if n == 0:
        return [None] * 120, 0, _decibels(timeline)
    _, spectra = periodogram(
        windows[keep],
        fs=FS,
        window="hann",
        detrend="constant",
        scaling="density",
        return_onesided=True,
        axis=-1,
    )
    # Assign each intact periodogram to its original time column, including
    # gaps. Five 0.05 Hz ordinates form each half-open 0.25 Hz band.
    timeline[:, keep] = spectra[:, :600].reshape(n, 120, 5).mean(axis=2).T
    # Finite-sample median correction used by scipy.signal.welch (Allen et al.).
    even = 2.0 * np.arange(1, (n - 1) // 2 + 1)
    bias = 1.0 + np.sum(1.0 / (even + 1) - 1.0 / even)
    density = np.median(spectra[:, :600], axis=0) / bias
    bins = density.reshape(120, 5).mean(axis=1)
    return _decibels(bins), n, _decibels(timeline)


def _reduce(stem, raw, digest):
    day = _date(stem)
    header, _, body = bz2.BZ2Decompressor().decompress(raw).partition(b"\n")
    h = header.decode("ascii").split()
    if (
        len(h) != 9
        or h[:3] != ["#", "FCHU", stem]
        or h[-2:] != ["pT", "100Hz"]
        or not re.fullmatch("H[0-9]+", h[5])
        or not re.fullmatch("D[0-9]+", h[6])
    ):
        raise ValueError("expected FCHU date-matched H/D pT 100Hz header")
    lat, lon = float(h[3]), float(h[4])
    if not (abs(lat - 58.763) <= 0.1 and abs((lon - 265.920 + 180) % 360 - 180) <= 0.1):
        raise ValueError("coordinates inconsistent with Fort Churchill")
    values, rows, flags = _rows(body)
    result = {
        "version": VERSION,
        "date": day,
        "start": "00:00:00Z",
        "duration": DURATION,
        "station": "FCHU",
        "latitude": lat,
        "longitude": lon,
        "coils": {"H": h[5], "D": h[6]},
        "rows": rows,
        "flags": flags,
        "valid": {},
        "windows": {},
        "url": source_url(stem),
        "sha256": digest,
        "bytes": len(raw),
    }
    for channel, x in values.items():
        result["valid"][channel] = int(np.isfinite(x).sum())
        result[channel], result["windows"][channel], result[channel + "map"] = (
            _spectrum(x)
        )
    return result


def _read_prefix(path):
    with path.open("rb") as stream:
        raw = stream.read(PREFIX)
        if len(raw) == PREFIX and not bz2.BZ2Decompressor().decompress(raw):
            raw += stream.read(60000)
        return raw


def process(path):
    """Return a JSON-serializable summary of a single YYYYMMDD.bz2."""
    path = Path(path)
    raw = _read_prefix(path)
    return _reduce(path.stem, raw, sha256(raw).hexdigest())


def _save(job):
    src, out, force = job
    dest = out / (src.stem + ".json")
    try:
        raw = _read_prefix(src)
        digest = sha256(raw).hexdigest()
        if dest.exists() and not force:
            try:
                cached = json.loads(dest.read_text())
                if (
                    cached.get("version") == VERSION
                    and cached.get("sha256") == digest
                    and cached.get("date") == _date(src.stem)
                    and all(
                        len(cached.get(ch, [])) == 120
                        for ch in ("H", "D", "Hmap", "Dmap")
                    )
                    and all(
                        len(row) == 17 for ch in ("Hmap", "Dmap") for row in cached[ch]
                    )
                ):
                    return "cached", ""
            except (json.JSONDecodeError, AttributeError, TypeError):
                pass
        data = _reduce(src.stem, raw, digest)
        tmp = dest.with_suffix(f".{os.getpid()}.tmp")
        tmp.write_text(json.dumps(data, separators=(",", ":"), allow_nan=False) + "\n")
        tmp.replace(dest)
        return "processed", ""
    except (OSError, ValueError, TypeError, EOFError) as e:
        return "failed", f"{src}: {type(e).__name__}: {e}"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "input", type=Path, help="directory of YYYYMMDD.bz2 or one file"
    )
    parser.add_argument("output", type=Path, help="directory for YYYYMMDD.json")
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)
    if args.jobs < 1:
        parser.error("--jobs must be at least 1")
    files = (
        [args.input]
        if args.input.is_file()
        else sorted(p for p in args.input.glob("????????.bz2") if p.stem.isdigit())
    )
    if not files:
        parser.error("no YYYYMMDD.bz2 inputs found")
    args.output.mkdir(parents=True, exist_ok=True)
    tasks = [(p, args.output, args.force) for p in files]
    tally = {"processed": 0, "cached": 0, "failed": 0}
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for status, error in pool.map(_save, tasks):
            tally[status] += 1
            if error:
                print(error, file=sys.stderr, flush=True)
    print(json.dumps(tally), flush=True)
    return int(tally["failed"] != 0)


if __name__ == "__main__":
    raise SystemExit(main())
