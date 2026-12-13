"""Collect *links only* to SGO archived wide-band total-power plots.

Usage: python scripts/sgo_index.py ../raw/nordic --out data/sgo-index.json
Run with --refresh to recheck directories. No source image is published.
"""

import argparse
import hashlib
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime
from pathlib import Path

import requests

BASE = "https://www.sgo.fi/"
STATIONS = {
    "kil": {"name": "Kilpisjärvi", "country": "Finland", "lat": 69.05, "lon": 20.79},
    "abi": {"name": "Abisko", "country": "Sweden", "lat": 68.40, "lon": 18.90},
}
PATTERN = (
    BASE + "pub_pul/pul_plots/pul250_{id}/pul250_{id}_{yyyy}/"
    "pul250_{id}_{yyyymm}_jpg/{id}_pul_tot_{yyyymmdd}_10.jpg"
)


def url(site, day):
    return PATTERN.format(id=site, yyyy=day[:4], yyyymm=day[:6], yyyymmdd=day)


def get(root, key, source, refresh):
    path = root / key
    meta = path.with_suffix(path.suffix + ".json")
    if not refresh and path.is_file() and meta.is_file():
        entry = json.loads(meta.read_text())
        assert entry["url"] == source
        payload = path.read_bytes()
        assert hashlib.sha256(payload).hexdigest() == entry["sha256"]
        return payload, entry
    time.sleep(0.15)
    r = requests.get(source, timeout=25)
    if r.status_code not in [200, 404]:
        r.raise_for_status()
    payload = r.content
    entry = {
        "url": source,
        "status": r.status_code,
        "retrieved": datetime.now(UTC).isoformat(timespec="seconds"),
        "bytes": len(payload),
        "sha256": hashlib.sha256(payload).hexdigest(),
    }
    path.write_bytes(payload)
    meta.write_text(json.dumps(entry))
    return payload, entry


def build(root, out, refresh):
    root.mkdir(parents=True, exist_ok=True)
    result = {
        "pattern": PATTERN,
        "stations": {},
        "sources": [],
        "product": "SGO 250 Hz search coil XY · wide-band total power · UT",
        "rights": "SGO licence. External links only. Contact the observer before publication, including derived work.",
        "scope": "Monthly directory listings. A file name is not proof of signal quality or continuous instrument operation.",
    }
    for name in [
        "licence",
        "Pulsation/pulArchive",
        "Pulsation/pulDescr",
        "Pulsation/pulDataFormat",
    ]:
        _, entry = get(
            root, name.split("/")[-1] + ".html", BASE + "Data/" + name + ".php", refresh
        )
        result["sources"].append(entry)
    today = datetime.now(UTC).date()

    def station(site):
        ledger = []
        days = []
        samples = []
        for year in range(2021, today.year + 1):
            listed = []
            for month in range(1, 13):
                if date(year, month, 1) > today:
                    break
                ym = f"{year}{month:02}"
                src = url(site, ym + "01").rsplit("/", 1)[0] + "/"
                payload, entry = get(root, site + ym + ".html", src, refresh)
                found = re.findall(
                    r'href="' + site + r"_pul_tot_(" + ym + r'\d{2})_10\.jpg"',
                    payload.decode(errors="replace"),
                )
                assert len(set(found)) == len(found)
                assert entry["status"] != 200 or b"Index of" in payload
                item = [
                    date.fromisoformat(d).isoformat()
                    for d in found
                    if date.fromisoformat(d) <= today
                ]
                listed.extend(item)
                ledger.append({**entry, "count": len(item)})
            if listed:
                # Sample mid-year for complete years and the most recent listed day this year.
                pick = listed[len(listed) // 2] if year != today.year else listed[-1]
                label = pick.replace("-", "")
                data, header = get(
                    root, site + label + ".jpg", url(site, label), refresh
                )
                assert (
                    header["status"] == 200
                    and data.startswith(b"\xff\xd8")
                    and data.endswith(b"\xff\xd9")
                )
                samples.append({**header, "date": pick})
            print(site, year, len(listed), flush=True)
            days.extend(listed)
        assert len(set(days)) == len(days)
        return {
            **STATIONS[site],
            "dates": sorted(days),
            "directories": ledger,
            "samples": samples,
        }

    with ThreadPoolExecutor(2) as pool:
        result["stations"] = dict(zip(STATIONS, pool.map(station, STATIONS)))
    out.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--out", type=Path, default=Path("data/sgo-index.json"))
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()
    build(args.root, args.out, args.refresh)
