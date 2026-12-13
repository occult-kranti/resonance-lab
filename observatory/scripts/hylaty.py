"""Rebuild Hylaty ELA11 demonstrations. Downloads under 1 GB to an external cache."""

import concurrent.futures as cf
import hashlib
import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import requests
from scipy.signal import welch

URL = "https://uj.rodbuk.pl/api/access/datafile/"
META = "https://uj.rodbuk.pl/api/datasets/:persistentId/?persistentId=doi:10.57903/UJ/"
IDS = {2022: "NSRSLE", 2023: "LOGPP8"}
DAYS = {2022: "20220115", 2023: "20230901"}


def digest(b):
    return hashlib.sha256(b).hexdigest()


def fetch(file, root, short):
    key = file["filename"]
    expected = file["filesize"]
    path = root / key
    size = 1100000 if short else expected
    if path.exists():
        ensure(path.stat().st_size == size, f"Incomplete cache file {path}")
        return path
    with path.with_suffix(".tmp").open("wb") as out:
        block = 24000000
        for start in range(0, size, block):
            stop = min(size, start + block) - 1
            for attempt in range(3):
                try:
                    r = requests.get(
                        URL + str(file["id"]),
                        headers={"Range": f"bytes={start}-{stop}"},
                        timeout=45,
                    )
                    if r.status_code in (403, 429):
                        raise RuntimeError(f"Request limit {r.status_code}")
                    r.raise_for_status()
                    ensure(
                        r.status_code == 206
                        and r.headers["Content-Range"]
                        == f"bytes {start}-{stop}/{expected}",
                        "Expected exact byte range from RODBUK",
                    )
                    ensure(len(r.content) == stop - start + 1, "Wrong byte count")
                    out.write(r.content)
                    break
                except requests.RequestException:
                    if attempt == 2:
                        raise
                    time.sleep(3)
            if not short:
                print(key, stop + 1, flush=True)
        time.sleep(0.25)
    path.with_suffix(".tmp").rename(path)
    if short:
        print(key, size, flush=True)
    return path


def acquire(root, y):
    meta = root / f"meta{y % 100}"
    if not meta.exists():
        r = requests.get(META + IDS[y], timeout=30)
        r.raise_for_status()
        meta.write_bytes(r.content)
    ds = json.loads(meta.read_text())["data"]["latestVersion"]
    ensure(ds["license"]["rightsIdentifier"] == "CC0-1.0", "Check the source license")
    files = {f["label"]: f["dataFile"] for f in ds["files"] if not f["restricted"]}
    if y == 2023:
        selected = [files[DAYS[y] + ".ZIP"]]
        fetch(selected[0], root, False)
    else:
        selected = [
            files[f"{DAYS[y]}{i // 6:02}{(i % 6) * 10:02}.dat.txt"] for i in range(144)
        ]
        with cf.ThreadPoolExecutor(3) as pool:
            for f in pool.map(lambda file: fetch(file, root, True), selected):
                pass
    return selected


RATE = 901442 / 300
SAMPLES = round(20 * RATE)


def ensure(condition, reason):
    if not condition:
        raise ValueError(reason)


def parse_ascii(data):
    rows = np.fromstring(data[: data.rfind(b"\n")], sep=" ", dtype=np.int32).reshape(
        -1, 3
    )
    ensure(
        len(rows) >= SAMPLES and np.array_equal(rows[:, 0], np.arange(len(rows))),
        "Bad ASCII count or row sequence",
    )
    return rows[:SAMPLES, 1:]


def parse_ela11(data, stamp):
    # This 18-bit extension to the older ELF format is empirically inferred.
    ensure(
        data[16:35] == stamp.strftime("%d.%m.%Y %H:%M1 3").encode(), "Header mismatch"
    )
    sectors = np.frombuffer(data, np.uint8).reshape(-1, 512)
    count = int.from_bytes(data[-4:], "big")
    ensure(abs(count - 901442) <= 2, "Unexpected footer count")
    pairs = sectors[:, :510].reshape(-1, 5)[13 : 13 + count]
    ensure(len(pairs) == count and pairs[:, 0].max() < 16, "Unexpected packing")
    x = np.empty((count, 2), np.int32)
    for channel, shift in enumerate([2, 0]):
        hi = (pairs[:, 0].astype(np.int32) >> shift) & 3
        lo = (
            pairs[:, 1 + 2 * channel].astype(np.int32) * 256 + pairs[:, 2 + 2 * channel]
        )
        x[:, channel] = ((hi - 2) << 16) + lo
    return x


