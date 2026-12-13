"""Add newly released station data and listings without overwriting missing days.

Run from observatory/ with a scratch directory outside the publication.
Regenerate only affected years, keeping older reviewed products unchanged.
"""

import argparse
import hashlib
import json
import re
import time
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import requests

if __package__:
    from . import fchu_daily, fchu_fetch, isee_log, recent_data, sgo_index, year_charts
else:
    import fchu_daily
    import fchu_fetch
    import isee_log
    import recent_data
    import sgo_index
    import year_charts

ROOT = recent_data.RECENT
BGS = "https://gifs-api.bgs.ac.uk/plots/induction-coil-spectrograms/"


def read(name):
    return json.loads((ROOT / name).read_text())


def request(url):
    r = requests.get(url, timeout=40)
    r.raise_for_status()
    meta = {
        "url": url,
        "status": r.status_code,
        "bytes": len(r.content),
        "sha256": hashlib.sha256(r.content).hexdigest(),
        "retrieved": datetime.now(UTC).isoformat(timespec="seconds"),
    }
    return r.content, meta


def intervals(dates):
    blocks = []
    for d in sorted(set(dates)):
        if not blocks or blocks[-1][1] != d:
            blocks.append([d, d])
        blocks[-1][1] = (date.fromisoformat(d) + timedelta(1)).isoformat()
    return blocks


def uk(through):
    ledger = read("bgs-proof.json")
    records = {}
    for name, key in [("North", "CH1-North"), ("East", "CH2-East")]:
        payload, meta = request(BGS + name + "?return_availability_only=true")
        dates = json.loads(payload)["availability"][key]
        if not dates or len(dates) != len(set(dates)):
            raise ValueError("Invalid UK listing")
        days = {
            v
            for v in dates
            if v == date.fromisoformat(v).isoformat()
            and date.fromisoformat(v) <= through
        }
        records[name] = days, meta
    if records["North"][0] != records["East"][0]:
        raise ValueError("Channel inventories disagree")
    dates = records["North"][0]
    changes = set()
    for y in {through.year, (through - timedelta(7)).year}:
        subset = {d for d in dates if d.startswith(str(y) + "-")}
        entry = {"listed_days": len(subset), "listed_utc_intervals": intervals(subset)}
        previous = ledger["years"].get(str(y), {})
        if not subset or entry == previous:
            continue
        if not all(
            d in subset
            for d in year_charts.dates(y)
            if any(a <= d < b for a, b in previous.get("listed_utc_intervals", []))
        ):
            raise ValueError("UK listing shrank, needs manual review")
        ledger["years"][str(y)] = entry
        changes.add(y)
    if changes:
        ledger["index"] = records["North"][1]
        ledger["eastIndex"] = records["East"][1]
        recent_data.put(ROOT / "bgs-proof.json", ledger)
    return changes


def nordic(through):
    ledger = read("sgo-index.json")
    changes = set()
    for site in ("kil", "abi"):
        rec = ledger["stations"][site]
        for ym in sorted(
            {x.strftime("%Y%m") for x in [through, through - timedelta(7)]}
        ):
            url = sgo_index.url(site, ym + "01").rsplit("/", 1)[0] + "/"
            payload, meta = request(url)
            found = re.findall(
                r'href="' + site + r"_pul_tot_(" + ym + r'\d{2})_10\.jpg"',
                payload.decode(errors="replace"),
            )
            days = {
                date.fromisoformat(day).isoformat()
                for day in found
                if date.fromisoformat(day) <= through
            }
            if not days or days.issubset(rec["dates"]):
                continue
            before = {d for d in rec["dates"] if d[:7].replace("-", "") == ym}
            if not before.issubset(days):
                raise ValueError("Incomplete SGO listing")
            rec["directories"] = [r for r in rec["directories"] if r["url"] != url] + [
                dict(meta, count=len(days))
            ]
            rec["dates"] = sorted(set(rec["dates"]) | days)
            changes.add(int(ym[:4]))
    if changes:
        recent_data.put(ROOT / "sgo-index.json", ledger)
    return changes


def japan(through):
    ledger = read("isee-index.json")
    year = through.year
    current = ledger.setdefault(str(year), {})
    changed = False
    for family, path in [
        ("station", f"spect_{year}.html"),
        ("network", f"all_html/log_V_{year}.html"),
    ]:
        payload, meta = request(isee_log.BASE + path)
        sites = isee_log.parse(payload.decode("ascii", "ignore"), year, family)
        sites = {
            k: [d for d in dates if date.fromisoformat(d) <= through]
            for k, dates in sites.items()
        }
        prev = current.get(family, {}).get("sites", {})
        if sites == prev:
            continue
        if any(not set(v).issubset(sites.get(k, [])) for k, v in prev.items()):
            raise ValueError("Incomplete ISEE listing")
        if family == "station" and not sites.get("ATH"):
            raise ValueError("ATH not listed")
        changed = True
        current[family] = dict(meta, sites=sites)
    if not changed:
        return set()
    recent_data.put(ROOT / "isee-index.json", ledger)
    return {year}


def canada(through, scratch):
    old = read("fchu-index.json")
    absence = read("unavailable.json")
    raw = scratch / "incoming"
    processed = scratch / "daily"
    raw.mkdir(parents=True, exist_ok=True)
    processed.mkdir(parents=True, exist_ok=True)
    added = set()
    # Give delayed source files a chance on subsequent days. Never request
    # a complete month of hourly data for a single daily update.
    for j in range(4):
        day = through - timedelta(j)
        if str(day) in old:
            continue
        if j:
            time.sleep(15)
        try:
            fchu_fetch.acquire(raw, day)
        except RuntimeError as exc:
            print(day, exc)
            break
        f = raw / day.strftime("%Y%m%d.bz2")
        if not f.exists():
            attempt = json.loads(f.with_suffix(".json").read_text())
            if attempt["status"] == 404 and str(day) not in absence:
                absence[str(day)] = attempt
                added.add(day.year)
            continue
        try:
            info = fchu_daily.process(f)
        except (ValueError, OSError) as exc:
            print(day, "failed sample check", str(exc)[:140])
            continue
        if any(w != 17 for w in info["windows"].values()):
            print(day, "incomplete sample, withheld")
            continue
        absence.pop(str(day), None)
        recent_data.put(processed / f.with_suffix(".json").name, info)
        added.add(day.year)
    if added:
        recent_data.merge_samples(raw, processed)
        recent_data.put(ROOT / "unavailable.json", dict(sorted(absence.items())))
    return added


def main():
    import tempfile

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument(
        "--listings-only",
        action="store_true",
        help="Skip Canadian raw sample acquisition",
    )
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    through = datetime.now(UTC).date() - timedelta(days=1)
    changes = set()
    ok = False
    with tempfile.TemporaryDirectory(dir=args.cache) as sub:
        for fn in (
            [uk, nordic, japan] if args.listings_only else [uk, nordic, japan, canada]
        ):
            try:
                years = fn(through, Path(sub)) if fn is canada else fn(through)
                ok = True
                changes.update(years)
                print(fn.__name__, sorted(years))
            except (OSError, ValueError, KeyError, RuntimeError) as exc:
                print(
                    fn.__name__,
                    "retaining previous records:",
                    type(exc).__name__,
                    str(exc)[:160],
                )
    if not ok:
        raise SystemExit("All station updates failed")
    if changes:
        last = int(recent_data.catalog()[2][:4])
        if min(changes) <= last:
            year_charts.main(since=min(changes))


if __name__ == "__main__":
    main()
