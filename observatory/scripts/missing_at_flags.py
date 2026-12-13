"""Directional conditional missingness, following docs/missing-at-flags.md.

Run python -m scripts.missing_at_flags after scripts.hourly_profiles. X is the
station with possible missing readings. Y supplies an independently scored flag.
"""

from __future__ import annotations

import gzip
import json
from itertools import permutations
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path("data")
STATIONS = ("VER", "SOU", "SN")
OFFSETS = (-7, -1, 0, 1, 7)
THRESHOLD = 3.5


def inputs():
    """Read only documented dates and retain every slot on each such date."""
    result = {}
    for i, series in enumerate(json.loads((DATA / "days.json").read_text())):
        if (
            series["station"] not in STATIONS
            or series["metric"] != "frequency"
            or series["mode"] != 1
        ):
            continue
        with gzip.open(DATA / "traces" / f"{i}.json.gz") as source:
            trace = json.load(source)
        if list(trace) != [row[0] for row in series["dates"]]:
            raise ValueError("Trace dates disagree with the daily archive")
        times = pd.to_datetime(list(trace), utc=True).repeat(24)
        times += pd.to_timedelta(np.tile(np.arange(24), len(trace)), unit="h")
        array = np.asarray(list(trace.values()), float)
        if array.shape != (len(trace), 3, 24):
            raise ValueError("Expected hourly observation, reference and score arrays")
        if not times.is_unique or not times.is_monotonic_increasing:
            raise ValueError("Timestamps must be unique and sorted")
        station = series["station"]
        channel = series["channel"]
        result[station, channel] = pd.DataFrame(
            {"hz": array[:, 0].ravel(), "z": array[:, 2].ravel()}, index=times
        )
    return result


def summarize(missing, y_z, selected):
    """Selected Y tail and common nonflag comparator, using the same time grid."""
    reference = y_z.abs() <= THRESHOLD
    n = int(selected.sum())
    m = int(reference.sum())
    hit = selected & missing
    a, b = int(hit.sum()), int((missing & reference).sum())
    p = a / n if n else None
    q = b / m if m else None
    return {
        "y_scored": len(y_z),
        "y_flagged": n,
        "x_missing_flagged": a,
        "fraction_flagged": p,
        "y_unflagged": m,
        "x_missing_unflagged": b,
        "fraction_unflagged": q,
        "difference_pp": 100 * (p - q) if n and m else None,
        "flagged_dates": y_z.index[selected].normalize().nunique(),
        "overlap_dates": y_z.index[hit].normalize().nunique(),
    }


def compare(x, y):
    """Anchor to Y(t). Compare X(t + offset), retaining nulls as missing."""
    if (y.z.notna() & y.hz.isna()).any():
        raise ValueError("Y cannot have a score without an observed reading")
    # Look up documentation independently of the observation mask. Reindexing
    # first would conflate an unacquired chart and an absent value within one.
    common = y.index.intersection(x.index)
    target = y.loc[common]
    scored = target[target.z.notna()]
    coverage = np.ones(len(scored), dtype=bool)
    for d in OFFSETS:
        coverage &= (scored.index + pd.Timedelta(days=d)).isin(x.index)

    rows = []
    for scope, anchors, shifts in [
        ("joint", scored, (0,)),
        ("common", scored.loc[coverage], OFFSETS),
    ]:
        for d in shifts:
            displaced = anchors.index + pd.Timedelta(days=d)
            missing = pd.Series(
                x.loc[displaced, "hz"].isna().to_numpy(), index=anchors.index
            )
            z = anchors.z
            masks = {
                "both": z.abs() > THRESHOLD,
                "high": z > THRESHOLD,
                "low": z < -THRESHOLD,
            }
            for label, selected in masks.items():
                rows.append(
                    dict(
                        scope=scope,
                        x_shift_days=d,
                        y_tail=label,
                        **summarize(missing, z, selected),
                    )
                )
    direct = scored.loc[(scored.z.abs() > THRESHOLD) & x.loc[scored.index, "hz"].isna()]
    evidence = direct.rename(columns={"hz": "y_hz", "z": "y_z"}).copy()
    evidence["on_common_grid"] = direct.index.isin(scored.index[coverage])
    return rows, evidence


