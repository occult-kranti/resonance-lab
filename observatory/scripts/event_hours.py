"""Run the post-release exploratory timing screen described in docs/event-hours.md."""

import gzip
import json

import numpy as np
import pandas as pd

from scripts.event_book import D, read
from scripts.sr_matching import adjust, estimate


def groups(book):
    for e in book["events"]:
        if e["group"] == "Solar flares" or e["label"] in (
            "Full Moon",
            "New Moon",
            "First Quarter",
            "Last Quarter",
            "All conjunctions",
            "All oppositions",
            "All cluster onsets",
        ):
            anchored = set()
            blocked = set(book["unknown"].get(e.get("key"), []))
            for i, *ids in e["rows"]:
                blocked.add(i)
                for j in ids:
                    stamp = book["records"][j].get("utc")
                    if stamp:
                        assert stamp.startswith(book["dates"][i])
                        anchored.add((i, int(stamp[11:13])))
            yield e["label"], np.array(sorted(anchored)), blocked


def channels(series, j, lookup):
    start = lookup[series["dates"][0][0]]
    stop = lookup[series["dates"][-1][0]] + 1
    traces = json.loads(gzip.decompress((D / f"traces/{j}.json.gz").read_bytes()))
    values = np.full((stop - start, 24), np.nan)
    scores = values.copy()
    absent = np.ones_like(scores)
    for d, (v, _, z) in traces.items():
        pos = lookup[d] - start
        values[pos] = v
        scores[pos] = z
        absent[pos] = 0
    empty = np.isnan(values).astype(float)
    return (
        start,
        stop,
        scores,
        {
            "level": values,
            "flag": np.where(np.isnan(scores), np.nan, abs(scores) > 3.5),
            "missing": np.where(absent, np.nan, empty),
            "empty": empty,
            "archive": absent,
        },
    )


def contrast(values, dates, hours, pairdays, ok, years):
    target = values[dates, hours]
    limits = values[pairdays.clip(0, len(values) - 1), hours[:, None, None]]
    use = ok & np.isfinite(limits).all(axis=2)
    support = use.sum(axis=1)
    matched = (support > 0) & np.isfinite(target)
    t = target[matched]
    c = np.where(use[:, :, None], limits, 0.0).sum(axis=(1, 2))[matched] / (
        2 * support[matched]
    )
    effects = t - c
    y = years[matched]
    informative = sum(abs(effects[y == i].sum()) > 1e-12 for i in np.unique(y))
    if informative >= 5:
        stats = estimate(y, effects)
    else:
        stats = {
            "matched": len(t),
            "years": len(set(y)),
            "effect": effects.mean() if len(t) else None,
            "lower": None,
            "upper": None,
            "p": None,
        }
    return dict(
        eligible=int(np.isfinite(target).sum()),
        pairs=int(support[matched].sum()),
        target=t.mean() if len(t) else None,
        control=c.mean() if len(t) else None,
        informative=informative,
        **stats,
    )


def run():
    book = json.loads(gzip.decompress((D / "event-book.json.gz").read_bytes()))
    lookup = {d: i for i, d in enumerate(book["dates"])}
    years = np.array([int(d[:4]) for d in lookup])
    contexts = list(groups(book))
    rows = []
    for j, series in enumerate(read("days.json")):
        if series["station"] == "HRN":
            continue
        first, stop, scores, channels_for_series = channels(series, j, lookup)
        for label, exposure, exclude in contexts:
            use = exposure[(exposure[:, 0] >= first) & (exposure[:, 0] < stop)]
            days, hours = use.T
            rel = days - first
            z = scores[rel, hours]
            counts = {
                "hours": len(days),
                "readings": np.isfinite(channels_for_series["level"][rel, hours]).sum(),
                "absent": int(channels_for_series["archive"][rel, hours].sum()),
                "scored": np.isfinite(z).sum(),
                "high": int((z > 3.5).sum()),
                "low": int((z < -3.5).sum()),
            }
            for design, distances in [
                ("weekly", [7, 14, 21, 28]),
                ("nonweekly", [5, 11, 17, 23]),
            ]:
                paired = days[:, None, None] + np.outer(distances, [-1, 1])
                ok = (
                    (paired >= first)
                    & (paired < stop)
                    & ~np.isin(paired, list(exclude))
                ).all(axis=2)
                for outcome, values in channels_for_series.items():
                    details = contrast(
                        values, rel, hours, paired - first, ok, years[days]
                    )
                    rows.append(
                        dict(
                            series=" ".join(
                                str(series[k])
                                for k in ["station", "channel", "mode", "metric"]
                            ),
                            event=label,
                            design=design,
                            outcome=outcome,
                            **counts,
                            **details,
                        )
                    )
    df = adjust(pd.DataFrame(rows))
    df.to_csv(D / "event-hours.csv", index=False, float_format="%.11g")
    print(
        len(df),
        "rows",
        df.p.notna().sum(),
        "tests",
        int((df.holm < 0.05).sum()),
        "Holm < 0.05",
    )


if __name__ == "__main__":
    run()
