"""Retrospective single-series quality and modified z-scores. See docs/protocol.md.

Every input row represents a documented expected slot, NaN a documented gap.
A missing row means unknown coverage. Never infer archive coverage by reindexing.
"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd


def _grid(s: pd.Series, cadence: str) -> pd.Timedelta:
    if not isinstance(s, pd.Series) or not isinstance(s.index, pd.DatetimeIndex):
        raise TypeError("Pass one Series indexed by UTC slot start")
    if cadence not in ("h", "D", "30min"):
        raise ValueError("Expected a known hourly (h) daily (D) or half-hourly (30min) grid")
    i = s.index
    if not len(i) or i.hasnans or str(i.tz) != "UTC":
        raise ValueError("Expected at least one timestamp in UTC")
    if not (i.is_unique and i.is_monotonic_increasing and i.equals(i.floor(cadence))):
        raise ValueError("Grid must be aligned, unique and increasing")
    return pd.Timedelta('30min') if cadence == '30min' else pd.Timedelta(1, unit=cadence)


def half_hourly(s: pd.Series):
    """Retain documented native slots for gap accounting, aggregate for scoring only."""
    _grid(s, "30min")
    invalid = np.isinf(s)
    raw = pd.DataFrame(dict(value=s.mask(invalid),
                            status=np.select([invalid, s.isna()], ["invalid", "missing"],
                                             default="valid")), index=s.index)
    hour = raw.groupby(s.index.floor("h")).value
    return raw, hour.median().where(hour.count() >= 1)


def score(s: pd.Series, cadence: str, *, invalid: pd.Series | None = None,
          radius: int = 28, threshold: float = 3.5, minimum: int = 20) -> pd.DataFrame:
    """Score against surrounding days, same UTC hour. Never fill an unavailable slot."""
    if cadence == "30min":
        raise ValueError("Aggregate subhourly observations to hourly medians before scoring")
    step = _grid(s, cadence)
    if not (isinstance(radius, int) and radius > 0 and isinstance(minimum, int)
            and minimum > 0 and np.isfinite(threshold) and threshold > 0):
        raise ValueError("Expected a positive radius, minimum and threshold")
    if invalid is not None and (not invalid.index.equals(s.index)
                                or invalid.isna().any() or invalid.dtype != bool):
        raise ValueError("Supply aligned boolean invalid flags")
    x = s.to_numpy(dtype=float, na_value=np.nan, copy=True)
    bad = np.isinf(x)
    if invalid is not None:
        bad |= invalid.to_numpy()
    x[bad] = np.nan
    # Reindex only a scratch array for lag arithmetic. Undocumented slots
    # cannot become scored observations or events in the returned frame.
    stride = pd.Timedelta(days=1) // step
    offset = ((s.index - s.index[0]) // step).to_numpy()
    grid = np.full(offset[-1] + 1 + 2 * radius * stride, np.nan)
    grid[offset + radius * stride] = x
    windows = np.lib.stride_tricks.sliding_window_view(
        grid, 2 * radius * stride + 1)[:, ::stride]
    count = np.empty(len(s), dtype=int)
    center = np.empty(len(s))
    mad = np.empty(len(s))
    for start in range(0, len(s), 8192):
        part = slice(start, start + 8192)
        # Integer-array indexing copies these windows before masking the center.
        sample = windows[offset[part]]
        sample[:, radius] = np.nan
        count[part] = np.isfinite(sample).sum(axis=1)
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", "All-NaN slice encountered", RuntimeWarning)
            center[part] = np.nanmedian(sample, axis=1)
            mad[part] = np.nanmedian(np.abs(sample - center[part, None]), axis=1)
    z = np.divide(x - center, 1.4826 * mad, out=np.full_like(x, np.nan),
                  where=(count >= minimum) & (mad > 0))
    status = np.select([bad, np.isnan(x), z > threshold, z < -threshold],
                       ["invalid", "missing", "high", "low"], default="valid")
    return pd.DataFrame(dict(value=x, status=status, comparators=count, baseline=center,
                             mad=mad, z=z, flag=np.abs(z) > threshold), index=s.index)


def days(slots: pd.DataFrame, cadence: str) -> pd.DataFrame:
    """Describe all days, exposing separate denominators and eligibility."""
    if cadence == "30min":
        raise ValueError("Use hourly aggregate scores for eligibility")
    _grid(slots.value, cadence)
    dt = slots.index.normalize()
    frame = slots.assign(missing=slots.status.eq("missing"), invalid=slots.status.eq("invalid"),
                         bin=np.where(slots.z.notna(), slots.index.hour // 6, np.nan))
    out = frame.groupby(dt).agg(expected=("value", "size"), valid=("value", "count"),
                                missing=("missing", "sum"), invalid=("invalid", "sum"),
                                scored=("z", "count"), bins=("bin", "nunique"),
                                flags=("flag", "sum"), median=("value", "median"),
                                mean=("value", "mean"), minimum=("value", "min"),
                                maximum=("value", "max"), sd=("value", "std"))
    target = 1 if cadence == "D" else 24
    full = out.expected == target
    out["eligible"] = full & ((out.valid == 1) if cadence == "D" else
                              ((out.scored >= 20) & (out.bins == 4)))
    out["flag_rate"] = (out["flags"] / out.scored).where(out.eligible)
    out["coverage"] = out.valid / out.expected
    out["missing_rate"] = (out.missing / out.expected).where(full)
    return out


def episodes(slots: pd.DataFrame, cadence: str, *, local_zone: str | None = None) -> pd.DataFrame:
    """Contiguous missing, invalid, high or low slots with half-open bounds.

    Censoring denotes an adjacent undocumented slot. Neighboring valid timestamps
    refer to the acquired series only and may be separated by archive boundaries.
    """
    step = _grid(slots.value, cadence)
    dt = slots.index
    consecutive = np.r_[False, (dt[1:] - dt[:-1]) == step, False]
    changes = slots.status.ne(slots.status.shift()).to_numpy()
    start = np.flatnonzero(changes | ~consecutive[:-1])
    stop = np.r_[start[1:], len(dt)]
    keep = slots.status.to_numpy()[start] != "valid"
    start, stop = start[keep], stop[keep]
    valid = dt.to_series().where(slots.value.notna())
    seconds = (stop - start) * int(step.total_seconds())
    out = pd.DataFrame(dict(status=slots.status.to_numpy()[start], start=dt[start],
                            end=dt[stop-1] + step, seconds=seconds, minutes=seconds / 60,
                            hours=seconds / 3600, days=seconds / 86400,
                            left_censored=~consecutive[start], right_censored=~consecutive[stop],
                            previous=valid.ffill().shift().array[start],
                            next=valid.bfill().shift(-1).array[stop-1]))
    if local_zone:
        out["local_start"] = out.start.dt.tz_convert(local_zone)
        out["local_end"] = out.end.dt.tz_convert(local_zone)
    return out
