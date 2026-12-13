"""Download fixed 00 UT Fort Churchill hourly file prefixes for dated PSD estimates.

Use the CARISMA science data repository directly. No directory indexing or
web spider. Record every request and never synthesize a missing hour.
"""

import argparse
import bz2
import datetime as dt
import hashlib
import json
import time
from pathlib import Path

import requests

BASE = "https://data.carisma.ca/ICM/100Hz/"


def acquire(folder, day, length=100000):
    stem = day.strftime("%Y%m%d")
    record = folder / (stem + ".json")
    file = folder / (stem + ".bz2")
    if (
        record.exists()
        and file.exists()
        and file.stat().st_size >= length
        and hashlib.sha256(file.read_bytes()).hexdigest()
        == json.loads(record.read_text()).get("sha256")
    ):
        return
    url = BASE + day.strftime("%Y/%m/%d/") + stem + "FCHU00.ICM100.bz2"
    item = {
        "date": str(day),
        "url": url,
        "retrieved": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
    }
    try:
        r = requests.get(url, headers={"Range": f"bytes=0-{length - 1}"}, timeout=40)
        item.update(
            status=r.status_code,
            contentRange=r.headers.get("Content-Range"),
            bytes=len(r.content),
            sha256=hashlib.sha256(r.content).hexdigest(),
        )
        if (
            r.status_code == 200
            or (
                r.status_code == 206
                and r.headers.get("Content-Range", "").startswith("bytes 0-")
            )
        ) and r.content[:3] == b"BZh":
            if length == 100000 and not bz2.BZ2Decompressor().decompress(r.content):
                time.sleep(15)
                return acquire(folder, day, 160000)
            temp = file.with_suffix(".part")
            temp.write_bytes(r.content)
            temp.replace(file)
        elif r.status_code in (429, 403, 401, 503):
            record.write_text(json.dumps(item) + "\n")
            raise RuntimeError(
                f"Service paused or refused access (HTTP {r.status_code}), stopping."
            )
        elif r.status_code != 404:
            print(stem, r.status_code, r.headers.get("Content-Type"), flush=True)
    except requests.RequestException as e:
        item.update(status="unavailable", error=type(e).__name__)
    record.write_text(json.dumps(item) + "\n")
    return True


def run(folder, start, stop, monthly=False):
    if stop < start or stop > dt.datetime.now(dt.UTC).date():
        raise ValueError("Invalid daily range")
    folder.mkdir(parents=True, exist_ok=True)
    days = [start + dt.timedelta(i) for i in range((stop - start).days + 1)]
    if monthly:
        days = sorted([d for d in days if d.day == 1], key=lambda d: (d.month, d.year))
    for day in days:
        if acquire(folder, day):
            print(day, flush=True)
            time.sleep(13)


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("folder", type=Path)
    a.add_argument("start", type=dt.date.fromisoformat)
    a.add_argument("stop", type=dt.date.fromisoformat)
    a.add_argument(
        "--monthly", action="store_true", help="sample the first of each month"
    )
    args = a.parse_args()
    run(args.folder, args.start, args.stop, args.monthly)
