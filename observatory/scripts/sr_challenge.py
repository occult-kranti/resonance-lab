"""Round 4 diagnostic analyses. Preserve the original contrast family unchanged."""
from __future__ import annotations

from itertools import combinations
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .sr_detector import days, score
from .sr_matching import pairs
from .sr_analysis import DATA, context, read_series, write_csv


def exact_signs(years, differences):
    """Enumerate all equally weighted sign assignments, including the observed one."""
    labels = np.unique(years)
    totals = np.array([differences[years == y].sum() for y in labels])
    samples = np.array([0.0])
    for value in totals:
        samples = np.r_[samples+value, samples-value]
    tol = np.finfo(float).eps * len(labels) * np.abs(totals).sum()
    count = int((abs(samples) >= abs(totals.sum()) - tol).sum())
    return dict(assignments=len(samples), extreme=count, exact=count/len(samples),
                positive=int((totals > 0).sum()), negative=int((totals < 0).sum()),
                zero=int((totals == 0).sum()))


def rotation_test(index, values, full, design, observed, n=4999):
    """Rotate full calendar years separately. Keep the original observation span."""
    rng = np.random.default_rng(7301)
    origin = pd.Timestamp(index[0].year, 1, 1, tz="UTC")
    end = pd.Timestamp(index[-1].year, 12, 31, tz="UTC")
    dates = pd.date_range(origin, end)
    exposure = full.reindex(dates).to_numpy()
    if np.isnan(exposure).any():
        raise ValueError("Rotation diagnostic requires all event dates")
    # Positions within each independent year block. Shift exposed dates only.
    years, year_id, nday = np.unique(dates.year, return_inverse=True, return_counts=True)
    start = np.cumsum(nday) - nday
    where = np.flatnonzero(exposure)
    blocks = year_id[where]
    relative = where - start[blocks]
    window = slice((index[0]-origin).days, (index[-1]-origin).days + 1)
    train = np.zeros(len(dates), dtype=bool)
    effects = []
    for offsets in rng.integers(1, nday, size=(n, len(years))):
        train[:] = False
        train[start[blocks] + (relative + offsets[blocks]) % nday[blocks]] = True
        shifted = train[window]
        _, _, d = pairs(values, shifted, shifted, design)
        if len(d):
            effects.append(d.mean())
    tail = int(np.sum(np.abs(effects) >= abs(observed) - 1e-13))
    low, med, high = np.quantile(effects, [.025, .5, .975])
    return dict(rotations=len(effects), tail=tail, tail_fraction=(1+tail)/(1+len(effects)),
                null_lower=low, null_median=med, null_upper=high)


def audit(summary, flags):
    index = pd.date_range(summary.index.min(), summary.index.max())
    frame = summary.reindex(index)
    table = pd.read_csv(DATA / "contrasts.csv")
    formal = table.p.notna().sum()
    rows = []
    for event, outcome, designs in [
        ("Kp >= 5", "level", ["weekly", "nonweekly"]),
        ("Lunar eclipse", "missing_rate", ["weekly"])
    ]:
        y = (frame["median"].where(frame.eligible.eq(True)) if outcome == "level"
             else frame.missing_rate).to_numpy()
        label = flags[event].reindex(index).eq(1).to_numpy()
        for design in designs:
            t, c, diff = pairs(y, label, label, design)
            result = table[(table.event == event) & (table.outcome == outcome) &
                           (table.station == "VER") & (table.channel == "NS") &
                           (table.design == design)].iloc[0]
            assert np.isclose(diff.mean(), result.effect, rtol=1e-8, atol=1e-11)
            exact = exact_signs(index.year.to_numpy()[t], diff)
            rotated = rotation_test(index, y, flags[event], design, diff.mean())
            rows.append(dict(event=event, outcome=outcome, design=design,
                             matched=len(t), nonzero=int((np.abs(diff)>1e-12).sum()),
                             nonzero_targets=int((y[t] != 0).sum()),
                             effect=diff.mean(), mc=result.p, holm=result.holm,
                             **exact, bonferroni=min(1.0, formal*exact["exact"]), **rotated))
    return rows


