"""Ancillary series, catalogs and controlled spectral preview."""

from pathlib import Path
import json, sys
import numpy as np
import pandas as pd
from scipy.signal import welch, coherence

root = Path(sys.argv[1])
data = Path("data")


def dump(name, obj):
    (data / (name + ".json")).write_text(
        json.dumps(obj, allow_nan=False, ensure_ascii=False, separators=(",", ":"))
    )


def sources():
    records = []
    for r in [4276361, 7555111, 22012064, 5919944]:
        info = json.loads((root / str(r) / "record.json").read_bytes())
        for item in info["files"]:
            row = json.loads((root / str(r) / (item["key"] + ".json")).read_text())
            row.update(
                title=info["metadata"]["title"],
                creators=[c["name"] for c in info["metadata"]["creators"]],
            )
            records.append(row)
    dump("deposits", records)


def granada():
    names = pd.read_csv(data / "granada.csv").file
    index = names.str.extract(r"/smplGRTU1_sensor_([01])_(\d{10})$").dropna()
    stamps = pd.to_datetime(index[1], format="%y%m%d%H%M")
    hist = pd.crosstab(stamps.dt.strftime("%Y-%m-%d"), index[0])
    hist.columns = ["NS", "EW"]
    hist.to_csv(data / "granada-counts.csv", index_label="date")
    print(
        "Granada",
        len(index),
        len(hist),
        stamps.min(),
        stamps.max(),
        hist.sum().tolist(),
    )
    # Candidate little-endian 16-bit counts. Metadata rounds period to 3906 µs.
    x, y = [
        np.fromfile(
            next((root / "6348773").glob("smpl*_" + str(i) + "_1501010028")),
            dtype="<i2",
        ).astype(float)
        for i in (0, 1)
    ]
    assert len(x) == len(y) == 921600
    fs = 1e6 / 3906
    args = dict(fs=fs, nperseg=4096, noverlap=2048, window="hann", detrend="constant")
    f, px = welch(x, **args)
    _, py = welch(y, **args)
    _, c = coherence(x, y, **args)
    print("RMS", [np.std(a) for a in (x, y)])
    for s in (px, py):
        print(
            "Peaks",
            [
                f[np.argmax(np.where(np.abs(f - f0) < 1.6, s, -np.inf))]
                for f0 in [7.83, 14.3, 20.8, 27.3, 33.8, 50]
            ],
        )
    pd.DataFrame(dict(hz=f, NS=px, EW=py, coherence=c)).round(6).to_csv(
        data / "welch.csv", index=False
    )


def profiles():
    output = {}
    for p in sorted((root / "4276361").glob("*.txt")):
        header, units, *rows = p.read_text().splitlines()
        df = pd.DataFrame(
            [r.split() for r in rows if r.strip()], columns=header.split()
        ).astype(float)
        assert (df.Hour.diff().dropna() > 0).all()
        output[p.stem] = {
            "units": units.split()[1],
            "values": dict(
                zip(df.columns, json.loads(df.transpose().to_json(orient="values")))
            ),
        }
        print(p.stem, df.shape, df.iloc[:, 1:].min().min(), df.isna().sum().sum())
    dump("profiles", output)
    df = pd.read_csv(root / "7555111/19days.txt", sep=r"\s+", skiprows=8)
    assert df.Day.to_list() == list(range(13, 32))
    df.to_csv(data / "intensity.csv", index=False)
    # Selected flare summaries have no UTC event times. Do not fabricate alignments.
    for k in ["x", "y"]:
        t = pd.read_csv(root / f"22012064/filtered_h{k}.csv")
        print("flare", k, t.shape)
        t.to_csv(data / f"flare-{k}.csv", index=False)


if __name__ == "__main__":
    granada()
    profiles()
    if len(list((root / "5919944").glob("*.zip.json"))) == 27:
        sources()
