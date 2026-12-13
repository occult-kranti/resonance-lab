"""Date screens and paired estimates. Inputs follow docs/protocol.md."""
from __future__ import annotations

from functools import lru_cache

import numpy as np
import pandas as pd
from statsmodels.stats.multitest import multipletests


def numeric(index: pd.DatetimeIndex) -> dict[str, np.ndarray]:
    """Year-level hypotheses are descriptive only."""
    text = index.strftime("%Y%m%d")
    repeat = index.month == index.day
    fibonacci = [1, 2, 3, 5, 8, 13, 21]
    roots = np.array([1 + (int(t)-1) % 9 for t in text])
    return {
        "repeat": repeat,
        **{f"{m}/{m}": repeat & (index.month == m) for m in range(1, 13)},
        "palindrome": np.array([t == t[::-1] for t in text]),
        "fibonacci": index.month.isin(fibonacci) & index.day.isin(fibonacci),
        **{f"root{d}": roots == d for d in range(1, 10)},
        "roots369": np.isin(roots, [3, 6, 9]),
        "same-year-digits": np.array([len(set(t[:4])) == 1 for t in text]),
        "ABAB": np.array([t[:2] == t[2:4] for t in text])
    }


def pairs(values, selected, excluded, design="weekly", phase=None):
    """Return eligible target positions, controls (padding -1), observed differences.

    Values cover every adjacent UTC date, including NaNs on unidentified dates.
    Excluded controls include any dates without exposure metadata.
    """
    finite = np.isfinite(values)
    target = np.flatnonzero(selected & finite)
    valid = finite & ~excluded
    if design in ("weekly", "nonweekly"):
        offsets = np.array([7, 14, 21, 28] if design == "weekly" else [5, 11, 17, 23])
        candidates = target[:, None, None] + offsets[None, :, None] * np.array([-1, 1])
        inside = (candidates >= 0) & (candidates < len(values))
        use = (inside & valid[candidates.clip(0, len(values) - 1)]).all(axis=2)
        controls = np.where(use[:, :, None], candidates, -1).reshape(len(target), 8)
    elif design == "phase" and phase is not None:
        # Each side independently selects the nearest eligible phase analogue.
        controls = np.full((len(target), 2), -1, dtype=int)
        for col, sign in enumerate([-1, 1]):
            test = target[:, None] + sign * np.arange(1, 41)
            inside = (test >= 0) & (test < len(values))
            test = test.clip(0, len(values)-1)
            delta = abs((phase[test] - phase[target, None] + 180) % 360 - 180)
            use = inside & valid[test] & (delta <= 15)
            controls[:, col] = np.where(use.any(axis=1),
                                       test[np.arange(len(target)), use.argmax(axis=1)], -1)
        controls[(controls < 0).any(axis=1)] = -1
    else:
        raise ValueError("Expected weekly, nonweekly, or phase with angle data")
    keep = (controls >= 0).any(axis=1)
    controls = controls[keep]
    target = target[keep]
    averages = np.nanmean(np.where(controls >= 0, values[controls], np.nan), axis=1)
    return target, controls, values[target] - averages


@lru_cache(maxsize=10)
def _block_draws(n_years):
    """Common random numbers across tests with the same number of year blocks."""
    rng = np.random.default_rng(7301)
    draws = rng.integers(n_years, size=(4999, n_years))
    signs = 2 * rng.integers(2, size=(199999, n_years), dtype=np.int8) - 1
    return draws, signs


def estimate(years, difference):
    """Mean across targets with uncertainty from independent year blocks."""
    years, block = np.unique(years, return_inverse=True)
    matched = len(difference)
    out = dict(matched=matched, years=len(years), effect=difference.mean() if matched else None,
               lower=None, upper=None, p=None)
    if len(years) < 10 or matched < 20:
        return out
    sums = np.bincount(block, weights=difference)
    counts = np.bincount(block)
    draws, signs = _block_draws(len(years))
    bootstrap = sums[draws].sum(axis=1) / counts[draws].sum(axis=1)
    out["lower"], out["upper"] = np.quantile(bootstrap, [0.025, 0.975])
    simulated = abs(np.einsum("ij,j->i", signs, sums))
    # Count numeric ties conservatively despite different reduction orders.
    tolerance = np.finfo(float).eps * len(sums) * np.abs(sums).sum()
    out["p"] = (1 + np.sum(simulated >= abs(sums.sum()) - tolerance)) / (1 + len(signs))
    return out


def adjust(frame: pd.DataFrame) -> pd.DataFrame:
    """Apply both corrections once, after assembling the complete test family."""
    adjusted = frame.copy()
    have = adjusted.p.notna()
    for key, method in [("holm", "holm"), ("bh", "fdr_bh")]:
        adjusted[key] = np.nan
        if have.any():
            adjusted.loc[have, key] = multipletests(
                adjusted.loc[have, "p"].astype(float), method=method)[1]
    return adjusted
