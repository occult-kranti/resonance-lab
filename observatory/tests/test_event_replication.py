"""Audit the browser summary against the earlier analysis and Python pair matcher."""

from __future__ import annotations

import gzip
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from scripts.sr_matching import numeric, pairs

DATA = Path(__file__).resolve().parents[1] / "data"
COHORTS = {
    ("Christian", "Christmas"),
    ("Lunar cycle", "Full Moon"),
    ("Lunar cycle", "New Moon"),
    ("Repeated dates", "All repeated dates"),
    ("Solar flares", "All M and X flares"),
    ("Planetary alignments", "All cluster onsets"),
}
FIELDS = ("station", "channel", "mode", "metric")


def read(name):
    return json.loads((DATA / name).read_text())


@pytest.fixture(scope="module")
def book():
    with gzip.open(DATA / "event-book.json.gz") as source:
        return json.load(source)


@pytest.fixture(scope="module")
def summary():
    return pd.read_csv(DATA / "event-summary.csv")


def test_daily_summary_partition_and_complete_series(book, summary):
    keys = {(event["group"], event["label"]) for event in book["events"]}
    records = read("days.json")
    series = {" ".join(str(r[k]) for k in FIELDS) for r in records}
    assert len(keys) == len(book["events"]) and len(series) == 25
    assert set(zip(summary.group, summary.label)) == keys
    assert set(summary.series) == series
    assert not summary.duplicated(["group", "label", "series"]).any()
    assert len(summary) == len(series) * len(keys)
    assert (summary.dates == summary.within_span).all()
    assert (
        summary.within_span
        == summary.archive_absent
        + summary.no_valid_in_grid
        + summary.dates_with_readings
    ).all()
    assert (
        summary.expected_slots
        == summary.valid_slots + summary.missing_slots + summary.invalid_slots
    ).all()
    for name in ["level", "flags", "missing", "empty", "archive"]:
        n = summary[name + "_n"]
        assert n.between(0, summary.within_span).all()
        for field in ("target", "control", "delta"):
            assert summary[name + "_" + field].notna().equals(n > 0)
        np.testing.assert_allclose(
            summary[name + "_target"] - summary[name + "_control"],
            summary[name + "_delta"],
            equal_nan=True,
            atol=1.1e-9,
            rtol=0,
        )


def test_all_original_weekly_contrasts(book, summary):
    previous = pd.read_csv(DATA / "contrasts.csv")
    previous = previous[(previous["shift"] == 0) & (previous.design == "weekly")].copy()
    previous["series"] = previous[list(FIELDS)].astype(str).agg(" ".join, axis=1)
    assert not previous.duplicated(["series", "outcome", "event"]).any()
    dates = pd.DatetimeIndex(book["dates"])
    masks = numeric(dates)
    unavailable = {}
    for source in ["space-flags.csv", "culture-flags.csv"]:
        frame = pd.read_csv(DATA / source, index_col="date")
        assert frame.index.tolist() == book["dates"]
        for col in frame:
            masks[col] = frame[col].eq(1).to_numpy()
            unavailable[col] = set(np.flatnonzero(frame[col].isna()))

    # The browser subdivides four old pooled categories. Verify that the
    # subtype unions match the original dates, without adding their effects.
    pooled = {
        name: set()
        for name in ["Solar eclipse", "Lunar eclipse", "Equinox", "Solstice"]
    }
    mapping = []
    for event in book["events"]:
        group, label, key = event["group"], event["label"], event.get("key")
        ids = {r[0] for r in event["rows"]}
        assert len(ids) == len(event["rows"])
        if group == "Eclipses":
            pooled[key].update(ids)
        elif group == "Seasons":
            pooled[label.split()[-1].capitalize()].update(ids)
        elif key in masks and not event.get("descriptive"):
            assert ids == set(np.flatnonzero(masks[key])), (group, label)
            assert set(book["unknown"].get(key, [])) == unavailable.get(key, set()), key
            mapping.append({"group": group, "label": label, "event": key})
    for name, ids in pooled.items():
        assert ids == set(np.flatnonzero(masks[name]))
    mapping = pd.DataFrame(mapping)
    assert set(mapping.event) == set(previous.event) - set(pooled)
    rows = summary.merge(mapping, on=["group", "label"], validate="many_to_one")
    joined = previous.merge(rows, on=["series", "event"])
    assert len(joined) == 25 * 3 * len(mapping)
    # days.json uses seven decimals. Subtraction of two rounded levels can
    # differ by up to 1e-7 plus final CSV precision. Rates use integer counts.
    for original, new in [
        ("level", "level"),
        ("flag_rate", "flags"),
        ("missing_rate", "missing"),
    ]:
        result = joined[joined.outcome == original]
        assert (result.matched == result[new + "_n"]).all()
        assert (result.targets == result.dates).all()
        assert (result.available == result.within_span - result.archive_absent).all()
        assert (result.with_reading == result.dates_with_readings).all()
        np.testing.assert_allclose(
            result.effect,
            result[new + "_delta"],
            rtol=0,
            atol=1.01e-7 if new == "level" else 1.01e-10,
            equal_nan=True,
        )


