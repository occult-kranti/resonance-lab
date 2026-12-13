"""Conservative fixed-layout digit recognition for WERA availability calendars."""

import argparse
import calendar
import csv
import json
from pathlib import Path

import cv2
import numpy as np
from archive_validate import checked, root
from wera_calendar import files


def cells(file):
    year, month = map(int, file.stem.split("-")[1:])
    layout = calendar.Calendar(firstweekday=0).monthdayscalendar(year, month)
    frame = cv2.imread(str(file))
    if frame is None or frame.shape != (1036, 1589, 3):
        raise ValueError("Unexpected calendar geometry")
    # Guard against empty renders or changed layout with a valid image size.
    title = (frame[:100].min(2) < 30).sum()
    if not 1000 < title < 15000:
        raise ValueError("header check failed")
    for x in (20, 241, 463, 684, 906, 1127, 1349, 1569):
        if (frame[270:990, x - 2 : x + 3].min((1, 2)) < 110).mean() < 0.95:
            raise ValueError("calendar grid check failed")
    # y=1016 at base, horizontal heading uses .8 of one row.
    height = 997 / (len(layout) + 1.25)
    for i, week in enumerate(layout):
        for j, day in enumerate(week):
            if not day:
                continue
            x = round(20 + 1549 * (j + 0.5) / 7)
            y = round(1016 - height * (len(layout) - i - 0.38))
            crop = frame[y - 21 : y + 21, x - 50 : x + 50]
            if crop.min() == 255:
                yield day, None
                continue
            low = int(crop.min())
            binary = (crop.min(axis=2) > (255 + low) / 2).astype(np.uint8)
            k, label, stats, _ = cv2.connectedComponentsWithStats(binary)
            digits = []
            for ii in sorted(range(1, k), key=lambda ii: stats[ii, 0]):
                left, top, w, h, n = stats[ii]
                if h >= 25 and h <= 32 and w >= 13 and w <= 25 and n > 100:
                    mask = (label[top : top + h, left : left + w] == ii).astype(
                        np.float32
                    )
                    digits.append(cv2.resize(mask, (20, 30)))
            yield day, digits


def prototypes(cache):
    # Manually transcribed source cells, stored as references only.
    anchors = {
        "ela7-2004-12": {10: "125"},
        "ela7-2006-01": {22: "576"},
        "ela7-2005-03": {1: "288", 17: "148"},
        "ela7-2004-10": {27: "94", 28: "214"},
        "ela7-2005-01": {1: "288", 8: "123", 18: "279", 29: "106"},
    }
    masks = {}
    for key, days in anchors.items():
        rows = dict(cells(checked(cache, key + ".png")))
        for day, value in days.items():
            for digit, mask in zip(value, rows[day], strict=True):
                masks.setdefault(digit, []).append(mask)
    return list(masks), [np.stack(v) for v in masks.values()]


def decode(digits, ref):
    if digits is None:
        return "blank"
    if not digits:
        return "unread"
    text = ""
    labels, masks = ref
    for digit in digits:
        errors = np.array(
            [np.abs(digit - bank).mean(axis=(1, 2)).min() for bank in masks]
        )
        if errors.min() > 0.095 or np.partition(errors, 1)[1] - errors.min() < 0.045:
            return "unread"
        text += labels[np.argmin(errors)]
    return int(text) if 0 < int(text) <= 999 else "unread"


def summarize(cache, out):
    out.mkdir(parents=True, exist_ok=True)
    try:
        ref = prototypes(cache)
    except FileNotFoundError:
        ref = None
    totals = []
    for key, url in files(cache):
        row = {
            "series": key.split("-")[0],
            "month": key[-11:-4],
            "url": url,
            "status": "indexed only",
        }
        if (cache / (key + ".meta")).exists() and not (cache / key).exists():
            row["status"] = "image unavailable"
            meta = json.loads((cache / (key + ".meta")).read_text())
            row.update(
                {
                    k: meta.get(k)
                    for k in ["response", "bytes", "retrieved_utc", "sha256"]
                }
            )
        if (cache / key).exists():
            meta = json.loads((cache / (key + ".meta")).read_text())
            row.update({k: meta[k] for k in ["bytes", "retrieved_utc", "sha256"]})
            try:
                if ref is None:
                    raise ValueError("digit anchors unavailable")
                readings = [decode(d, ref) for _, d in cells(checked(cache, key))]
            except ValueError as exc:
                row["status"] = str(exc)
            else:
                numbers = [d for d in readings if isinstance(d, int)]
                row.update(
                    status="screened",
                    days=len(readings),
                    blank=readings.count("blank"),
                    unresolved=readings.count("unread"),
                    numeric=len(numbers),
                    below288=sum(n < 288 for n in numbers),
                    equal288=numbers.count(288),
                    above288=sum(n > 288 for n in numbers),
                )
        totals.append(row)
    with (out / "wera-index.csv").open("w", newline="") as stream:
        w = csv.DictWriter(
            stream, fieldnames=list(dict.fromkeys(k for row in totals for k in row))
        )
        w.writeheader()
        w.writerows(totals)
    info = {
        "indexed": len(totals),
        "screened": sum(t["status"] == "screened" for t in totals),
    }
    for field in [
        "days",
        "blank",
        "unresolved",
        "numeric",
        "below288",
        "equal288",
        "above288",
    ]:
        info[field] = sum(t.get(field, 0) for t in totals)
    assert info["days"] == info["blank"] + info["unresolved"] + info["numeric"]
    print(info)
    return info


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cache", type=Path)
    p.add_argument("--out", type=Path, default=root / "data")
    args = p.parse_args()
    summarize(args.cache, args.out)
