"""Verify native gaps and descriptive statistics using independent release readers."""
from pathlib import Path
import json
import pandas as pd
import numpy as np

DATA = Path(__file__).resolve().parents[1] / "data"


def test_span():
    native = pd.read_csv(DATA / "sierra.csv.gz", parse_dates=["timestamp"], index_col=0)
    assert native.index.equals(pd.date_range("2013-03-01","2018-08-15 23:50",freq="10min",tz="UTC"))
    assert native.shape == (1994*144, 14)
    assert native.count().sum() == 3658564
    assert native.iloc[3].NS_f1 == 7.65625
    assert native.iloc[-1].NS_f1 == 7.21875


def test_native_gap_alignment():
    d = pd.read_csv(DATA / "sierra.csv.gz", usecols=["timestamp","NS_f1","EW_f1"],
                    index_col="timestamp", parse_dates=["timestamp"])
    e = pd.read_csv(DATA / "sierra-gaps.csv")
    assert e.id.is_unique
    for component in ["NS","EW","NS+EW"]:
        rows = e[e.channel == component].sort_values("start_utc")
        start, end = pd.to_datetime(rows.start_utc), pd.to_datetime(rows.end_utc)
        assert np.all(start.values[1:] > end.values[:-1])
        assert ((end-start).dt.total_seconds() == rows.seconds).all()
        assert (pd.to_datetime(rows.local_start, utc=True) == start).all()
        assert (pd.to_datetime(rows.local_end, utc=True) == end).all()
        flags = np.zeros(len(d)+1)
        flags[d.index.searchsorted(start)] += 1
        flags[d.index.searchsorted(end)] -= 1
        cols = [s + "_f1" for s in component.split("+")]
        assert np.array_equal(flags.cumsum()[:-1], d[cols].isna().all(axis=1))


def test_daily_counts_and_source_disagreement():
    d = pd.read_csv(DATA / "sierra-missing.csv")
    assert d["NS+EW"].sum() == 19764
    assert d.published_absence.sum() == 19
    assert len(d[d.published_absence & d["NS+EW"].eq(144)]) == 12


def test_hrn_correlations():
    d = pd.read_csv(DATA / "hrn.csv")
    results = json.loads((DATA / "physics-study.json").read_text())["hrn"]
    for name, result in results.items():
        pairs = d[["SR_max",name]].dropna()
        assert len(pairs) == result["pairs"]
        centered = pairs - pairs.groupby(d.date.str[:7]).transform("mean")
        assert np.isclose(result["month_centered"]["r"],np.corrcoef(centered.T)[0,1])


def test_auxiliary_time_mask_and_observations():
    d = pd.read_csv(DATA / "sierra-fit-daily.csv")
    intervals = pd.read_csv(DATA / "sierra-fit-missing.csv")
    assert len(d) == 2133
    assert d.absent.sum() == 17972
    assert intervals.missing_minutes.sum() == d.absent.sum()*10
    for comp in ["NS","EW"]:
        assert (d.absent + d[comp+"_accepted"] + d[comp+"_masked_present"] == 144).all()
        assert (d[comp+"_any_saturation"] <= 144-d.absent).all()
    assert d.loc[d.absent < 144,"date"].iloc[-1] == "2018-12-28"


def test_catalogue_matches_zero_support_days():
    d = pd.read_csv(DATA / "sierra-archive-comparison.csv")
    assert len(d) == 1461
    for comp in ["NS","EW"]:
        assert d[comp].eq(144).equals(d["files_"+comp].eq(0))


def test_amplitude_width_convention_and_daily_ratio():
    m = json.loads((DATA / "sierra-fit-source.json").read_text())
    for comp in ["NS","EW"]:
        assert m[comp]["labels_error_gt_300s"] == 0
        for test in m[comp]["width_tests"]:
            assert test["half_width_median_absolute_error"] < 1e-9
            assert test["full_width_median_absolute_error"] > 0.006
    d = pd.read_csv(DATA/"sierra-fit-daily.csv")
    assert np.isclose(d.NS_Q_isolated1.iloc[0],3.72852797)
    assert d.loc[d.absent == 144,"NS_Q_isolated1"].isna().all()
    # Independent check of the half-power location of an amplitude Lorentzian.
    half_width = 1.58
    delta = half_width*np.sqrt(np.sqrt(2)-1)
    assert np.isclose((1/(1+(delta/half_width)**2))**2,.5)


def test_papers_and_archive():
    entries = json.loads((DATA / "papers.json").read_text())
    assert len({p["url"] for p in entries}) == len(entries) == 16
    assert all(p["status"] and p["note"] and p["authors"] for p in entries)
    s = json.loads((DATA/"sierra-archive.json").read_text())
    assert s["monthly_sensor_archives"] == 48 * 2
    assert s["md5"] == "c8a3b817ad5074ac03efa262129977c4"
