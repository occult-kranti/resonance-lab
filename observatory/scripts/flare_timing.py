"""Independent M/X peak timing challenge. Run python -m scripts.flare_timing."""

import csv
import json
from bisect import bisect_left, bisect_right
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd

D = Path(__file__).resolve().parents[1] / "data"
LAGS = np.arange(-6, 7)


def unix_day(s):
    return int(datetime.fromisoformat(s).replace(tzinfo=UTC).timestamp()) // 86400


def catalog():
    events = [
        e
        for e in json.loads((D / "sky-events.json").read_text())
        if e.get("class", "")[:1] in ("M", "X")
    ]
    peaks = sorted(
        int(datetime.fromisoformat(e["utc"]).timestamp()) // 60
        for e in events
        if e["utc"]
    )
    blocked = {unix_day(e["date"]) for e in events}
    with (D / "sky-coverage.csv").open() as f:
        known = {
            unix_day(r["date"]): int(r["peakMissing"])
            for r in csv.DictReader(f)
            if r["available"] == "1"
        }
    return peaks, blocked, known


def series():
    polar = pd.read_csv(D / "polar.csv")
    polar["hourUTC"] = pd.to_datetime(polar.date, utc=True) + pd.to_timedelta(
        polar.hour, unit="h"
    )
    sn = pd.read_csv(D / "sierra-hourly.csv")
    sn.index = pd.to_datetime(sn.timestamp, utc=True)
    sources = {
        (s, c): g.set_index("hourUTC").hz
        for (s, c), g in polar.groupby(["station", "channel"])
    }
    sources.update({("SN", c): sn[c + "_f1"] for c in ("NS", "EW")})
    for key, values in sources.items():
        assert values.index.is_unique and values.index.floor("h").equals(values.index)
        values = values.sort_index()
        grid = values.reindex(
            pd.date_range(values.index.min(), values.index.max(), freq="h")
        )
        yield key, int(grid.index[0].timestamp()) // 3600, grid.to_numpy()


