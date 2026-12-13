"""Rank ledger slots, preserving independent denominator choices."""
from pathlib import Path

import numpy as np
import pandas as pd


DATA = Path(__file__).resolve().parents[1] / "data"


def test_rankings_dont_count_unavailable_archive_dates():
    ranks = pd.read_csv(DATA / "reliability.csv")
    assert not ranks.duplicated(["station", "channel", "mode", "metric"]).any()
    assert np.allclose(ranks.coverage, ranks.valid/ranks.expected)
    assert np.allclose(ranks.missing_slot_hours, ranks.missing*ranks.reporting_minutes/60)
    for cadence, frame in ranks.groupby("reporting_minutes"):
        assert frame.coverage.is_monotonic_decreasing
        assert (frame.expected == frame.dates*1440/cadence).all()
    assert ranks.loc[ranks.station == "HRN", "peak_missing_hours"].isna().all()


def test_pair_denominators_and_exported_intervals():
    table = pd.read_csv(DATA / "overlap-ranked.csv")
    ledger = pd.read_csv(DATA / "simultaneous.csv")
    assert np.allclose(table.missing_per_10000, table.simultaneous_missing*10000/table.acquired)
    assert np.allclose(table.same_per_10000, table.same*10000/table.scored)
    for item in table.itertuples():
        pair = ledger[(ledger["first"] == item.first) & (ledger.second == item.second)
                      & (ledger.channel == item.channel)]
        for key in ("high", "low", "opposite", "missing"):
            count = item.simultaneous_missing if key == "missing" else getattr(item, key)
            assert (pair.status == key).sum() == count
