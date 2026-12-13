"""Rank recoverability using declared reporting slots, preserving measures and masks."""
from pathlib import Path

import pandas as pd


DATA = Path("data")


def rank():
    ledger = pd.read_csv(DATA / "episodes.csv")
    ledger = ledger[ledger.status == "missing"]
    availability = pd.read_csv(DATA / "availability.csv")
    periods = availability[availability.period == "all"].copy()
    hours = availability[availability.period.str.endswith("Z")]
    rows = []
    for row in periods.itertuples():
        def match(data):
            return data[(data.station == row.station) & (data.channel == row.channel) &
                        (data["mode"] == row.mode) & (data.metric == row.metric)]
        records = match(ledger)
        assert records.seconds.sum() == row.missing_seconds
        assert len(records) == row.starts
        by_hour = match(hours).copy()
        by_hour["missing_rate"] = by_hour.missing / by_hour.expected
        by_date = records.start.str[:10].value_counts()
        frequent = by_hour[by_hour.missing_rate == by_hour.missing_rate.max()]
        peak = records.nlargest(1, "seconds").iloc[0] if len(records) else None
        rows.append(dict(
            station=row.station, channel=row.channel, mode=row.mode, metric=row.metric,
            reporting_minutes={"HRN":1440, "NCK":30}.get(row.station, 60),
            dates=row.dates, expected=row.expected, valid=row.valid, missing=row.missing,
            coverage=row.coverage, missing_slot_hours=row.missing_seconds/3600,
            gap_runs=row.starts, censored_runs=(records.left_censored | records.right_censored).sum(),
            longest_start=peak.start if len(records) else "",
            longest_hours=peak.hours if len(records) else 0,
            max_starts_in_day=by_date.max() if len(records) else 0,
            most_starts_dates=" ".join(sorted(by_date[by_date == by_date.max()].index)),
            peak_missing_hours=" ".join(frequent.period) if row.missing else "",
            peak_missing_rate=frequent.missing_rate.max()))
    ordered = pd.DataFrame(rows).sort_values(["reporting_minutes", "coverage"],
                                              ascending=[True, False])
    ordered.to_csv(DATA / "reliability.csv", index=False, float_format="%.10g")

    overlap = pd.read_csv(DATA / "overlap.csv")
    exact = overlap[overlap.lag == 0].copy()
    exact["missing_per_10000"] = 1e4*exact.simultaneous_missing / exact.acquired
    exact["missing_rank"] = exact.missing_per_10000.rank(method="min", ascending=False)
    exact["flag_rank"] = exact.same_per_10000.rank(method="min", ascending=False)
    exact.sort_values(["missing_rank", "flag_rank"]).to_csv(DATA / "overlap-ranked.csv",
                                                          index=False, float_format="%.10g")


if __name__ == "__main__":
    rank()
