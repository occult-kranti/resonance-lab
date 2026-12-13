"""Alternate parsers, controls and fresh short queries for the archive case studies."""

import argparse
import itertools
import json
from pathlib import Path

import numpy as np
from archive_fetch import download, root
from archive_validate import checked
from scipy.stats import rankdata


def read_feed(cache):
    data = {}
    for fn in sorted(cache.glob("gci20??")):
        for row in json.loads(checked(cache, fn.name).read_bytes()):
            if row == [0]:
                continue
            epoch = row[0] // 1000
            if epoch in data and data[epoch] != row:
                raise ValueError("annual queries disagree")
            data[epoch] = row
    return data


def probe(cache, fetch):
    data = read_feed(cache)
    t = sorted(data)
    results = []
    for a, b in itertools.pairwise(t):
        if b - a <= 3600:
            continue
        name = f"narrow-{a}"
        url = f"https://nocc.heartmath.org/power_levels/public/charts/power_levels.php?start={a}&end={b}"
        if fetch and download(name, url, cache) in (403, 429, 503):
            break
        if not (cache / name).is_file():
            continue
        rows = json.loads(checked(cache, name).read_bytes())
        exact = rows == [data[a], data[b]]
        results.append(
            {
                "key": name,
                "missingHours": (b - a) // 3600 - 1,
                "rows": len(rows),
                "expectedBoundariesOnly": exact,
                "interiorRows": sum(a * 1000 < r[0] < b * 1000 for r in rows),
            }
        )
    return results


def ranks(x):
    r = rankdata(x)
    r -= r.mean()
    return r / np.linalg.norm(r)


def contrasts(x, y, hours):
    # All integer circular shifts give context, without claiming exchangeability.
    a, b = ranks(x), ranks(y)
    obs = float(a @ b)
    shifts = np.array([a @ np.roll(b, k) for k in range(1, len(x))])
    demean = lambda v: np.array(
        [v[j] - np.median(v[hours == h]) for j, h in enumerate(hours)]
    )
    return {
        "rho": round(obs, 4),
        "byHourCentered": round(float(ranks(demean(x)) @ ranks(demean(y))), 4),
        "increments": round(float(ranks(np.diff(x)) @ ranks(np.diff(y))), 4),
        "shift95": round(float(np.quantile(np.abs(shifts), 0.95)), 4),
        "shiftsAsExtreme": int((np.abs(shifts) >= abs(obs)).sum()),
        "shifts": len(shifts),
    }


def tomsk_control(cache):
    records = []
    with checked(cache, "afq").open() as f:
        labels = next(f).split()
        for row in f:
            items = row.split()
            if len(items) != len(labels):
                raise ValueError("unexpected column count")
            records.append(dict(zip(labels, items)))
    hours = np.array([int(r["hh:mm"][:2]) for r in records])
    result = {}
    arr = lambda col: np.array([float(r[col]) for r in records])
    for mode in "1234":
        amp = arr("A" + mode)
        for letter in "FQ":
            result["A" + mode + letter + mode] = contrasts(
                amp, arr(letter + mode), hours
            )
    # A width inferred from reported F and Q need not equal the average true width.
    implied = arr("F3") / arr("Q3")
    result["A3ImpliedWidth"] = contrasts(arr("A3"), implied, hours)
    result["crossMode"] = {q: contrasts(arr("A3"), arr("Q" + q), hours) for q in "124"}
    return result


def spectra_control(cache):
    # Independent parsing, rectangular periodogram on the full record. Alternative
    # robust median of rectangular 30 s section powers. Compare bin origin ±0.25 Hz.
    out = {}
    for key in ("elf60", "elf300"):
        with checked(cache, key).open() as f:
            data = np.array(
                [[int(v) for v in line.split()[1:]] for line in f if line.strip()]
            )
        rate = len(data) / 300.0
        for axis, signal in zip(["NS", "EW"], data.T):
            periods = []
            for part in [signal] + list(np.array_split(signal, 10)):
                f = np.fft.rfftfreq(len(part), d=1.0 / rate)
                p = np.abs(np.fft.rfft(part - part.mean())) ** 2
                bands = []
                for start in (6.0, 6.25):
                    left = np.arange(start, 9.5001, 0.5)
                    # Avoid inconsistent floating-point inclusion at exact edges.
                    rounded = f.round(8)
                    scores = [
                        p[(rounded >= x) & (rounded < x + 0.5)].mean() for x in left
                    ]
                    bands.append(np.array(scores))
                periods.append(bands)
            merged = []
            for idx in (0, 1):
                centers = np.arange(6.25 + 0.25 * idx, 9.751, 0.5)
                windowed = np.array([v[idx] for v in periods[1:]])
                merged.append(
                    {
                        "peakFull": float(centers[periods[0][idx].argmax()]),
                        "peakMedian": float(
                            centers[np.median(windowed, axis=0).argmax()]
                        ),
                        "sectionsFavorFullPeak": int(
                            np.sum(windowed.argmax(axis=1) == periods[0][idx].argmax())
                        ),
                    }
                )
            out[key + axis] = merged
    return out


