"""Profile-aware Tomsk chart QA. Emits flags for human interpretation, never reconstructed field values."""

import datetime as dt
import difflib
import hashlib
import itertools
import re
import subprocess
from zoneinfo import ZoneInfo

import cv2
import numpy as np


def ocr(crop):
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    gray = cv2.resize(gray, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)
    return (
        subprocess.run(
            [
                "tesseract",
                "stdin",
                "stdout",
                "--psm",
                "6",
                "-c",
                "tessedit_char_whitelist=0123456789.",
            ],
            input=cv2.imencode(".png", 255 - gray)[1].tobytes(),
            capture_output=True,
            check=True,
        )
        .stdout.decode()
        .strip()
    )


def geometry(img):
    if img is None or img.shape != (460, 1540, 3):
        return None
    white = img.min(2) >= 180
    edges = np.flatnonzero(white.mean(1) > 0.8)
    sides = np.flatnonzero(white[100:425].mean(0) > 0.92)
    if not (29 in edges and 430 in edges and 59 in sides and 1501 in sides):
        return None
    return [60, 30, 1500, 430]  # 3 days, 20 px/hour, 10 px/Hz


def date_check(labels):
    try:
        dates = [dt.datetime.strptime(x, "%d.%m.%Y") for x in labels.split()]
    except ValueError:
        return None
    if len(dates) != 3 or any((b - a).days != 1 for a, b in itertools.pairwise(dates)):
        return None
    return dates[0]


def regions(crop):
    # Exclude margins with logo and watermark. Check uniform black independently
    # from low energy. One-column compression artifacts remain unclassified.
    inner = crop[75:350].astype(float)
    grayish = inner.min(2)
    maximum = inner.max(2)
    black = np.percentile(maximum, 98, axis=0) < 13
    flat = np.std(inner, axis=(0, 2)) < 2
    whiteout = (grayish > 235).mean(0) > 0.5
    clipped = (maximum >= 254).mean(0) > 0.75
    flags = np.select([black, whiteout, flat, clipped], [1, 3, 2, 4], 0)
    cuts = np.r_[0, np.flatnonzero(np.diff(flags)) + 1, len(flags)]
    for a, b in itertools.pairwise(cuts):
        if b - a < 2 or not flags[a]:
            continue
        state = (
            "",
            "interior black candidate",
            "uniform region",
            "whiteout candidate",
            "color channel clipping candidate",
        )[flags[a]]
        if flags[a] == 1 and b == len(flags):
            state = "blank frame" if not a else "trailing blank, possibly future"
        elif flags[a] == 1 and not a:
            state = "leading blank, boundary truncated"
        yield {"x": [int(a), int(b)], "flag": state}


def scan(path, seen):
    payload = path.read_bytes()
    sha = hashlib.sha256(payload).hexdigest()
    item = {"key": path.name, "sha256": sha}
    if sha in seen:
        return {**item, "duplicate_of": seen[sha]["key"]}
    seen[sha] = item
    img = cv2.imdecode(np.frombuffer(payload, np.uint8), cv2.IMREAD_COLOR)
    rect = geometry(img)
    if not rect:
        item["status"] = (
            "image-rendering failure" if img is None else "unrecognized layout"
        )
        return item
    item["box_xyxy"] = rect
    dates = ocr(img[:22, 60:1500])
    start = date_check(dates)
    ticks = ocr(img[28:441, :47]).split()
    hours = re.sub(r"\D", "", ocr(img[433:454, 47:1516]))
    expected = "".join(map(str, range(24))) * 3 + "24"
    score = difflib.SequenceMatcher(None, expected, hours).ratio()
    scale = img[119:418, 1514:1526].mean(1)
    color = bool(np.ptp(scale, 0).min() > 180)
    item.update(
        date_ocr=dates,
        frequency_ticks=ticks,
        hour_similarity=round(score, 3),
        colorbar="relative only" if color else "not detected",
        flags=list(regions(img[30:430, 60:1500])),
        edge_precision_minutes="nominal 3 per pixel, plus unknown chart processing error",
    )
    if ticks != [f"{x}.0" for x in range(0, 41, 4)] or score < 0.9 or not start:
        item["status"] = "manual axis review needed"
        return item
    finish = start + dt.timedelta(days=3)
    zone = ZoneInfo("Asia/Tomsk")
    offsets = [
        int(
            (start + dt.timedelta(hours=h))
            .replace(tzinfo=zone)
            .utcoffset()
            .total_seconds()
            / 60
        )
        for h in range(73)
    ]
    span = [start.isoformat(), finish.isoformat()]
    item.update(
        status="axis checks passed",
        station_wall_time_candidate=span,
        zone_assumption="Asia/Tomsk, clock convention unverified",
        zone_offsets_minutes=sorted(set(offsets)),
        overlaps=[
            s["key"]
            for s in seen.values()
            if "station_wall_time_candidate" in s
            and s["station_wall_time_candidate"][0] < span[1]
            and span[0] < s["station_wall_time_candidate"][1]
        ],
    )
    if len(set(offsets)) > 1:
        item["status"] = "clock change, manual time review"
    elif len(set(offsets)) == 1:
        for flag in item["flags"]:
            # Wall clock candidates only. No UTC assignment for historical charts.
            flag["wall_time_candidate"] = [
                (start + dt.timedelta(minutes=x * 3)).isoformat() for x in flag["x"]
            ]
    return item


def process(cache):
    seen = {}
    return [
        scan(path, seen)
        for path in sorted(cache.iterdir())
        if re.fullmatch(r"(s?shm|sample2?|replay-ia-[0-9]+)", path.name)
    ]
