"""Build fast keyed display tables, archive boundaries and per-year station files."""

import pandas as pd
import numpy as np
import json
from pathlib import Path


def dump(name, data):
    Path("data/" + name + ".json").write_text(
        json.dumps(data, allow_nan=False, separators=(",", ":"))
    )


def prepare():
    x = pd.read_csv("data/polar.csv")
    img = pd.read_csv("data/polar-images.csv")
    print(
        x.groupby(["station", "channel"]).hz.agg(["count", "median", "min", "max"]),
        img.status.value_counts(),
    )
    s = json.loads(Path("data/spectra/index.json").read_text())
    days = {}
    for (site, year), g in x.groupby([x.station, x.date.str[:4]]):
        h = g.pivot(index="date", columns=["channel", "hour"], values="hz").sort_index(
            axis=1
        )
        record = json.loads(h.to_json(orient="split"))
        dump("spectra/" + site + year, dict(zip(record["index"], record["data"])))
        days.setdefault(site, []).extend(
            [d for d in record["index"] if d in s[site.title() + "_" + year]]
        )
    dump("dates", days)
    gaps = []
    for site in days:
        series = x[x.station == site].date.unique()
        universe = pd.date_range(min(series), max(series))
        mask = ~universe.isin(pd.to_datetime(series))
        for a, b in np.flatnonzero(np.diff(np.r_[0, mask, 0])).reshape(-1, 2):
            gaps.append(
                [
                    site,
                    universe[a].date(),
                    universe[b].date(),
                    b - a,
                    "archive or unsupported plot",
                    "not downtime",
                ]
            )
    pd.DataFrame(
        gaps, columns="station start end days type confidence".split()
    ).sort_values("days", ascending=False).to_csv(
        "data/chart-coverage.csv", index=False
    )
    print(len(gaps), len(days["VER"]), len(days["SOU"]))


if __name__ == "__main__":
    prepare()
