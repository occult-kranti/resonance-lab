"""Refresh archive evidence locally. No publication of raw images or data.

Run from observatory. Use --source-refresh for live snapshots in a new cache.
"""

import argparse
import datetime as dt
import hashlib
import json
import time
from pathlib import Path
from urllib.parse import urlsplit

import requests

root = Path(__file__).resolve().parents[1]
catalogue = root / "data" / "archive-discovery.json"


def download(key, url, cache):
    out = cache / key
    if out.exists():
        return 200
    time.sleep(10 if key.startswith("replay-") else 1.2)
    try:
        r = requests.get(url, timeout=(10, 45))
    except requests.RequestException as exc:
        print(key, exc)
        (cache / (key + ".meta")).write_text(
            json.dumps({"url": url, "error": str(exc)})
        )
        return 0
    fields = {
        "url": url,
        "response": f"{r.url} {r.status_code} {len(r.content)}",
        "sha256": hashlib.sha256(r.content).hexdigest(),
        "retrieved_utc": dt.datetime.now(dt.UTC).isoformat(),
        "mime": r.headers.get("Content-Type"),
        "last_modified": r.headers.get("Last-Modified"),
        "bytes": len(r.content),
    }
    (cache / (key + ".meta")).write_text(json.dumps(fields))
    if r.ok:
        out.write_bytes(r.content)
    print(key, r.status_code, len(r.content), flush=True)
    return r.status_code


def historical(cache, limit):
    """Interleave years and types, starting with spectrograms. CDX is a per-day index."""
    queue = {}
    seen = set()
    for key in ["ia", "iasrf", "iasra", "iasrq"]:
        if not (cache / key).exists():
            continue
        for _, stamp, url, mime, status, digest, size in json.loads(
            (cache / key).read_text()
        )[1:]:
            if mime != "image/jpeg" or status != "200" or digest in seen:
                continue
            seen.add(digest)
            queue.setdefault((key, stamp[:4]), []).append((stamp, url))
    for n in range(limit):
        if not queue:
            break
        k = next(iter(queue))
        group = queue.pop(k)
        stamp, url = group.pop(len(group) // 2)
        if group:
            queue[k] = group
        code = download(
            "replay-" + k[0] + "-" + stamp,
            f"https://web.archive.org/web/{stamp}id_/{url}",
            cache,
        )
        if code in [403, 429, 503]:
            break


def ancillary(cache):
    for year in range(2008, dt.date.today().year + 1):
        a, b = [
            int(dt.datetime(y, 1, 1, tzinfo=dt.UTC).timestamp())
            for y in [year, year + 1]
        ]
        url = f"https://nocc.heartmath.org/power_levels/public/charts/power_levels.php?start={a}&end={b}"
        if download("gci" + str(year), url, cache) in [403, 429, 503]:
            break


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cache", type=Path)
    p.add_argument("--source-refresh", action="store_true")
    p.add_argument("--gci", action="store_true")
    p.add_argument("--replay", type=int, default=0)
    args = p.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    deferred_hosts = set()
    if args.source_refresh:
        for name, d in json.loads(catalogue.read_text()).items():
            if name.startswith(("gci20", "replay-", "narrow-")) or name in {
                "gh",
                "greek",
                "greektime",
                "greekfreq",
                "greekdoc",
                "greekcode",
                "gran",
                "hmgit",
                "hmscript",
                "wera",
                "tsu",
            }:
                continue
            host = urlsplit(d["url"]).hostname
            if host in deferred_hosts:
                continue
            if download(name, d["url"], args.cache) in [403, 429, 503]:
                deferred_hosts.add(host)
    if args.gci and "nocc.heartmath.org" not in deferred_hosts:
        ancillary(args.cache)
    if "web.archive.org" not in deferred_hosts:
        historical(args.cache, args.replay)