def chart_control(cache):
    from wera_read import cells, decode, prototypes

    expected = {
        "ela11-2026-01": [288] * 21 + [167] + ["blank"] * 9,
        "ela10-2013-04": ["blank"] * 26 + [84] + [288] * 3,
        "ela7-2018-06": [288] * 16 + [85] + ["blank"] * 12 + [96],
        "ela10-2014-07": [288] * 25 + [282] + [288] * 5,
        "ela7-2014-07": [288] * 25 + [286] + [288] * 5,
    }
    ref = prototypes(cache)
    out = {}
    for name, labels in expected.items():
        if not (cache / (name + ".png")).exists():
            out[name] = "unavailable"
            continue
        actual = [
            decode(digits, ref) for _, digits in cells(checked(cache, name + ".png"))
        ]
        out[name] = {
            "checks": len(labels),
            "matches": sum(a == b for a, b in zip(labels, actual, strict=True)),
            "blank": labels.count("blank"),
            "unresolved": actual.count("unread"),
        }
    return out


def fixed_line_control(seed=20261213, cohorts=80, n=415):
    """Illustrative measurement-coupling check, not a model of the Tomsk hardware.

    One stationary Lorentzian peaking at 20.8 Hz, FWHM 3 Hz. Each simulated
    power bin is the true power times independent mean-one gamma noise.
    Smooth before locating maxima and half-height crossings.
    """
    from scipy.ndimage import gaussian_filter1d

    rng = np.random.default_rng(seed)
    answer = []
    f = np.linspace(14.8, 26.8, 241)
    truth = 1 / (1 + 4 * ((f - 20.8) / 3) ** 2)
    ix = np.arange(len(f))
    for shape in (10, 40):
        same = []
        split = []
        for _ in range(cohorts):
            a = truth * rng.gamma(shape, 1 / shape, size=(2 * n, len(f)))
            a = gaussian_filter1d(a, 4.0, axis=1)
            at = a.argmax(axis=1)
            high = a.max(axis=1)
            half = a <= high[:, None] * 0.5
            left = np.where(half & (ix < at[:, None]), ix, -1).max(axis=1)
            right = np.where(half & (ix > at[:, None]), ix, len(f)).min(axis=1)
            if np.any(left < 0) or np.any(right >= len(f)):
                raise ValueError("synthetic width not bracketed")
            width = f[right] - f[left]
            amp = np.sqrt(high)
            q = f[at] / width
            same.append(float(ranks(amp[:n]) @ ranks(q[:n])))
            split.append(float(ranks(amp[:n]) @ ranks(q[n:])))
        answer.append(
            {
                "gammaShape": shape,
                "sameSpectrum": np.round(
                    np.quantile(same, [0.025, 0.5, 0.975]), 4
                ).tolist(),
                "independentSpectrum": np.round(
                    np.quantile(split, [0.025, 0.5, 0.975]), 4
                ).tolist(),
            }
        )
    return {
        "simulationOnly": True,
        "n": n,
        "cohorts": cohorts,
        "seed": seed,
        "correlationQuantiles": answer,
    }


def challenge(cache, out, fetch):
    out.mkdir(parents=True, exist_ok=True)
    probes = probe(cache, fetch)
    for entry in probes:
        info = json.loads((cache / (entry["key"] + ".meta")).read_text())
        entry.update(
            {
                k: info[k]
                for k in ("url", "retrieved_utc", "bytes", "sha256", "response")
            }
        )
    results = {
        "tomsk": tomsk_control(cache),
        "hylaty": spectra_control(cache),
        "charts": chart_control(cache),
        "feed": probes,
        "syntheticControl": fixed_line_control(),
    }
    (out / "archive-challenge.json").write_text(
        json.dumps(results, indent=2, allow_nan=False) + "\n"
    )
    print(
        "narrow probes",
        len(probes),
        "exact",
        sum(e["expectedBoundariesOnly"] for e in probes),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("cache", type=Path)
    parser.add_argument("--probe", action="store_true")
    parser.add_argument("--out", type=Path, default=root / "data")
    args = parser.parse_args()
    challenge(args.cache, args.out, args.probe)
