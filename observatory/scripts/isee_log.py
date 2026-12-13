#!/usr/bin/env python3
"""Build a 2021–26 index of ISEE ground spectrogram links, without mirroring images.

Run python isee_log.py in a scratch directory. Use --offline to re-parse cached
index HTML pages. Public links are entries in a catalogue, not guaranteed data.
"""

import argparse
import hashlib
import json
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

BASE = "https://stdb2.isee.nagoya-u.ac.jp/magne/induction/"
LINK = re.compile(
    r'href="\./(?:([A-Z]+)/)?(\d{4})/FM(\d{6})_([A-Z]+)_(spect|all_spect_log_V)\.html"',
    re.IGNORECASE,
)


def parse(text, year, family):
    sites = {}
    for code, folder, stamp, station, suffix in LINK.findall(text):
        if family == "station":
            if not code or code != station or suffix != "spect":
                raise ValueError(f"unexpected station path {station} {stamp}")
        elif code or station != "PWING" or suffix != "all_spect_log_V":
            raise ValueError(f"unexpected network path {station} {stamp}")
        date = datetime.strptime(stamp, "%y%m%d").date()
        if folder != str(year) or date.year != year:
            raise ValueError(f"wrong year for {stamp}")
        sites.setdefault(station, []).append(date.isoformat())
    if not sites or any(len(days) != len(set(days)) for days in sites.values()):
        raise ValueError(f"missing or duplicate dates in {family} {year}")
    return sites


def index(year, offline):
    records = {}
    for family, path in [
        ("station", f"spect_{year}.html"),
        ("network", f"all_html/log_V_{year}.html"),
    ]:
        url = BASE + path
        cache = Path(re.sub(r"\W+", "_", url))
        if not offline:
            data = subprocess.check_output(
                ["curl", "-fsSL", "--max-time", "30", "--retry", "2", url]
            )
            sites = parse(data.decode("ascii", "ignore"), year, family)
            cache.write_bytes(data)
        else:
            data = cache.read_bytes()
            sites = parse(data.decode("ascii", "ignore"), year, family)
        records[family] = {
            "url": url,
            "sha256": hashlib.sha256(data).hexdigest(),
            "bytes": len(data),
            "retrieved": datetime.fromtimestamp(
                cache.stat().st_mtime, UTC
            ).isoformat(),
            "sites": sites,
        }
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--output", type=Path, default=Path("isee_log.json"))
    args = parser.parse_args()
    years = range(2021, 2027)
    with ThreadPoolExecutor(3) as pool:
        data = dict(zip(years, pool.map(lambda y: index(y, args.offline), years)))
    args.output.write_text(json.dumps(data, separators=(",", ":")))
    for year, records in data.items():
        print(
            year,
            {
                k: sum(len(days) for days in r["sites"].values())
                for k, r in records.items()
            },
        )


if __name__ == "__main__":
    main()