def core_masks(book):
    """Rebuild event days from source tables before consulting the event book."""
    dates = pd.DatetimeIndex(book["dates"])
    astronomy = read("astro.json")
    sky = read("sky-events.json")
    masks = {
        "Christmas": (dates.month == 12) & (dates.day == 25),
        "All repeated dates": dates.month == dates.day,
        "All cluster onsets": dates.isin(
            pd.to_datetime(
                [
                    r["date"]
                    for r in astronomy + sky
                    if r["group"] == "Planet" and r["name"].startswith("Alignment")
                ]
            )
        ),
        "All M and X flares": dates.isin(
            pd.to_datetime(
                [r["date"] for r in sky if r.get("class", "").startswith(("M", "X"))]
            )
        ),
    }
    for phase in ["Full Moon", "New Moon"]:
        masks[phase] = dates.isin(
            pd.to_datetime(
                [
                    r["date"]
                    for r in astronomy
                    if r["group"] == "Moon" and r["name"] == phase
                ]
            )
        )
    coverage = pd.read_csv(DATA / "sky-coverage.csv", index_col="date")
    available = dates.isin(pd.to_datetime(coverage.index[coverage.available == 1]))
    unknown_flare = ~(available & np.r_[False, available[:-1]])
    assert set(np.flatnonzero(unknown_flare)) == set(book["unknown"]["flare"])
    assert not (masks["All M and X flares"] & unknown_flare).any()
    return masks, unknown_flare


def test_empty_days_and_archive_absence_all_series(book, summary):
    masks, unknown_flare = core_masks(book)
    dates = pd.DatetimeIndex(book["dates"])
    frame = summary.set_index(["group", "label", "series"])
    events = {(r["group"], r["label"]): r for r in book["events"]}
    assert COHORTS <= events.keys()
    for entry in read("days.json"):
        series = " ".join(str(entry[k]) for k in FIELDS)
        valid = pd.Series({pd.Timestamp(r[0]): r[2] for r in entry["dates"]})
        span = (dates >= valid.index.min()) & (dates <= valid.index.max())
        counts = valid.reindex(dates[span])
        # Unretrieved files enter these two indicators only inside the series span.
        archive = counts.isna().to_numpy(dtype=float)
        empty = counts.fillna(0).eq(0).to_numpy(dtype=float)
        for group, label in COHORTS:
            chosen = masks[label]
            assert set(np.flatnonzero(chosen)) == {
                r[0] for r in events[group, label]["rows"]
            }
            blocked = (
                chosen | unknown_flare if label == "All M and X flares" else chosen
            )
            result = frame.loc[(group, label, series)]
            targets = chosen[span]
            assert result.dates == targets.sum()
            assert result.archive_absent == archive[targets].sum()
            assert result.no_valid_in_grid == (empty - archive)[targets].sum()
            for name, values in [("empty", empty), ("archive", archive)]:
                t, controls, delta = pairs(values, targets, blocked[span])
                assert len(t) == result[name + "_n"]
                if not len(t):
                    assert pd.isna(result[name + "_delta"])
                    continue
                control = np.mean([values[c[c >= 0]].mean() for c in controls])
                actual = [values[t].mean(), control, delta.mean()]
                expected = [
                    result[name + "_" + k] for k in ["target", "control", "delta"]
                ]
                np.testing.assert_allclose(actual, expected, atol=1e-10, rtol=0)


def test_catalogue_day_counts_and_empty_delta(book, summary):
    """Check all remaining labels conditional on the book's date lists.

    The six core labels have a separate independent exposure reconstruction.
    This broader check uses only the book for event membership and dates,
    never the JavaScript station lookup, derived bitsets or averaging code.
    """
    dates = pd.DatetimeIndex(book["dates"])
    archive = read("days.json")
    unknown = book["unknown"]
    repeated = set(np.flatnonzero(dates.month == dates.day))
    matrix = summary.set_index(["group", "label", "series"])
    masks = []
    for event in book["events"]:
        selected = np.zeros(len(dates), dtype=bool)
        selected[[r[0] for r in event["rows"]]] = True
        blocked = selected.copy()
        blocked[unknown.get(event.get("key"), [])] = True
        if event["group"] == "Repeated dates":
            blocked[list(repeated)] = True
        masks.append((event, selected, blocked))

    for entry in archive:
        key = " ".join(str(entry[k]) for k in FIELDS)
        occupied = pd.Series({r[0]: r[2] > 0 for r in entry["dates"]})
        start = dates.get_loc(occupied.index[0])
        stop = dates.get_loc(occupied.index[-1]) + 1
        presence = occupied.reindex(book["dates"][start:stop])
        empty = (~presence.eq(True)).to_numpy(float)
        absent = presence.isna().to_numpy()
        view = matrix.xs(key, level="series").to_dict(orient="index")
        for event, selected, excluded in masks:
            row = view[event["group"], event["label"]]
            chosen = selected[start:stop]
            assert row["dates"] == chosen.sum()
            assert row["archive_absent"] == absent[chosen].sum()
            assert row["no_valid_in_grid"] == empty[chosen].sum() - absent[chosen].sum()
            if event.get("descriptive") or not chosen.any():
                assert row["empty_n"] == 0
                continue
            targets, _, difference = pairs(empty, chosen, excluded[start:stop])
            assert len(targets) == row["empty_n"]
            if len(targets):
                assert abs(difference.mean() - row["empty_delta"]) < 1e-10
