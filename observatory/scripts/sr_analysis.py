"""Rebuild observation summaries and predeclared screens from the observatory root.

Run python -m scripts.sr_analysis. Unknown archive days stay outside denominators.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .sr_detector import days, episodes, half_hourly, score
from .sr_matching import adjust, estimate, numeric, pairs

DATA = Path("data")
ZONES = {"SOU": "Arctic/Longyearbyen", "VER": "Etc/GMT+3", "NCK": "Europe/Budapest",
         "HRN": "Arctic/Longyearbyen", "SN": "Europe/Madrid"}
STEP = {"h": pd.Timedelta(hours=1), "D": pd.Timedelta(days=1),
        "30min": pd.Timedelta(minutes=30)}
DAY_COLUMNS = ["date", "expected", "valid", "missing", "invalid", "scored", "flags",
               "median", "mean", "minimum", "maximum", "sd", "eligible"]


@dataclass
class Record:
    station: str
    channel: str
    mode: int
    metric: str
    values: pd.Series
    cadence: str
    evidence: pd.Series

    @property
    def header(self):
        return dict(station=self.station, channel=self.channel, mode=self.mode, metric=self.metric)

    @property
    def digitized(self):
        return self.station in ("SOU", "VER")


def read_series():
    polar = pd.read_csv(DATA / "polar.csv")
    assert set(polar.hour.unique()) == set(range(24))
    assert (polar.groupby(["station", "channel", "date"]).size() == 24).all()
    polar.index = pd.to_datetime(polar.date, utc=True) + pd.to_timedelta(polar.hour, unit="h")
    for (station, channel), frame in polar.sort_index().groupby(["station", "channel"]):
        yield Record(station, channel, 1, "frequency", frame.hz, "h", frame.file)

    nck = pd.read_csv(DATA / "nck.csv")
    nck.index = pd.to_datetime(nck.timestamp, utc=True)
    assert (nck.index.to_series().diff().dropna() == STEP["30min"]).all()
    for mode in (1, 2, 3):
        for name in ["frequency", "amplitude"]:
            column = name[0] + str(mode)
            yield Record("NCK", "Ez", mode, name, nck[column], "30min",
                         pd.Series("nck.csv#" + column, index=nck.index))

    hrn = pd.read_csv(DATA / "hrn.csv")
    hrn.index = pd.to_datetime(hrn.date, utc=True)
    assert (hrn.index.to_series().diff().dropna() == STEP["D"]).all()
    yield Record("HRN", "EW", 1, "peak", hrn.SR_max, "D",
                 pd.Series("hrn.csv#SR_max", index=hrn.index))

    spain = pd.read_csv(DATA / "sierra-hourly.csv")
    spain.index = pd.to_datetime(spain.timestamp, utc=True)
    expected = pd.date_range("2013-03-01", "2018-08-15 23:00", tz="UTC", freq="h")
    if not spain.index.equals(expected):
        raise ValueError("Sierra Nevada hourly grid does not match the published sheets")
    for ch in ["NS", "EW"]:
        for field, metric, modes in [("f", "frequency", (1, 2, 3)), ("p", "p", (1, 2, 3)),
                                     ("psi", "psi", (0,))]:
            for mode in modes:
                key = f"{ch}_{field}" + (str(mode) if mode else "")
                yield Record("SN", ch, mode, metric, spain[key], "h",
                             pd.Series("sierra-hourly.csv#" + key, index=spain.index))


def extract(record):
    """Return native gap slots separately from analysis slots."""
    raw, values = (half_hourly(record.values) if record.cadence == "30min"
                   else (None, record.values))
    cadence = "D" if record.cadence == "D" else "h"
    primary = score(values, cadence)
    summary = days(primary, cadence)
    counts = []
    for radius in [14, 28, 56]:
        slots = primary if radius == 28 else score(values, cadence, radius=radius)
        eligible = days(slots, cadence).eligible.sum()
        for threshold in [3, 3.5, 4]:
            counts.append(dict(**record.header, radius=radius, threshold=threshold,
                               expected=len(values), valid=slots.value.count(),
                               scored=slots.z.count(), eligible=eligible,
                               high=(slots.z > threshold).sum(),
                               low=(slots.z < -threshold).sum()))

    if raw is not None:
        # Hourly eligibility is retained. Raw half-hour coverage and summaries
        # come from all expected observations, including half-empty hours.
        observed = raw.groupby(raw.index.normalize()).value
        names = ["expected", "valid", "median", "mean", "minimum", "maximum", "sd"]
        summary[names] = observed.agg(["size", "count", "median", "mean", "min", "max", "std"])
        summary["invalid"] = raw.status.eq("invalid").groupby(raw.index.normalize()).sum()
        summary["missing"] = summary.expected - summary.valid - summary.invalid
        summary["coverage"] = summary.valid / summary.expected
        summary["missing_rate"] = (summary.missing / summary.expected).where(summary.expected == 48)
    else:
        raw = primary
    return raw, primary, summary, counts


def event_table(record, native, analysis):
    """Build stable event IDs and retain exact bounds even at chart boundaries."""
    local = ZONES[record.station]
    table = episodes(native, record.cadence, local_zone=local)
    if record.cadence == "30min":
        flags = episodes(analysis, "h", local_zone=local)
        table = pd.concat([table, flags[flags.status.isin(["high", "low"])]], ignore_index=True)
    table["id"] = ("-".join(map(str, record.header.values())) + "-"
                   + table.status + "-" + table.start.dt.strftime("%Y%m%dT%H%MZ"))
    begin = record.evidence.reindex(table.start).to_numpy()
    last = record.evidence.reindex(table.end - STEP[record.cadence]).to_numpy()
    table["evidence"] = np.where(begin == last, begin, begin + "..." + last)
    is_gap = table.status == "missing"
    table["confidence"] = np.where(is_gap, "chart gap" if record.digitized else
                                   "hourly support" if record.station == "SN" else "record gap",
                                   "screen only")
    gap_reason = ("occlusion, fit loss or absent trace" if record.digitized else
                  "fewer than 3 of 6 source values" if record.station == "SN" else
                  "summary peak unavailable" if record.station == "HRN" else "empty source field")
    table["explanation"] = np.where(is_gap, gap_reason,
                                   "trace, baseline or signal variation" if record.digitized else
                                   "summary, baseline or signal variation")
    table["other"] = ""
    table = table.assign(**record.header)
    return table[["id", *record.header, "status", "start", "end", "seconds", "minutes",
                  "hours", "days", "left_censored", "right_censored", "previous", "next",
                  "local_start", "local_end", "evidence", "other", "confidence", "explanation"]]


def supporting_stations(table, station, mode, metric, all_results):
    """Count valid and acquired slots in all simultaneous, like-mode series."""
    if table.empty:
        return
    text = np.full(len(table), "", dtype=object)
    for record, native, *_ in all_results:
        if (record.station == station or record.mode != mode or record.metric != metric):
            continue
        dt = native.index
        lo = dt.searchsorted(table.start - STEP[record.cadence], side="right")
        hi = dt.searchsorted(table.end, side="left")
        prefix = np.r_[0, np.cumsum(native.value.notna())]
        for i in np.flatnonzero(hi > lo):
            text[i] += (f"{record.station}.{record.channel} "
                        f"{prefix[hi[i]] - prefix[lo[i]]}/{hi[i] - lo[i]} ")
    table["other"] = [s.strip() for s in text]


def score_table(record, analysis):
    table = analysis.loc[analysis.flag].copy()
    table["scale"] = 1.4826 * table.mad
    table["start"] = table.index
    table["evidence"] = record.evidence.reindex(table.index)
    return table.assign(**record.header)[[*record.header, "start", "value", "comparators",
                                         "baseline", "mad", "scale", "z", "status", "evidence"]]


def day_table(record, summary):
    data = summary.assign(date=summary.index.strftime("%Y-%m-%d"))[DAY_COLUMNS]
    return dict(**record.header, dates=json.loads(data.to_json(orient="values",
                                                              double_precision=7)))


def repeat_table(record, native, analysis):
    """Clip durations at UTC boundaries. Count episodes touching each date."""
    index = pd.date_range(f"{native.index[0].year}-01-01", f"{native.index[-1].year}-12-31",
                          tz="UTC")
    index = index[index.month == index.day]
    dates = {d: dict(date=d.strftime("%Y-%m-%d")) for d in index}
    for key, frame, tags, step in [
        ("gap", native, ["missing"], STEP[record.cadence]),
        ("anomaly", analysis, ["high", "low"], STEP["D"] if record.cadence == "D" else STEP["h"])
    ]:
        dt = frame.index
        mark = frame.status.isin(tags)
        starts = mark & (frame.status.ne(frame.status.shift()) |
                         dt.to_series().diff().ne(step) | (dt == dt.normalize()))
        by_date = pd.DataFrame({"count": starts, "duration": mark}).groupby(dt.normalize()).sum()
        if key == "anomaly":
            by_date = by_date[analysis.z.notna().groupby(dt.normalize()).any()]
        name = "gaps" if key == "gap" else "anomalies"
        for d, row in by_date.reindex(index).iterrows():
            have = pd.notna(row["count"])
            dates[d][name] = int(row["count"]) if have else None
            dates[d][key + "Seconds"] = int(row.duration * step.total_seconds()) if have else None
    for d in dates.values():
        for name in ["level", "flag_rate", "missing_rate"]:
            d[name] = dict(controls=[], effect=None, pairMin=None, pairMax=None)
    return dates


def context():
    moon = json.loads((DATA / "space.json").read_text())
    k = moon["fields"].index("angle")
    phase = pd.Series({pd.Timestamp(d, tz="UTC"): row[k] for d, row in moon["days"].items()})
    frames = {}
    for family in ["culture", "space"]:
        flags = pd.read_csv(DATA / f"{family}-flags.csv", index_col="date")
        flags.index = pd.to_datetime(flags.index, utc=True)
        assert flags.index.is_unique and (flags.isin([0, 1]) | flags.isna()).all().all()
        frames[family] = flags
    return phase, frames


def exposures(index, frames):
    """Generate binary contrasts without treating unknown event dates as controls."""
    numbers = numeric(index)
    for name, selected in numbers.items():
        exclude = numbers["repeat"] if name == "repeat" or "/" in name else selected
        if name not in ("same-year-digits", "ABAB"):
            yield "numeric", name, 0, selected, exclude, False
    for family, frame in frames.items():
        for name, column in frame.items():
            label = family
            shifts = [0]
            if family == "culture":
                if name.startswith("Astro "):
                    label = "astrology"
                else:
                    shifts = [0, -1, 1]
            if name.startswith("Solar ") and name.lower() != "solar eclipse":
                shifts = [0, 1, 2, 3, 4]
            lunar = name.startswith("Lunar ") or name.lower() == "solar eclipse"
            for shift in shifts:
                # A shift of +k means the response date is k days AFTER exposure.
                signal = column.reindex(index - pd.Timedelta(days=shift)).to_numpy()
                yield label, name, shift, signal == 1, signal != 0, lunar


def screen(record, summary, repeated, phase, frames):
    index = pd.date_range(summary.index.min(), summary.index.max(), freq="D")
    table = summary.reindex(index)
    angles = phase.reindex(index).to_numpy(dtype=float)
    year = index.year.to_numpy()
    available = table.expected.notna().to_numpy()
    valid = (table.valid > 0).to_numpy()
    outcomes = {"level": table["median"].where(table.eligible.eq(True)).to_numpy(),
                "flag_rate": table.flag_rate.to_numpy(),
                "missing_rate": table.missing_rate.to_numpy()}
    for family, event, shift, selected, excluded, lunar in exposures(index, frames):
        for outcome, values in outcomes.items():
            eligible = np.count_nonzero(selected & np.isfinite(values))
            base = dict(**record.header, outcome=outcome, family=family, event=event, shift=shift,
                        targets=int(selected.sum()), available=int((available & selected).sum()),
                        with_reading=int((valid & selected).sum()), eligible=eligible)
            for design in (["weekly", "nonweekly"] if lunar else ["weekly", "nonweekly", "phase"]):
                if eligible:
                    target, controls, difference = pairs(values, selected, excluded, design, angles)
                    stats = estimate(year[target], difference)
                    count = int((controls >= 0).sum() // 2)
                    if event == "repeat" and design == "weekly":
                        for t, c, effect in zip(target, controls, difference):
                            matched = index[c[c >= 0]].strftime("%Y-%m-%d").tolist()
                            deltas = values[t] - values[c[c >= 0]].reshape(-1, 2).mean(axis=1)
                            repeated[index[t]][outcome] = dict(
                                controls=matched, effect=round(effect, 8),
                                pairMin=round(deltas.min(), 8), pairMax=round(deltas.max(), 8))
                else:
                    stats = dict(matched=0, years=0, effect=None, lower=None, upper=None, p=None)
                    count = 0
                yield dict(**base, design=design, pairs=count, **stats)
    for key in ["same-year-digits", "ABAB"]:
        select = numeric(index)[key]
        for outcome, values in outcomes.items():
            usable = select & np.isfinite(values)
            yield dict(**record.header, outcome=outcome, family="numeric", event=key, shift=0,
                       targets=int(select.sum()), available=int((available & select).sum()),
                       with_reading=int((valid & select).sum()), eligible=int(usable.sum()),
                       design="description", pairs=0, matched=0, years=0,
                       observed_years=len(set(year[usable])),
                       observed_mean=values[usable].mean() if usable.any() else None)


def annual_monthly(record, native, analysis):
    """Native coverage on acquired days only, separate from scoring support."""
    dt = native.index
    table = native.assign(
        missing=native.status.eq("missing"), invalid=native.status.eq("invalid"),
        gap_start=native.status.eq("missing") & (
            native.status.ne(native.status.shift()) |
            dt.to_series().diff().ne(STEP[record.cadence])),
        date=dt.normalize())
    for fmt in ["%Y", "%Y-%m", "all", "%HZ"]:
        if fmt == "%HZ" and record.cadence == "D":
            continue
        grouped = table.groupby(dt.strftime(fmt)).agg(
            dates=("date", "nunique"), expected=("value", "size"), valid=("value", "count"),
            missing=("missing", "sum"), invalid=("invalid", "sum"), starts=("gap_start", "sum"))
        grouped["coverage"] = grouped.valid / grouped.expected
        grouped["missing_seconds"] = grouped.missing * int(STEP[record.cadence].total_seconds())
        grouped["scored"] = analysis.z.groupby(analysis.index.strftime(fmt)).count()
        grouped["flags"] = analysis.flag.groupby(analysis.index.strftime(fmt)).sum()
        yield grouped.rename_axis("period").reset_index().assign(**record.header)


def write_csv(data, path):
    for col in {"start", "end", "previous", "next", "local_start", "local_end"} & set(data.columns):
        data[col] = data[col].map(lambda d: d.isoformat() if pd.notna(d) else "")
    data.to_csv(path, index=False, float_format="%.10g", lineterminator="\n")


def build(out, skip_tests=False):
    out.mkdir(parents=True, exist_ok=True)
    tables, scores, summaries, counts, repeated, contrasts, coverage = [], [], [], [], [], [], []
    results = []
    for record in read_series():
        print(record.header, flush=True)
        raw, scored, summary, tests = extract(record)
        results.append((record, raw, scored, summary))
        counts.extend(tests)
    if not skip_tests:
        phase, frames = context()
    for record, raw, scored, summary in results:
        events = event_table(record, raw, scored)
        supporting_stations(events, record.station, record.mode, record.metric, results)
        tables.append(events)
        scores.append(score_table(record, scored))
        summaries.append(day_table(record, summary))
        coverage.extend(annual_monthly(record, raw, scored))
        dates = repeat_table(record, raw, scored)
        if not skip_tests:
            contrasts.extend(screen(record, summary, dates, phase, frames))
        repeated.append(dict(**record.header, dates=list(dates.values())))
    events = pd.concat(tables, ignore_index=True).sort_values(["start", "id"])
    assert events.id.is_unique
    write_csv(events, out / "episodes.csv")
    write_csv(pd.concat(scores), out / "scores.csv")
    write_csv(pd.DataFrame(counts), out / "detection.csv")
    write_csv(pd.concat(coverage), out / "availability.csv")
    if not skip_tests:
        write_csv(adjust(pd.DataFrame(contrasts)), out / "contrasts.csv")
    for name, payload in [("days", summaries), ("repeated", repeated)]:
        (out / f"{name}.json").write_text(json.dumps(payload, allow_nan=False, separators=(",", ":")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DATA)
    parser.add_argument("--skip-tests", action="store_true",
                        help="For shape validation only. Skip all contrast calculations")
    opts = parser.parse_args()
    if opts.out.resolve() == DATA.resolve() and opts.skip_tests:
        parser.error("Validation runs require a separate output directory")
    build(opts.out, opts.skip_tests)
