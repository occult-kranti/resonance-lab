"""Retrospective sensitivity probes specified in docs/context-challenge.md."""

import csv
import json
import warnings
from collections import defaultdict
from datetime import date, timedelta

import numpy as np
from context_analysis import (
    DATA,
    NONWEEKLY,
    WEEKLY,
    adjust,
    get_inputs,
    matched_rows,
    summarize,
)


def phase_shifts(days):
    """Cross-correlation gives every day offset. Exact weights avoid ties from rounding."""
    phase = {
        d: row["Lunar New Moon"] + row["Lunar Full Moon"] for d, row in days.items()
    }
    periods = [(date(1961, 1, 1), date(2025, 12, 31)), (min(days), max(days))]
    out = []
    for start, end in periods:
        repeated = {d: int(d.month == d.day) for d in phase if start <= d <= end}
        y = np.array([phase[d] for d in repeated])
        for name, offset in [("weekly", WEEKLY), ("nonweekly", NONWEEKLY)]:
            weights = np.zeros_like(y)
            n = 0
            for target, controls in matched_rows(repeated, offset):
                n += 1
                weights[(target - start).days] += 24
                for ctrl in controls:
                    weights[(ctrl - start).days] -= 24 // len(controls)
            assert weights.sum() == 0
            scores = np.rint(
                np.fft.ifft(np.fft.fft(y) * np.conj(np.fft.fft(weights))).real
            ).astype(int)
            for shift in (0, 1, 7, 29, 365, len(y) - 1):
                assert scores[shift] == np.dot(weights, np.roll(y, -shift))
            rates = scores / (24 * n)
            tails = int(np.sum(abs(scores) >= abs(scores[0])))
            out.append(
                {
                    "start": str(start),
                    "end": str(end),
                    "design": name,
                    "n": n,
                    "days": len(y),
                    "effect": float(rates[0]),
                    "reference95": np.quantile(rates, [0.025, 0.975]).tolist(),
                    "tailCount": tails,
                    "p": tails / len(y),
                }
            )
    adjust(out)
    return out


def isolated_solar(days):
    """Study only exposure and control dates not clustered with same-catalog reports."""
    offsets = range(-4, 5)
    out = []
    results = []
    for exposure in ("Solar halo CME", "ICME onset"):
        eligible = {}
        storms = {}
        for d, values in days.items():
            if values[exposure] is None:
                continue
            window = [days.get(d + timedelta(days=k), {}) for k in offsets]
            nearby = [r.get(exposure) for r in window]
            weather = [r.get("Kp >= 5") for r in window]
            if None in nearby or None in weather or sum(nearby) != values[exposure]:
                continue
            eligible[d] = values[exposure]
            storms[d] = weather
        pairs = dict(matched_rows(eligible, WEEKLY))
        lags = []
        for i, lag in enumerate(offsets):
            rows = [
                (
                    d,
                    storms[d][i],
                    sum(storms[c][i] for c in ctrl) / len(ctrl),
                    len(ctrl) // 2,
                )
                for d, ctrl in pairs.items()
            ]
            entry = {"lag": lag, **summarize(rows)}
            lags.append(entry)
            results.append(entry)
        out.append(
            {
                "name": exposure,
                "isolatedDays": sum(eligible.values()),
                "eligibleControls": len(eligible) - sum(eligible.values()),
                "lags": lags,
            }
        )
    adjust(results)
    return out


