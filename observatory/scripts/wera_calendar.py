"""Read public WERA monthly image indices. Cache separately from web content."""

import argparse
import datetime as dt
import json
import re
import time
from hashlib import sha256
from pathlib import Path

import requests


def files(cache):
    for channel in ["7", "10", "11"]:
        key = "ela" + channel
        url = f"https://www.oa.uj.edu.pl/elf/index/data/dat_Ela{channel}/"
        items = re.findall(r'"src": "(\d{4}-\d{2}\.png)"', (cache / key).read_text())
        for item in items:
            yield key + "-" + item, url + item


def fetch(cache):
    with requests.Session() as client:
        for key, url in files(cache):
            dest = cache / key
            if dest.exists():
                continue
            time.sleep(0.65)
            try:
                response = client.get(url, timeout=20)
            except requests.RequestException as exc:
                print(key, exc, flush=True)
                continue
            payload = response.content
            meta = {
                "url": url,
                "retrieved_utc": dt.datetime.now(dt.UTC).isoformat(),
                "response": f"{response.url} {response.status_code} {len(payload)}",
                "bytes": len(payload),
                "sha256": sha256(payload).hexdigest(),
            }
            (cache / (key + ".meta")).write_text(json.dumps(meta))
            if response.ok and payload.startswith(b"\x89PNG"):
                dest.write_bytes(payload)
            print(key, response.status_code, flush=True)
            if response.status_code in [403, 429, 503]:
                return


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cache", type=Path)
    fetch(p.parse_args().cache)