def locate(ledger, station, channel, missing, times):
    """Resolve every overlap against archived half-open episodes."""
    sub = ledger[
        (ledger.station == station)
        & (ledger.channel == channel)
        & (ledger.status.eq("missing") == missing)
    ]
    intervals = pd.IntervalIndex.from_arrays(sub.start, sub.end, closed="left")
    which = intervals.get_indexer(times)
    if (which < 0).any():
        raise ValueError("An overlap has no corresponding episode")
    return sub.id.to_numpy()[which]


def annotate_support(detail):
    """Identify how much source support remains in each selected overlap hour.

    For the Spanish station, the alternate-product count is about the presence
    of time labels only. It does not imply acceptance of a spectral fit.
    """
    polar = pd.read_csv(
        DATA / "polar.csv", usecols=["station", "channel", "date", "hour", "columns"]
    )
    polar["stamp"] = pd.to_datetime(polar.date, utc=True) + pd.to_timedelta(
        polar.hour, unit="h"
    )
    supported = polar.set_index(["station", "channel", "stamp"])["columns"]
    native = pd.read_csv(
        DATA / "sierra.csv.gz", usecols=["timestamp", "NS_f1", "EW_f1"]
    )
    dt = pd.to_datetime(native.pop("timestamp"), utc=True)
    counts = native.groupby(dt.dt.floor("h")).count()
    excluded = pd.read_csv(DATA / "sierra-fit-missing.csv")
    absent = pd.IntervalIndex.from_arrays(
        pd.to_datetime(excluded.start_utc, utc=True),
        pd.to_datetime(excluded.end_utc, utc=True),
        closed="left",
    )
    for side in ["x", "y"]:
        cols, valid = [], []
        for t, station, ch in zip(
            detail.index, detail[side + "_station"], detail.channel
        ):
            cols.append(None if station == "SN" else supported.loc[station, ch, t])
            valid.append(counts.loc[t, ch + "_f1"] if station == "SN" else None)
        detail[side + "_chart_columns"] = pd.array(cols, dtype="Int64")
        detail[side + "_sn_native_support"] = pd.array(valid, dtype="Int64")
    detail["x_sn_alternate_absent"] = pd.array(
        [
            int(
                (
                    absent.get_indexer(pd.date_range(t, periods=6, freq="10min")) >= 0
                ).sum()
            )
            if station == "SN"
            else None
            for t, station in zip(detail.index, detail.x_station)
        ],
        dtype="Int64",
    )


def build():
    records = inputs()
    ledger = pd.read_csv(DATA / "episodes.csv")
    ledger = ledger[(ledger.metric == "frequency") & (ledger["mode"] == 1)].copy()
    for col in ["start", "end"]:
        ledger[col] = pd.to_datetime(ledger[col], utc=True)
    estimates, overlaps = [], []
    for channel in ["NS", "EW"]:
        for x, y in permutations(STATIONS, 2):
            labels = {"x_station": x, "y_station": y, "channel": channel}
            rows, evidence = compare(records[x, channel], records[y, channel])
            estimates.extend({**labels, **row} for row in rows)
            evidence["x_gap_id"] = locate(ledger, x, channel, True, evidence.index)
            evidence["y_flag_id"] = locate(ledger, y, channel, False, evidence.index)
            overlaps.append(evidence.assign(**labels))

    table = pd.DataFrame(estimates)
    detail = pd.concat(overlaps).sort_index(kind="stable")
    annotate_support(detail)
    detail.index = detail.index.map(lambda t: t.isoformat())
    table.to_csv(DATA / "missing-at-flags.csv", index=False, float_format="%.12g")
    detail.rename_axis("utc_label").to_csv(DATA / "missing-at-flags-hours.csv")
    print(
        len(table),
        "contrasts and",
        len(detail),
        "overlapping pair-component hour records",
    )


if __name__ == "__main__":
    build()
