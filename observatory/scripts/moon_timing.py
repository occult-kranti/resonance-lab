"""Post-selection date-rotation diagnostics for the VER EW first-mode new-moon screen.

Uses the plotted frequency archive and a separate lunar calculation. No
imports from the original timing or detection pipeline. Run at repository
observatory root with python scripts/moon_timing.py.
"""

import csv
import json
from datetime import date, timedelta
from pathlib import Path

import numpy as np

DATA = Path(__file__).resolve().parents[1] / "data"
DRAWS = 19999
SEED = 39121
LAGS = {"weekly": (7, 14, 21, 28), "nonweekly": (5, 11, 17, 23)}
DAY = timedelta(days=1)


def load():
    # An acquired chart can have unreadable or unscorable hours.
    observed = {}
    with (DATA / "polar.csv").open() as f:
        for r in csv.DictReader(f):
            if r["station"] == "VER" and r["channel"] == "EW":
                key = date.fromisoformat(r["date"]), int(r["hour"])
                assert key not in observed
                observed[key] = float(r["hz"]) if r["hz"] else np.nan
    first = min(observed)[0]
    last = max(observed)[0]
    grid = [first + i * DAY for i in range((last - first).days + 1)]
    absent = np.ones(len(grid), bool)
    values = np.full((len(grid), 24), np.nan)
    for (d, h), v in observed.items():
        i = (d - first).days
        values[i, h] = v
        absent[i] = False
    assert len(observed) == 24 * (~absent).sum()
    days, hours = phase_hours(grid, 0)
    return grid, days, hours, absent, values


def phase_hours(grid, phase):
    first, last = grid[0], grid[-1]
    label = {0: "New Moon", 90: "First Quarter", 180: "Full Moon", 270: "Last Quarter"}[
        phase
    ]
    # Rebuild from Swiss/Moshier phases. Require the release ephemeris to
    # agree at hourly precision for this particular time span and phase.
    with (DATA / "phase-checks.csv").open() as f:
        labels = [
            r["utc"][:13]
            for r in csv.DictReader(f)
            if r["phase"] == str(phase)
            and first.isoformat() <= r["utc"][:10] <= last.isoformat()
        ]
    ref = sorted(
        e["utc"][:13]
        for e in json.loads((DATA / "astro.json").read_text())
        if e["name"] == label and first.isoformat() <= e["date"] <= last.isoformat()
    )
    assert labels == ref
    days = np.array([(date.fromisoformat(x[:10]) - first).days for x in labels])
    hours = np.array([int(x[11:13]) for x in labels])
    return days, hours


def flag_grid(v):
    """Same UTC hour, +/- 28 calendar days, excluding each target."""
    out = np.full_like(v, np.nan, dtype=float)
    for d in range(len(v)):
        near = np.concatenate((v[max(0, d - 28) : d], v[d + 1 : d + 29]))
        keep = np.isfinite(v[d]) & (np.isfinite(near).sum(axis=0) >= 20)
        if keep.any():
            x = near[:, keep]
            center = np.nanmedian(x, axis=0)
            mad = np.nanmedian(np.abs(x - center), axis=0)
            out[d, keep] = np.where(
                mad > 0, np.abs(v[d, keep] - center) > 3.5 * 1.4826 * mad, np.nan
            )
    return out


def blocks(grid, days, scheme):
    """Indices, calendar origin and actual span (including partial years)."""
    dates = {}
    for i, d in enumerate(grid):
        key = d.year if scheme == "year" else (d.year, d.month)
        dates.setdefault(key, []).append(i)
    for span in dates.values():
        subset = np.flatnonzero((days >= span[0]) & (days <= span[-1]))
        if len(subset):
            yield subset, span[0], len(span)


def schedules(days, groups, rng, n):
    """Use one independent integer day offset per block and draw."""
    result = np.empty((n, len(days)), dtype=np.int32)
    for mask, base, size in groups:
        step = rng.integers(size, size=(n, 1))
        result[:, mask] = base + (days[mask] - base + step) % size
    return result


def exact_support(flags, days, hours, groups, count):
    """Convolve block counts to evaluate the zero-flag probability exactly.

    The restricted coefficients are joint probabilities for zero flags
    AND a given number of scored hours. They do not sum to one.
    """
    total = zero = np.array([1.0])
    for idx, base, size in groups:
        rotations = base + (days[idx] - base + np.arange(size)[:, None]) % size
        x = flags[rotations, hours[idx]]
        support = np.isfinite(x).sum(axis=1)
        no_flags = np.nansum(x, axis=1) == 0
        total = np.convolve(total, np.bincount(support, minlength=len(idx) + 1) / size)
        zero = np.convolve(
            zero, np.bincount(support[no_flags], minlength=len(idx) + 1) / size
        )
    assert np.isclose(total.sum(), 1.0)
    return zero.sum(), zero[count] / total[count], total[count]