def regression(frame, add_support=False, lags=28):
    """Calendar-day HAC sandwich. Missing dates have zero score contribution."""
    year = pd.get_dummies(frame.index.year, drop_first=True, dtype=float)
    month = pd.get_dummies(frame.index.month, drop_first=True, dtype=float)
    columns = ["kp", "flux"] + (["support"] if add_support else [])
    X = np.column_stack([np.ones(len(frame)), frame[columns].to_numpy(dtype=float), year, month])
    y = frame["level"].to_numpy()
    use = np.isfinite(y) & np.isfinite(X).all(axis=1)
    A, b = X[use], y[use]
    coef, _, rank, _ = np.linalg.lstsq(A, b, rcond=None)
    residuals = b - A @ coef
    influence = np.zeros(len(y))
    influence[use] = np.linalg.pinv(A)[1] * residuals
    variance = influence @ influence
    for h in range(1, lags+1):
        taper = 1 - h/(lags+1)
        variance += 2*taper*(influence[:-h] @ influence[h:])
    se = np.sqrt(variance)
    return dict(support=add_support, dates=len(y), observed=len(b), exposed=int(A[:, 1].sum()),
                columns=A.shape[1], rank=rank, coefficient=coef[1], standard_error=se,
                low=coef[1]-1.96*se, high=coef[1]+1.96*se)


def weekly_lags(station, channel, frame, kp):
    """Require all 24 hours scored for target and both members of a pair."""
    select = [("all", frame)]
    if station == "VER":
        select += [("through 2011", frame[frame.index.year < 2012]),
                   ("from 2012", frame[frame.index.year >= 2012])]
    if station == "SN":
        # Added after the thesis review identified lower quality after February 2017.
        select += [("through Feb 2017", frame[frame.index < "2017-03-01"]),
                   ("from Mar 2017", frame[frame.index >= "2017-03-01"])]
    for period, block in select:
        y = block.level.where(block.scored == 24).to_numpy()
        for lag in (-7, -3, -1, 0, 1, 3, 7):
            shifted = kp.reindex(block.index - pd.Timedelta(days=lag)).to_numpy()
            target, controls, d = pairs(y, shifted == 1, shifted != 0)
            yield dict(station=station, channel=channel, period=period, lag=lag,
                       eligible=np.isfinite(y).sum(), targets=(shifted == 1).sum(),
                       matched=len(target), pairs=(controls >= 0).sum()//2, effect=d.mean())


def overlaps(records):
    """Positive shift means compare station A at t to station B at t + shift."""
    rows = []
    for channel in ["NS", "EW"]:
        for first, second in combinations(["VER", "SOU", "SN"], 2):
            a = records[first, channel]
            for lag in (-7, -1, 0, 1, 7):
                b = records[second, channel].shift(freq=pd.Timedelta(days=-lag))
                shared = a.index.intersection(b.index)
                x, y = a.reindex(shared), b.reindex(shared)
                scored = x.z.notna() & y.z.notna()
                missing = x.value.isna() & y.value.isna()
                flagged = x.flag & y.flag & scored
                same = flagged & (np.sign(x.z) == np.sign(y.z))
                high, low = same & (x.z > 0), same & (x.z < 0)
                rows.append(dict(first=first, second=second, channel=channel, lag=lag,
                                 acquired=len(shared), simultaneous_missing=missing.sum(),
                                 scored=scored.sum(), flagged_a=(x.flag & scored).sum(),
                                 flagged_b=(y.flag & scored).sum(),
                                 high=high.sum(), low=low.sum(), opposite=(flagged & ~same).sum(),
                                 same=same.sum(), same_per_10000=same.sum()*1e4/scored.sum()))
    return rows


def build():
    _, source = context()
    flags = source["space"]
    space = json.loads((DATA / "space.json").read_text())
    column = space["fields"].index("f107")
    flux = pd.Series({pd.Timestamp(date, tz="UTC"): fields[column]
                      for date, fields in space["days"].items()})
    records, lags, fits = {}, [], []
    for record in read_series():
        station, channel = record.station, record.channel
        if station not in ("VER", "SOU", "SN") or record.metric != "frequency" or record.mode != 1:
            continue
        scored = records[station, channel] = score(record.values, "h")
        summary = days(scored, "h")
        if (station, channel) == ("VER", "NS"):
            tests = audit(summary, flags)
        frame = summary.reindex(pd.date_range(summary.index.min(), summary.index.max()))
        frame["level"] = frame["median"].where(frame.eligible.eq(True))
        frame["kp"] = flags["Kp >= 5"]
        frame["flux"] = flux
        frame["support"] = frame.coverage
        lags.extend(weekly_lags(station, channel, frame, flags["Kp >= 5"]))
        for add in [False, True]:
            fits.append(dict(station=station, channel=channel, **regression(frame, add)))
    for name, rows in [("challenge", tests), ("kp-lags", lags), ("kp-regression", fits),
                       ("overlap", overlaps(records))]:
        write_csv(pd.DataFrame(rows), DATA / f"{name}.csv")


if __name__ == "__main__":
    build()
