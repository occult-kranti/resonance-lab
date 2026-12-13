"""Build the checked station-day inventory separately from the power spectra."""

import argparse
import hashlib
import json
from datetime import date, timedelta
from pathlib import Path

import numpy as np

RECENT = Path("data/recent")
FILES = RECENT / "fchu-index.json"


def put(path, obj):
    path.write_text(
        json.dumps(obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        + "\n"
    )


def merge_samples(incoming, processed):
    records = json.loads(FILES.read_text()) if FILES.exists() else {}
    for f in sorted(processed.glob("????????.json")):
        data = json.loads(f.read_text())
        info = json.loads((incoming / f.name).read_text())
        raw = (incoming / (f.stem + ".bz2")).read_bytes()
        assert data["date"] == info["date"] == date.fromisoformat(f.stem).isoformat()
        assert info["status"] in (206, 200) and info["url"] == data["url"]
        assert hashlib.sha256(raw).hexdigest() == info["sha256"]
        assert data["bytes"] <= 160000 and data["bytes"] <= len(raw)
        assert hashlib.sha256(raw[: data["bytes"]]).hexdigest() == data["sha256"]
        assert data["duration"] == 180 and data["station"] == "FCHU"
        for ch in ("H", "D"):
            assert np.shape(data[ch + "map"]) == (120, 17) and len(data[ch]) == 120
        out = RECENT / ("FCHU-" + data["date"] + ".json")
        put(out, data)
        records[data["date"]] = dict(
            info,
            product=out.name,
            productSha256=hashlib.sha256(out.read_bytes()).hexdigest(),
            prefixSha256=data["sha256"],
            prefixBytes=data["bytes"],
        )
    put(FILES, dict(sorted(records.items())))


def catalog():
    def read(name):
        return json.loads((RECENT / name).read_text())

    sgo = read("sgo-index.json")["stations"]
    ath = read("isee-index.json")
    bgs = read("bgs-proof.json")["years"]
    result = {k: set(sgo[k]["dates"]) for k in ["kil", "abi"]}
    result["ath"] = {
        d for annual in ath.values() for d in annual["station"]["sites"]["ATH"]
    }
    result["esk"] = set()
    for y, entry in bgs.items():
        if int(y) < 2021:
            continue
        days = set()
        for start, stop in entry["listed_utc_intervals"]:
            a, b = map(date.fromisoformat, (start, stop))
            days.update((a + timedelta(i)).isoformat() for i in range((b - a).days))
        assert len(days) == entry["listed_days"]
        result["esk"].update(days)
    samples = {}
    for day, entry in read("fchu-index.json").items():
        path = RECENT / entry["product"]
        assert (
            path.parent == RECENT
            and hashlib.sha256(path.read_bytes()).hexdigest() == entry["productSha256"]
        )
        r = json.loads(path.read_text())
        assert r["date"] == day and r["sha256"] == entry["prefixSha256"]
        samples[day] = r
    through = max(max(s) for s in result.values())
    if samples:
        through = max(through, max(samples))
    return result, samples, through


def band(series):
    """Mean PSD over [7,9) Hz, average *linear* 0.25 Hz bins, then convert to dB."""
    if not series or any(v is None for v in series[28:36]):
        return None
    return round(10 * np.log10(np.mean(10 ** (np.array(series[28:36]) / 10))), 3)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("raw", type=Path)
    p.add_argument("processed", type=Path)
    args = p.parse_args()
    merge_samples(args.raw, args.processed)
    inventory, samples, through = catalog()
    print(
        "Last dated record",
        through,
        "FCHU samples",
        len(samples),
        "listings",
        {k: len(v) for k, v in inventory.items()},
    )
