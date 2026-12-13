"""Reconcile every published series against native support and the episode ledger."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

BASE = Path(__file__).resolve().parents[1] / "data"


def test_sierra_grid():
    raw = pd.read_csv(BASE / "sierra.csv.gz", index_col="timestamp")
    hourly = pd.read_csv(BASE / "sierra-hourly.csv", index_col="timestamp")
    assert raw.shape == (1994*144, 14) and hourly.shape == (1994*24, 14)
    dt = pd.date_range("2013-03-01", periods=1994*144, freq="10min", tz="UTC")
    assert pd.to_datetime(raw.index, utc=True).equals(dt)
    assert raw.index[::6].equals(hourly.index) and raw.columns.equals(hourly.columns)
    blocks = raw.to_numpy().reshape(-1, 6, 14)
    result = np.full(hourly.shape, np.nan)
    valid = np.isfinite(blocks).sum(axis=1) >= 3
    result[valid] = np.nanmedian(blocks.transpose(0, 2, 1)[valid], axis=1)
    np.testing.assert_allclose(result, hourly.to_numpy(), atol=1e-8, rtol=1e-8, equal_nan=True)


def test_ledger_reconciliation():
    events = pd.read_csv(BASE / "episodes.csv")
    assert events.id.is_unique
    utc = {k: pd.to_datetime(events[k], utc=True) for k in ("start", "end")}
    assert ((utc["end"] - utc["start"]).dt.total_seconds() == events.seconds).all()
    for name in utc:
        assert pd.to_datetime(events["local_"+name], utc=True).equals(utc[name])
    periods = pd.read_csv(BASE / "availability.csv")
    total = periods[periods.period == "all"]
    scores = pd.read_csv(BASE / "scores.csv")
    assert abs(scores.z).min() > 3.5
    np.testing.assert_allclose(scores.z, (scores.value-scores.baseline)/scores.scale, rtol=1e-6)
    assert len(scores) == total["flags"].sum()
    for row in total.itertuples():
        sub = events[(events.station == row.station) & (events.channel == row.channel) &
                     (events.metric == row.metric) & (events["mode"] == row.mode)]
        assert sub.loc[sub.status == "missing", "seconds"].sum() == row.missing_seconds
        duration = 86400 if row.station == "HRN" else 3600
        assert sub.loc[sub.status.isin(["high", "low"]), "seconds"].sum() == row.flags*duration


def test_complete_adjustment_family():
    frame = pd.read_csv(BASE / "contrasts.csv")
    formal = frame.p.notna()
    assert formal.equals((frame.matched >= 20) & (frame.years >= 10))
    for col in ["p", "holm", "bh"]:
        assert frame[col].notna().equals(formal)
        assert frame.loc[formal, col].between(0, 1).all()
    order = frame[formal].sort_values("p")
    m = len(order)
    i = np.arange(m)
    holm = np.minimum(1., np.maximum.accumulate(order.p.to_numpy()*(m-i)))
    bh = np.minimum(1., np.minimum.accumulate((order.p.to_numpy()*m/(i+1))[::-1])[::-1])
    assert order.holm.to_numpy() == pytest.approx(holm)
    assert order.bh.to_numpy() == pytest.approx(bh)