def diagnostics(days, hours, flags, absent, values, year_starts):
    """Each row of days is one calendar. Keep flags and missingness fixed."""
    n, events = days.shape
    index = np.arange(n)[:, None]
    blocked = np.zeros((n, len(flags)), bool)
    blocked[index, days] = True
    f = flags[days, hours]
    data = {
        "scored": np.isfinite(f).sum(axis=1),
        "absent": absent[days].sum(axis=1),
        "readings": np.isfinite(values[days, hours]).sum(axis=1),
        "flags": np.nansum(f, axis=1),
    }
    for name, lags in LAGS.items():
        support = np.zeros((n, events), np.int32)
        hits = np.zeros_like(support)
        by_lag = {}
        for lag in lags:
            a, b = days - lag, days + lag
            inside = (a >= 0) & (b < len(flags))
            a, b = a.clip(min=0), b.clip(max=len(flags) - 1)
            x = flags[a, hours] + flags[b, hours]
            usable = inside & ~blocked[index, a] & ~blocked[index, b] & np.isfinite(x)
            support += usable
            lag_hits = np.where(usable, x, 0).astype(int)
            hits += lag_hits
            by_lag[lag] = (usable, lag_hits)
        matched = np.isfinite(f) & (support > 0)
        m = matched.sum(axis=1)
        t = np.where(matched, f, 0).sum(axis=1) / m
        c = np.where(matched, hits / np.maximum(2 * support, 1), 0).sum(axis=1) / m
        data[name + "_matched"] = m
        data[name + "_pairs"] = np.where(matched, support, 0).sum(axis=1)
        data[name + "_target"] = t
        data[name + "_control"] = c
        data[name + "_effect"] = t - c
        # Every rotation preserves event membership in the original year,
        # so event columns remain in year blocks even when their days wrap.
        differences = np.where(matched, f - hits / np.maximum(2 * support, 1), 0)
        annual = np.add.reduceat(differences, year_starts, axis=1)
        positive = (annual > 1e-12).sum(axis=1)
        negative = (annual < -1e-12).sum(axis=1)
        data[name + "_unanimous_years"] = np.where(
            (positive == 0) | (negative == 0), positive + negative, 0
        )
        data[name + "_control_flags"] = np.where(matched, hits, 0).sum(axis=1)
        for lag, (usable, lag_hits) in by_lag.items():
            keep = usable & np.isfinite(f)
            data[name + f"_lag{lag}_hits"] = np.where(keep, lag_hits, 0).sum(axis=1)
            data[name + f"_lag{lag}_pairs"] = keep.sum(axis=1)
    return data


def run():
    grid, days, hours, absent, values = load()
    flags = flag_grid(values)
    year_starts = [ix[0] for ix, _, _ in blocks(grid, days, "year")]
    actual = {
        k: v[0]
        for k, v in diagnostics(
            days[None, :], hours, flags, absent, values, year_starts
        ).items()
    }
    for phase in (90, 180, 270):
        pdays, phours = phase_hours(grid, phase)
        score = flags[pdays, phours]
        print(
            "Other phase",
            phase,
            "hours",
            len(pdays),
            "scored",
            np.isfinite(score).sum(),
            "flags",
            np.nansum(score),
        )
    print("Actual", actual, "Overall", np.nansum(flags), np.isfinite(flags).sum())
    rng = np.random.default_rng(SEED)
    summary = []
    for scheme in ("year", "month"):
        groups = list(blocks(grid, days, scheme))
        p0, conditional, pn = exact_support(
            flags, days, hours, groups, actual["scored"]
        )
        print(scheme, "P(0)", p0, "P(0 | n)", conditional, "P(n)", pn, flush=True)
        draws = schedules(days, groups, rng, DRAWS)
        batches = [
            diagnostics(draws[i : i + 256], hours, flags, absent, values, year_starts)
            for i in range(0, DRAWS, 256)
        ]
        equal_support = (
            np.concatenate([batch["scored"] for batch in batches]) == actual["scored"]
        )
        for key, obs in actual.items():
            sim = np.concatenate([batch[key] for batch in batches])
            # Include ties within floating-point reduction noise.
            lo, hi = np.quantile(sim, [0.025, 0.975])
            lower = (1 + (sim <= obs + 1e-12).sum()) / (DRAWS + 1)
            upper = (1 + (sim >= obs - 1e-12).sum()) / (DRAWS + 1)
            absolute = (
                (1 + (abs(sim) >= abs(obs) - 1e-12).sum()) / (DRAWS + 1)
                if key.endswith("_effect")
                else ""
            )
            summary.append(
                {
                    "rotation": scheme,
                    "measure": key,
                    "observed": obs,
                    "draws": DRAWS,
                    "mean": sim.mean(),
                    "q025": lo,
                    "q975": hi,
                    "lower_tail": lower,
                    "upper_tail": upper,
                    "absolute_tail": absolute,
                    "same_support_draws": int(equal_support.sum())
                    if key.endswith("_effect")
                    else "",
                    "same_support_absolute_tail": (
                        1 + (abs(sim[equal_support]) >= abs(obs) - 1e-12).sum()
                    )
                    / (1 + equal_support.sum())
                    if key.endswith("_effect")
                    else "",
                    "exact_zero": p0 if key == "flags" else "",
                    "zero_given_support": conditional if key == "flags" else "",
                    "exact_support": pn if key == "scored" else "",
                }
            )
    with (DATA / "moon-timing.csv").open("w", newline="") as f:
        out = csv.DictWriter(f, summary[0], lineterminator="\n")
        out.writeheader()
        out.writerows(summary)


if __name__ == "__main__":
    run()
