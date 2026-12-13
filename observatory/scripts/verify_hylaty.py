"""Check selected observed columns via independent FFT and modulo decoding.
Run python verify_hylaty.py CACHE OUTPUT after hylaty.py finishes.
"""

import hashlib
import json
import sys
from pathlib import Path
from zipfile import ZipFile

import numpy as np


def read_low_words(raw):
    """Ignore high nibble and reconstruct relative counts by modular differences."""
    records = np.frombuffer(raw, dtype="u1").reshape(-1, 512)
    data = records[:, :510].tobytes()
    n = int.from_bytes(raw[-4:], "big")
    lo = np.ndarray((n, 2), buffer=data, offset=66, dtype=">u2", strides=(5, 2))
    return np.cumsum(
        np.diff(lo, axis=0, prepend=np.zeros((1, 2), dtype=np.uint16)).astype(np.int16),
        axis=0,
        dtype=np.int32,
    )


def estimate(samples):
    """Compute PSD manually via NumPy FFT and window energy."""
    fs = 901442 / 300
    w = np.hanning(12001)[:-1, None]
    p = []
    for i in range(0, len(samples) - 11999, 6000):
        v = samples[i : i + 12000]
        fft = np.fft.rfft((v - v.mean(axis=0)) * w, axis=0)[:160]
        power = abs(fft) ** 2 / (fs * (w * w).sum())
        power[1:] *= 2
        p.append(power.reshape(80, 2, 2).mean(axis=1))
    return np.mean(p, axis=0)


def main(cache, out):
    sources = json.loads((out / "hylaty-sources.json").read_text())
    with ZipFile(cache / "20230901.ZIP") as z:
        for source in sources:
            day = source["date"]
            b = (out / f"{day}.json").read_bytes()
            if hashlib.sha256(b).hexdigest() != source["productSHA256"]:
                raise ValueError("Product digest differs")
            d = json.loads(b)
            matrix = np.stack([d["NS"], d["EW"]], axis=2)
            np.testing.assert_equal(matrix.shape, (80, 144, 2))
            np.testing.assert_equal(np.isfinite(matrix).all(), True)
            selected = {0, 36, 72, 108, 143}
            is_zip = day.startswith("2023")
            files = source["files"][0]["members"] if is_zip else source["files"]
            if is_zip:
                selected.update(
                    i // 2
                    for i, f in enumerate(files)
                    if max(f["maxCounts"]) >= 32768 or min(f["minCounts"]) < -32768
                )
            for i in sorted(selected):
                if is_zip:
                    p = []
                    for member in files[2 * i : 2 * i + 2]:
                        x = read_low_words(z.read(member["member"]))
                        np.testing.assert_equal(x.min(axis=0), member["minCounts"])
                        np.testing.assert_equal(x.max(axis=0), member["maxCounts"])
                        p.append(estimate(x))
                    psd = np.mean(p, axis=0)
                else:
                    rows = np.loadtxt(
                        cache / files[i]["filename"], max_rows=60096, usecols=(1, 2)
                    )
                    psd = estimate(rows)
                np.testing.assert_allclose(
                    matrix[:, i], 10 * np.log10(psd), rtol=0, atol=0.005000001
                )
            print(day, "independent columns verified", sorted(selected))


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
