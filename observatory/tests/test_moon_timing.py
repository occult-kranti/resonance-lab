"""Small exact rotation examples and the selected timing contrast."""

import csv
import gzip
import json
from datetime import date, timedelta
from itertools import product

import numpy as np
import pytest

from scripts.moon_timing import (
    DATA,
    DRAWS,
    LAGS,
    blocks,
    diagnostics,
    exact_support,
    flag_grid,
    load,
    phase_hours,
    schedules,
)


def test_exact_conditional_distribution_by_enumeration():
    days = np.array([0, 2, 4])
    hours = np.array([0, 1, 0])
    groups = [(np.array([0, 1]), 0, 3), (np.array([2]), 3, 2)]
    f = np.array([[0, 0], [1, 0], [np.nan, 0], [1, np.nan], [0, 0]], float)
    cases = []
    for a, b in product(range(3), range(2)):
        x = f[[a, (2 + a) % 3, 3 + (1 + b) % 2], hours]
        cases.append((np.isfinite(x).sum(), np.nansum(x)))
    z = sum(n == 0 for _, n in cases)
    for target in [2, 3]:
        sub = [n for count, n in cases if count == target]
        expected = (z / 6, sub.count(0) / len(sub), len(sub) / 6)
        assert exact_support(f, days, hours, groups, target) == pytest.approx(expected)


@pytest.mark.parametrize("scheme", ["year", "month"])
def test_rotations_preserve_days_in_each_partial_block(scheme):
    grid = [date(2019, 12, 10) + i * timedelta(days=1) for i in range(90)]
    days = np.array([2, 21, 27, 42, 69, 83])
    groups = list(blocks(grid, days, scheme))
    draws = schedules(days, groups, np.random.default_rng(12), 101)
    assert len(groups) == (2 if scheme == "year" else 4)
    for idx, base, size in groups:
        assert ((draws[:, idx] >= base) & (draws[:, idx] < base + size)).all()
        offsets = (draws[:, idx] - days[idx]) % size
        assert (offsets == offsets[:, :1]).all()


def test_observed_component_and_published_controls():
    grid, days, hours, absent, values = load()
    f = flag_grid(values)
    assert len(days) == 233
    assert np.isfinite(f).sum() == 153595
    assert np.nansum(f) == 1013
    assert np.isfinite(f[days, hours]).sum() == 220
    assert absent[days].sum() == 13
    for phase, scored, flagged in [(90, 218, 0), (180, 215, 0), (270, 215, 2)]:
        controls = f[phase_hours(grid, phase)]
        assert np.isfinite(controls).sum() == scored
        assert np.nansum(controls) == flagged
    assert np.nansum(f[days, hours]) == 0
    series = json.loads((DATA / "days.json").read_text())
    j = next(
        i
        for i, s in enumerate(series)
        if s["station"] == "VER"
        and s["channel"] == "EW"
        and s["mode"] == 1
        and s["metric"] == "frequency"
    )
    with gzip.open(DATA / f"traces/{j}.json.gz") as reader:
        traces = json.load(reader)
    scores = np.full_like(f, np.nan)
    for d, (_, _, z) in traces.items():
        scores[(date.fromisoformat(d) - grid[0]).days] = z
    np.testing.assert_array_equal(np.isfinite(f), np.isfinite(scores))
    np.testing.assert_array_equal(f > 0, abs(scores) > 3.5)
    year_starts = [i[0] for i, _, _ in blocks(grid, days, "year")]
    observed = diagnostics(days[None, :], hours, f, absent, values, year_starts)
    with (DATA / "event-hours.csv").open() as source:
        ref = {
            r["design"]: r
            for r in csv.DictReader(source)
            if r["series"] == "VER EW 1 frequency"
            and r["event"] == "New Moon"
            and r["outcome"] == "flag"
        }
    assert set(ref) == set(LAGS)
    for design, r in ref.items():
        for key in ("target", "control", "effect", "matched", "pairs"):
            assert observed[design + "_" + key][0] == pytest.approx(
                float(r[key]), abs=1e-10
            )
        assert observed[design + "_unanimous_years"][0] == int(r["informative"])
    with (DATA / "moon-timing.csv").open() as source:
        out = {(r["rotation"], r["measure"]): r for r in csv.DictReader(source)}
    for scheme in ("year", "month"):
        z, conditional, prob = exact_support(
            f, days, hours, list(blocks(grid, days, scheme)), 220
        )
        assert 0.20 < conditional < z < 0.26
        assert float(out[scheme, "flags"]["exact_zero"]) == pytest.approx(z)
        assert float(out[scheme, "flags"]["zero_given_support"]) == pytest.approx(
            conditional
        )
        assert float(out[scheme, "scored"]["exact_support"]) == pytest.approx(prob)
        for key, value in observed.items():
            r = out[scheme, key]
            assert float(r["observed"]) == pytest.approx(value[0])
            assert int(r["draws"]) == DRAWS >= 4999