def psd(x):
    ensure(np.all(np.ptp(x, axis=0) > 0), "Flat signal")
    f, p = welch(
        x.astype(np.float64),
        fs=RATE,
        window="hann",
        nperseg=12000,
        noverlap=6000,
        detrend="constant",
        scaling="density",
        axis=0,
    )
    ensure(
        np.array_equal(np.floor(2 * f[:160]), np.arange(160) // 2) and f[160] >= 40,
        "Bad binning",
    )
    return p[:160].reshape(80, 2, 2).mean(axis=1)


def source_record(file, cache):
    path = cache / file["filename"]
    full = path.stat().st_size == file["filesize"]
    if full:
        with path.open("rb") as fh:
            ensure(
                hashlib.file_digest(fh, "md5").hexdigest() == file["md5"],
                "MD5 mismatch",
            )
    with path.open("rb") as fh:
        sha = hashlib.file_digest(fh, "sha256").hexdigest()
    return {
        "filename": path.name,
        "url": URL + str(file["id"]),
        "size": file["filesize"],
        "retrievedBytes": path.stat().st_size,
        "retrievedAt": datetime.fromtimestamp(path.stat().st_mtime, UTC).isoformat(
            timespec="seconds"
        ),
        "sha256": sha,
        "archiveMD5": file["md5"],
        "status": "complete · MD5 verified"
        if full
        else "prefix from byte 0 · SHA-256 covers retrieved bytes only",
    }


def describe(x):
    return {
        "samplesPerChannel": len(x),
        "minCounts": x.min(axis=0).tolist(),
        "maxCounts": x.max(axis=0).tolist(),
        "maxAbsStep": np.abs(np.diff(x, axis=0)).max(axis=0).tolist(),
    }


def build(y, cache, out):
    files = acquire(cache, y)
    day = datetime.strptime(DAYS[y], "%Y%m%d").date().isoformat()
    records = [source_record(file, cache) for file in files]
    entries = []
    series = []
    if y == 2022:
        for file, record in zip(files, records, strict=True):
            x = parse_ascii((cache / file["filename"]).read_bytes())
            record.update(describe(x))
            series.append(psd(x))
    else:
        with ZipFile(cache / files[0]["filename"]) as zipfile:
            for i in range(288):
                stamp = datetime.strptime(
                    f"{DAYS[y]}{i // 12:02}{i % 12 * 5:02}", "%Y%m%d%H%M"
                )
                name = stamp.strftime("%Y%m%d/%Y%m%d%H%M.dat")
                data = zipfile.read(name)  # CRC-32 validation by ZipFile
                x = parse_ela11(data, stamp)
                entries.append(
                    dict(
                        member=name, bytes=len(data), sha256=digest(data), **describe(x)
                    )
                )
                if i % 24 == 0:
                    print("decoded", name, flush=True)
                series.append(psd(x))
        records[0]["members"] = entries
    p = np.stack(series).reshape(144, -1, 80, 2).mean(axis=1)
    ensure(np.all(np.isfinite(p)) and np.all(p > 0), "Unusable PSD")
    db = np.round(10 * np.log10(p), 2)
    meta = {
        "doi": "https://doi.org/10.57903/UJ/" + IDS[y],
        "authors": "Jerzy Kubisz" if y == 2022 else "Jerzy Kubisz, Janusz Młynarczyk",
        "license": "CC0-1.0",
        "instrument": "ELA11 magnetometer",
        "country": "Poland",
        "channels": ["NS", "EW"],
        "units": "dB re 1 count²/Hz",
        "clock": "UT inferred from station convention, treated as UTC",
        "nativeRateHz": RATE,
        "minutesPerColumn": 10,
        "secondsSampledPerColumn": 20 if y == 2022 else 600,
        "frequencyLowerHz": 0,
        "frequencyUpperExclusiveHz": 40,
        "frequencyStepHz": 0.5,
        "method": "Welch PSD, 12000 samples per Hann window, 50% overlap, subtract window mean. Average in linear power, then 10 log10.",
        "quality": "First 20 s per 10 min only. NS/EW order inferred from station convention."
        if y == 2022
        else "Two 5-minute records per column. ELA11 18-bit layout inferred from file structure and continuity.",
    }
    payload = {
        "station": "Hylaty",
        "date": day,
        "metadata": meta,
        "NS": db[:, :, 0].T.tolist(),
        "EW": db[:, :, 1].T.tolist(),
    }
    data = (
        json.dumps(
            payload, separators=(",", ":"), allow_nan=False, ensure_ascii=False
        ).encode()
        + b"\n"
    )
    (out / f"{day}.json").write_bytes(data)
    print(
        day,
        "dB percentiles",
        np.percentile(db, [1, 5, 50, 95, 99]),
        "hash",
        digest(data),
    )
    for k in range(2):
        s = np.median(db[:, :, k], axis=0)
        print(
            "median spectrum",
            k,
            "peak bin lower bounds",
            [float((i + np.argmax(s[i : i + 10])) / 2) for i in [11, 24, 37, 50, 63]],
        )
    return {
        "date": day,
        "station": "Hylaty",
        "metadata": meta,
        "metadataURL": META + IDS[y],
        "stationURL": "https://www.oa.uj.edu.pl/elf/index/stations1.htm",
        "latitude": 49.2,
        "longitude": 22.5,
        "formatReference": "https://www.oa.uj.edu.pl/elf/index/data3.htm",
        "productSHA256": digest(data),
        "files": records,
    }


def main():
    cache, out = map(Path, sys.argv[1:])
    for path in (cache, out):
        path.mkdir(parents=True, exist_ok=True)
    sources = [build(y, cache, out) for y in IDS]
    (out / "hylaty-sources.json").write_text(
        json.dumps(sources, indent=2, allow_nan=False, ensure_ascii=False) + "\n"
    )


if __name__ == "__main__":
    main()
