"""Export event explorer traces. Run python -m scripts.hourly_profiles after sr_analysis.

Filenames are zero-based positions in days.json. Each key is an acquired UTC date.
The three arrays are readings, comparator medians and robust z-scores in that order.
The median may describe a sparse comparison sample. Only the scoring rule decides
if a z-score exists. HRN represents a daily peak with a single reporting slot.
NCK uses hourly medians here, retaining half-hour support in the daily summaries.
"""

from __future__ import annotations

import gzip
import io
import json

import numpy as np
import pandas as pd

from .sr_analysis import DATA, Record, read_series
from .sr_detector import half_hourly, score


def profile(record: Record, daily: dict) -> dict:
    """Use the primary detector without recomputing the sensitivity screens."""
    if any(daily[key] != value for key, value in record.header.items()):
        raise ValueError(f"Unexpected series in daily index for {record.header}")
    cadence = "D" if record.cadence == "D" else "h"
    values = record.values
    if record.cadence == "30min":
        _, values = half_hourly(values)
    slots = score(values, cadence)

    keys = [row[0] for row in daily["dates"]]
    width = 1 if cadence == "D" else 24
    expected = pd.to_datetime(keys, utc=True).repeat(width)
    expected += pd.to_timedelta(np.tile(np.arange(width), len(keys)), unit="h")
    if not slots.index.equals(expected):
        raise ValueError(f"Trace grid disagrees with days.json for {record.header}")

    # No rounding across the strict 3.5 threshold. Preserve floating-point
    # precision, map unavailable fields to JSON null and leave unknown days out.
    array = slots[["value", "baseline", "z"]].to_numpy()
    traces = array.reshape(len(keys), width, 3).transpose(0, 2, 1)
    counts = np.isfinite(traces[:, 2]).sum(axis=1)
    flags = (np.abs(traces[:, 2]) > 3.5).sum(axis=1)
    if not np.array_equal(
        np.column_stack([counts, flags]), [r[5:7] for r in daily["dates"]]
    ):
        raise ValueError(f"Scored or flagged counts disagree for {record.header}")
    return dict(
        zip(keys, np.where(np.isfinite(traces), traces, None).tolist(), strict=True)
    )


def compress(payload: dict) -> bytes:
    """Avoid timestamps and filenames in the gzip header for repeatable exports."""
    raw = json.dumps(payload, allow_nan=False, separators=(",", ":")).encode()
    encoded = io.BytesIO()
    with gzip.GzipFile(fileobj=encoded, mode="wb", mtime=0, compresslevel=6) as out:
        out.write(raw)
    return encoded.getvalue()


def build():
    daily = json.loads((DATA / "days.json").read_text())
    # Match by metadata even when the display order changes.
    series = {tuple(record.header.items()): record for record in read_series()}
    payloads = []
    for i, item in enumerate(daily):
        identity = tuple(
            (key, item[key]) for key in ("station", "channel", "mode", "metric")
        )
        record = series.pop(identity)
        traces = profile(record, item)
        payloads.append(compress(traces))
        print(
            i,
            *record.header.values(),
            len(traces),
            "dates",
            len(payloads[-1]),
            "bytes",
            flush=True,
        )
    if series:
        raise ValueError("Some source series are absent from days.json")

    directory = DATA / "traces"
    directory.mkdir(exist_ok=True)
    for index, body in enumerate(payloads):
        (directory / f"{index}.json.gz").write_bytes(body)
    print(len(payloads), "series", sum(map(len, payloads)), "bytes")


if __name__ == "__main__":
    build()