def clear(center, calendar, mode, target=False):
    """center in UTC minutes. Midnight rollover requires preceding input files."""
    peaks, blocked, known = calendar
    day = center // 1440
    if not target and day in blocked:
        return False
    if mode == "original":
        return target or day in known and day - 1 in known
    if mode == "isolated":
        lo, hi = center - 720, center + 720
    elif target:
        return True
    else:
        lo = (center // 60 - 6) * 60
        hi = lo + 13 * 60 - 1
    if any(known.get(k) != 0 for k in range(lo // 1440 - 1, hi // 1440 + 1)):
        return False
    return bisect_right(peaks, hi) - bisect_left(peaks, lo) == int(target)


def windows(start, values, calendar, mode, *, include=None):
    """Collect a fixed set of full target and symmetric control windows."""

    def sample(h):
        k = h - start
        if k < radius or k + radius >= len(values):
            return None
        part = values[k - radius : k + radius + 1]
        return part if np.isfinite(part).all() else None

    radius = 0 if mode == "original" else 6
    targets = defaultdict(list)
    for minute in calendar[0]:
        if include is not None and minute not in include:
            continue
        hour = minute // 60
        if start <= hour < start + len(values) and clear(minute, calendar, mode, True):
            targets[hour].append(minute)
    complete = 0
    rows = []
    for hour, minutes in targets.items():
        target = sample(hour)
        if target is None:
            continue
        complete += 1
        controls = []
        for n in (7, 14, 21, 28):
            if not all(
                clear(minutes[0] + shift * 1440, calendar, mode) for shift in (-n, n)
            ):
                continue
            a, b = sample(hour - 24 * n), sample(hour + 24 * n)
            if a is not None and b is not None:
                controls.extend([a, b])
        if controls:
            year = datetime.fromtimestamp(hour * 3600, UTC).year
            minute = minutes[0] % 60 if len(minutes) == 1 else -1
            rows.append(
                (year, minute, target, np.mean(controls, axis=0), len(controls) // 2)
            )
    if not rows:
        raise ValueError(f"No supported symmetric controls for {mode}")
    years, mins, t, c, pairs = map(np.asarray, zip(*rows, strict=True))
    return (
        {
            "events": len(targets),
            "complete": complete,
            "matched": len(t),
            "pairs": int(pairs.sum()),
            "years": len(np.unique(years)),
        },
        years,
        mins,
        t,
        c,
    )


def intervals(diff, years):
    blocks = np.unique(years)
    if len(years) < 20 or len(blocks) < 10:
        return [(None, None)] * diff.shape[1]
    ids = np.random.default_rng(7301).integers(len(blocks), size=(9999, len(blocks)))
    sums = np.array([diff[years == y].sum(axis=0) for y in blocks])
    counts = np.array([(years == y).sum() for y in blocks])
    draws = sums[ids].sum(axis=1) / counts[ids].sum(axis=1)[:, None]
    return np.quantile(draws, [0.025, 0.975], axis=0).T


def profile(start, values, calendar, selection):
    counts, years, mins, t, c = windows(start, values, calendar, selection)
    diff = t - c
    if selection == "original":
        print("peak only", counts, diff.mean())
        return []
    net = diff - diff[:, :6].mean(axis=1, keepdims=True)
    lohi = intervals(diff, years)
    netci = intervals(net, years)
    step = diff[:, 6] - diff[:, 5]
    post = net[:, 7:].mean(axis=1)
    omit = [diff[years != y, 6].mean() for y in np.unique(years)]
    print(
        selection,
        counts,
        "lag 0 minus -1, post minus pre",
        step.mean(),
        post.mean(),
        "intervals",
        intervals(np.column_stack((step, post)), years),
        "omit year range",
        min(omit),
        max(omit),
    )
    for tag, mask in (("early", (mins >= 0) & (mins < 30)), ("late", mins >= 30)):
        print(tag, mask.sum(), "lag -1,0,+1 minus pre", net[mask, 5:8].mean(axis=0))
    return [
        dict(
            selection=selection,
            lag=lag,
            **counts,
            target=t[:, i].mean(),
            control=c[:, i].mean(),
            effect=diff[:, i].mean(),
            lower=lohi[i][0],
            upper=lohi[i][1],
            vsPre=net[:, i].mean(),
            vsPreLower=netci[i][0],
            vsPreUpper=netci[i][1],
        )
        for i, lag in enumerate(LAGS)
    ]


def common_window(sources, calendar):
    """Compare all channels on identical UTC events, pairs, and acquisition hours."""
    begin = max(start for _, start, _ in sources)
    end = min(start + len(values) for _, start, values in sources)
    combined = np.column_stack([v[begin - s : end - s] for _, s, v in sources])
    for mode in ("all", "isolated"):
        counts, _, _, t, c = windows(begin, combined, calendar, mode)
        effect = (t - c).mean(axis=0)
        vs_pre = effect[6] - effect[:6].mean(axis=0)
        print("same events", mode, counts)
        for i, (key, _, _) in enumerate(sources):
            print(key, "peak, peak less pre", effect[6, i], vs_pre[i])


def run():
    calendar = catalog()
    rows = []
    sources = list(series())
    common_window(sources, calendar)
    same_hour = {
        int(datetime.fromisoformat(e["utc"]).timestamp()) // 60
        for e in json.loads((D / "sky-events.json").read_text())
        if e.get("class")
        and e["utc"]
        and e["startUTC"]
        and e["utc"][:13] == e["startUTC"][:13]
    }
    for (station, channel), start, values in sources:
        print(station, channel)
        stats, _, _, t, c = windows(
            start, values, calendar, "isolated", include=same_hour
        )
        residual = (t - c).mean(axis=0)
        print(
            "isolated same-hour start",
            stats,
            "lag -1,0,+1 minus pre",
            residual[5:8] - residual[:6].mean(),
        )
        for selection in ("original", "all", "isolated"):
            rows.extend(
                dict(station=station, channel=channel, **row)
                for row in profile(start, values, calendar, selection)
            )
    pd.DataFrame(rows).to_csv(D / "flare-timing.csv", index=False, float_format="%.11g")


if __name__ == "__main__":
    run()
