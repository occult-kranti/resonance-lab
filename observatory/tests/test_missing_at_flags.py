"""Synthetic edge cases and independent checks against raw inputs and ledgers."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from scripts.missing_at_flags import compare, locate

DATA = Path(__file__).resolve().parents[1] / "data"


def row(records, scope="joint", shift=0, tail="both"):
    return next(
        q
        for q in records
        if q["scope"] == scope and q["x_shift_days"] == shift and q["y_tail"] == tail
    )


def test_missing_slot_is_different_from_undocumented_or_unscored():
    t = pd.date_range("2020-01-01", periods=8, tz="UTC", freq="h")
    y = pd.DataFrame(
        {"hz": 7.8, "z": [4.0, -4.0, 3.5, -3.5, np.nan, 0.0, 5.0, 0.0]}, index=t
    )
    x = pd.DataFrame({"hz": [np.nan, 7.0, np.nan, 7.0, np.nan, 7.0]}, index=t[:6])
    records, evidence = compare(x, y)
    joint = row(records)
    assert joint["y_scored"] == 5
    assert joint["y_flagged"] == 2 and joint["y_unflagged"] == 3
    assert joint["fraction_flagged"] == 0.5
    assert joint["fraction_unflagged"] == pytest.approx(1 / 3)
    assert joint["difference_pp"] == pytest.approx(100 / 6)
    assert row(records, tail="high")["fraction_flagged"] == 1
    assert row(records, tail="low")["fraction_flagged"] == 0
    assert row(records, "common")["difference_pp"] is None
    assert evidence.index.tolist() == [t[0]] and not evidence.on_common_grid.any()


def test_displacement_convention_and_same_anchors():
    t = pd.date_range("2020-01-01", periods=20, tz="UTC")
    y = pd.DataFrame({"hz": 7.8, "z": [4.0, 0.0, 4.0]}, index=t[[7, 10, 12]])
    x = pd.DataFrame({"hz": 7.9}, index=t).drop(t[19])
    x.loc[t[8], "hz"] = np.nan
    x.loc[t[9], "hz"] = np.nan
    records, _ = compare(x, y)
    assert row(records)["y_flagged"] == 2
    for d in (-7, -1, 0, 1, 7):
        common = row(records, "common", d)
        assert common["y_flagged"] == common["y_unflagged"] == 1
    assert row(records, "common", 1)["difference_pp"] == 100
    assert row(records, "common", -1)["difference_pp"] == -100
    assert row(records, "common", 0)["difference_pp"] == 0


def test_empty_reference_and_impossible_flag():
    t = pd.date_range("2020-01-01", periods=2, tz="UTC")
    y = pd.DataFrame({"hz": 7.8, "z": [4.0, -4.0]}, index=t)
    records, evidence = compare(y, y)
    assert evidence.empty
    assert row(records)["fraction_unflagged"] is None
    assert row(records)["difference_pp"] is None
    y.loc[t[1], "hz"] = np.nan
    with pytest.raises(ValueError, match="cannot have a score"):
        compare(y, y)


def test_ledger_half_open_bounds():
    t = pd.date_range("2022-01-01", periods=3, tz="UTC")
    ledger = pd.DataFrame(
        {
            "station": "SN",
            "channel": "EW",
            "status": "missing",
            "id": ["A", "B"],
            "start": t[:-1],
            "end": t[1:],
        }
    )
    assert locate(ledger, "SN", "EW", True, t[:2]).tolist() == ["A", "B"]
    with pytest.raises(ValueError, match="no corresponding"):
        locate(ledger, "SN", "EW", True, t[-1:])


def test_archived_counts_from_independent_slot_lookup():
    """Use the raw readings, daily scored denominators and flag ledger.

    Calendar shifts preserve the UTC hour. Hence a documented X date can be
    matched to a whole Y day with its independently published scored count.
    """
    import json
    from statistics import median

    from scripts.verify_overlap import HOUR, START, hour, stamps

    contrasts = pd.read_csv(DATA / "missing-at-flags.csv")
    detail = pd.read_csv(DATA / "missing-at-flags-hours.csv")
    flags = pd.read_csv(DATA / "scores.csv")
    flags = flags[(flags.metric == "frequency") & (flags["mode"] == 1)]
    docs = json.loads((DATA / "days.json").read_text())
    complete = {
        (s["station"], s["channel"]): {
            hour(r[0] + "T00:00+00:00"): r[5] for r in s["dates"]
        }
        for s in docs
        if s["metric"] == "frequency" and s["mode"] == 1
    }
    raw = stamps()
    assert len(contrasts) == 12 * 6 * 3
    all_rows = contrasts[contrasts.y_tail == "both"]
    seen = set()
    for (xs, ys, ch), data in all_rows.groupby(["x_station", "y_station", "channel"]):
        x, y = raw[xs, ch], raw[ys, ch]
        missing_x = {t for t, v in x.items() if v is None}
        flagged_y = {
            hour(label)
            for label in flags.loc[
                (flags.station == ys) & (flags.channel == ch), "start"
            ]
        }
        for r in data.itertuples():
            shifts = [0] if r.scope == "joint" else [-168, -24, 0, 24, 168]
            anchors = {d for d in complete[ys, ch] if all(d + h in x for h in shifts)}
            assert r.y_scored == sum(complete[ys, ch][d] for d in anchors)
            flags_in_span = {t for t in flagged_y if t - t % 24 in anchors}
            assert len(flags_in_span) == r.y_flagged
            missing = {t - 24 * r.x_shift_days for t in missing_x}
            overlap = missing & flags_in_span
            assert len(overlap) == r.x_missing_flagged
            if r.scope == "joint":
                seen.update(
                    (xs, ys, ch, (START + t * HOUR).isoformat()) for t in overlap
                )
            count = 0
            for t in missing - flagged_y:
                if t - t % 24 not in anchors or y.get(t) is None:
                    continue
                sample = [
                    v
                    for i in range(-28, 29)
                    if i and (v := y.get(t + 24 * i)) is not None
                ]
                if len(sample) >= 20:
                    center = median(sample)
                    count += median(abs(v - center) for v in sample) > 0
            assert count == r.x_missing_unflagged
            expected = 100 * (
                len(overlap) / len(flags_in_span)
                - count / (r.y_scored - len(flags_in_span))
            )
            assert r.difference_pp == pytest.approx(expected)
    assert len(detail) == len(seen)
    assert (
        set(zip(detail.x_station, detail.y_station, detail.channel, detail.utc_label))
        == seen
    )
    ledger = pd.read_csv(DATA / "episodes.csv").set_index("id")
    for side in ["x_gap_id", "y_flag_id"]:
        events = ledger.loc[detail[side]]
        assert np.all(events.start.to_numpy() <= detail.utc_label.to_numpy())
        assert np.all(events.end.to_numpy() > detail.utc_label.to_numpy())


def test_evidence_quality_and_directional_subsets():
    details = pd.read_csv(DATA / "missing-at-flags-hours.csv")
    for side in ("x", "y"):
        is_sn = details[side + "_station"] == "SN"
        cols = details[side + "_chart_columns"]
        support = details[side + "_sn_native_support"]
        assert cols.isna().equals(is_sn)
        assert support.notna().equals(is_sn)
        if side == "x":
            assert cols.dropna().between(0, 10).all()
            assert support.dropna().between(0, 2).all()
        else:
            assert (cols.dropna() >= 11).all()
            assert support.dropna().between(3, 6).all()
    assert details.x_sn_alternate_absent.dropna().between(0, 6).all()
    assert details.x_sn_alternate_absent.notna().equals(details.x_station.eq("SN"))
    assert details.y_z.abs().gt(3.5).all()
    table = pd.read_csv(DATA / "missing-at-flags.csv")
    keys = ["x_station", "y_station", "channel"]
    for direction, group in table.groupby(keys):
        common = group[group.scope == "common"]
        assert set(common.x_shift_days) == {-7, -1, 0, 1, 7}
        assert common.groupby("y_tail").y_flagged.nunique().eq(1).all()
        assert common.y_unflagged.nunique() == 1
        for (_, _), rows in group.groupby(["scope", "x_shift_days"]):
            totals = rows.set_index("y_tail")
            assert rows.y_unflagged.nunique() == rows.x_missing_unflagged.nunique() == 1
            for name in ["y_flagged", "x_missing_flagged"]:
                assert (
                    totals.at["both", name]
                    == totals.at["high", name] + totals.at["low", name]
                )
        same = details[(details[keys] == direction).all(axis=1)]
        for mode in ["common", "joint"]:
            subset = same[same.on_common_grid] if mode == "common" else same
            target = group[(group.scope == mode) & (group.x_shift_days == 0)].set_index(
                "y_tail"
            )
            assert target.at["high", "x_missing_flagged"] == (subset.y_z > 3.5).sum()
            assert target.at["low", "x_missing_flagged"] == (subset.y_z < -3.5).sum()