def vernadsky():
    # Rebuild calendar support from polar.csv only. Read GFZ Kp slots directly.
    dailies = {}
    with (DATA / "polar.csv").open() as f:
        for row in csv.DictReader(f):
            if row["station"] == "VER" and row["channel"] == "NS":
                d = date.fromisoformat(row["date"])
                dailies.setdefault(d, np.full(24, np.nan))[int(row["hour"])] = (
                    float(row["hz"]) if row["hz"] else np.nan
                )
    first = min(dailies)
    dates = [first + timedelta(days=k) for k in range((max(dailies) - first).days + 1)]
    hours = np.stack([dailies.get(d, np.full(24, np.nan)) for d in dates])
    # Independent day-indexed leave-one-out calculation.
    padded = np.pad(hours, ((28, 28), (0, 0)), constant_values=np.nan)
    use = np.arange(57) != 28
    valid = np.zeros_like(hours, dtype=bool)
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", "All-NaN slice encountered")
        for k in np.flatnonzero(np.isfinite(hours).sum(axis=1) >= 20):
            sample = padded[k : k + 57][use]
            med = np.nanmedian(sample, axis=0)
            mad = np.nanmedian(abs(sample - med), axis=0)
            valid[k] = (
                np.isfinite(hours[k])
                & (np.isfinite(sample).sum(axis=0) >= 20)
                & (mad > 0)
            )
        levels = np.nanmedian(hours, axis=1)
    eligible = (valid.sum(axis=1) >= 20) & valid.reshape(-1, 4, 6).any(axis=2).all(
        axis=1
    )
    kp3 = json.loads((DATA / "kp3.json").read_text())["days"]
    kp = np.stack([kp3[str(d)] for d in dates])
    peak = kp.max(axis=1)
    storm = peak >= 5

    def targets(allowed):
        for k in np.flatnonzero(storm & allowed):
            controls = []
            for span in (7, 14, 21, 28):
                l, r = k - span, k + span
                if (
                    l >= 0
                    and r < len(dates)
                    and allowed[l]
                    and allowed[r]
                    and not (storm[l] or storm[r])
                ):
                    controls.extend([l, r])
            if controls:
                yield k, controls

    groups = defaultdict(list)
    by_slot = defaultdict(list)
    yearly = defaultdict(list)
    season = [
        "DJF",
        "DJF",
        "MAM",
        "MAM",
        "MAM",
        "JJA",
        "JJA",
        "JJA",
        "SON",
        "SON",
        "SON",
        "DJF",
    ]
    pairs = list(targets(eligible))
    for k, ctrl in pairs:
        difference = levels[k] - levels[ctrl].mean()
        d = dates[k]
        severity = "5 to <6" if peak[k] < 6 else "6 to <7" if peak[k] < 7 else "7 to 9"
        count = int((kp[k] >= 5).sum())
        duration = (
            "one slot"
            if count == 1
            else "two slots"
            if count == 2
            else "three or more slots"
        )
        adjacent = f"previous storm {bool(k and storm[k - 1])}"
        for group in ("all", severity, duration, season[d.month - 1], adjacent):
            groups[group].append(difference)
        yearly[d.year].append(difference)
        # Compare the same complete three-hour slot on all matched days.
        onset = np.flatnonzero(kp[k] >= 5)[0]
        for slot in range(8):
            seg = hours[[k, *ctrl], slot * 3 : slot * 3 + 3]
            if np.isfinite(seg).all():
                vals = np.median(seg, axis=1)
                by_slot[int(slot - onset)].append(vals[0] - vals[1:].mean())
    complete = eligible & np.isfinite(hours).all(axis=1)
    groups["24 hours"] = [
        levels[k] - levels[ctrl].mean() for k, ctrl in targets(complete)
    ]

    def stats(x):
        return {
            "n": len(x),
            "meanHz": float(np.mean(x)),
            "medianHz": float(np.median(x)),
            "positive": sum(int(v > 0) for v in x),
        }

    def aligned(strict):
        differences = []
        annual = []
        flat = hours.flatten()
        for k, ctrl in pairs:
            if strict and storm[k - 1]:
                continue
            subset = ctrl
            if strict:
                subset = []
                for a, b in zip(ctrl[::2], ctrl[1::2], strict=True):
                    if (
                        a > 0
                        and b + 1 < len(dates)
                        and not storm[[a - 1, a + 1, b - 1, b + 1]].any()
                    ):
                        subset.extend([a, b])
            if not subset:
                continue
            onset = int(np.flatnonzero(kp[k] >= 5)[0])
            indices = (
                np.array([k, *subset])[:, None] * 24 + onset * 3 + np.arange(-12, 15)
            )
            if indices.min() < 0 or indices.max() >= len(flat):
                continue
            window = flat[indices]
            if not np.isfinite(window).all():
                continue
            slot = np.median(window.reshape(len(subset) + 1, 9, 3), axis=2)
            differences.append(slot[0] - slot[1:].mean(axis=0))
            annual.append(dates[k].year)
        arr = np.array(differences)
        year = np.array(annual)

        def estimate(values):
            # Exploratory, pointwise block intervals, not selection-adjusted.
            groups = np.unique(year)
            tot = np.array([values[year == y].sum() for y in groups])
            size = np.array([(year == y).sum() for y in groups])
            ix = np.random.default_rng(7301).integers(
                len(groups), size=(9999, len(groups))
            )
            ci = np.quantile(tot[ix].sum(axis=1) / size[ix].sum(axis=1), [0.025, 0.975])
            return {**stats(values), "ci": ci.tolist()}

        return {
            "years": len(np.unique(year)),
            "slots": [
                {"lagHours": 3 * (i - 4), **estimate(arr[:, i])} for i in range(9)
            ],
            "firstMinusPrevious": estimate(arr[:, 4] - arr[:, 3]),
            "twelveHoursAfterMinusBefore": estimate(
                arr[:, 4:8].mean(axis=1) - arr[:, :4].mean(axis=1)
            ),
        }

    return {
        "start": str(first),
        "end": str(dates[-1]),
        "stormDays": int(storm.sum()),
        "eligibleStorms": int(sum(storm & eligible)),
        "pairs": sum(len(c) // 2 for _, c in pairs),
        "groups": {k: stats(v) for k, v in groups.items()},
        "aligned": aligned(False),
        "isolatedAligned": aligned(True),
        "relativeSlots": {k: stats(by_slot[k]) for k in sorted(by_slot)},
        "years": {
            y: {
                **stats(v),
                "omitYearHz": float(
                    (sum(groups["all"]) - sum(v)) / (len(pairs) - len(v))
                ),
            }
            for y, v in yearly.items()
        },
    }


if __name__ == "__main__":
    from solar_plot import diagram

    days = get_inputs()
    result = {
        "phaseShifts": phase_shifts(days),
        "isolatedSolar": isolated_solar(days),
        "VER_NS": vernadsky(),
    }
    (DATA / "context-challenge.json").write_text(
        json.dumps(result, allow_nan=False, indent=2) + "\n"
    )
    (DATA / "ver-timing.svg").write_text(diagram(result["VER_NS"], station=True))
