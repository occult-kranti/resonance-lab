"""Acquire and check CC BY 4.0 NCK and HRN tables. Never expand monthly profiles into days."""
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZipFile
import argparse
import hashlib
import json

import numpy as np
import pandas as pd
import requests

OUT = Path(__file__).resolve().parents[1] / "data"


def cached(url, path):
    if not path.exists():
        r = requests.get(url, timeout=40)
        r.raise_for_status()
        path.write_bytes(r.content)
    return path.read_bytes()


def retrieve(raw):
    raw.mkdir(parents=True, exist_ok=True)
    records = []
    for doi in ("13220677", "19386232", "20330408"):
        metadata = json.loads(cached("https://zenodo.org/api/records/" + doi, raw / doi))
        m = metadata["metadata"]
        assert m["license"]["id"] == "cc-by-4.0"
        for f in sorted(metadata["files"], key=lambda x: x["key"]):
            key, url = f["key"], f["links"]["self"]
            if not key.startswith(("NCK_", "peak_and_timing_")):
                continue
            p = raw / key
            assert p.parent == raw and url.startswith(f"https://zenodo.org/api/records/{doi}/files/")
            b = cached(url, p)
            assert len(b) == f["size"] and "md5:" + hashlib.md5(b).hexdigest() == f["checksum"]
            desc = dict(station="NCK", country="Hungary", lat=47.6, lon=16.7, channel="Ez",
                        instrument="ball antenna, complex demodulation, 100 Hz", zone="UT as UTC",
                        units="Hz", flags="profile", method="TSV unpivot", coverage=key[7:-4], cadence="monthly x UT hour")
            if "2023_" in key:
                desc.update(cadence="30 min", flags="short window, NaN preserved",
                            units="Hz" if "_f" in key else "source amplitude units unspecified")
            elif "1996_" in key:
                desc.update(zone="dates only", cadence="unknown", method="source day x sample index",
                            flags="intra-day time unspecified")
            elif "ENSO" in key:
                desc.update(coverage="Jun-Jul 1996–99 & May-Jun 2008–11", cadence="bimonthly x UT hour")
            elif key.endswith(".zip"):
                desc.update(coverage="1993-07-09 to 2016-12-31", zone="date only, no UTC conversion",
                            units="Pearson r", cadence="daily", method="join by date, preserve None as null",
                            flags="derived, quality flag 1 = quality below 0.5, unequal to cavity Q")
            elif key.startswith("peak"):
                desc.update(station="HRN", country="Norway", lat=77.0, lon=15.6, channel="H EW, mode 1",
                            instrument="magnetic sensor unspecified, MTG LI and WWLLN AE comparison",
                            units="pT, flash/group/stroke counts per 12 min", cadence="daily peaks 11–19 UT",
                            coverage="2024-08-01 to 2025-07-31", flags="includes later manual exclusions",
                            method="parse date, normalize UT to UTC and NaN to null")
            records.append(dict(**desc, url=url, doi=m["doi"], title=m["title"],
                                authors=[a["name"] for a in m["creators"]], license="CC BY 4.0",
                                retrieved=datetime.fromtimestamp(p.stat().st_mtime, timezone.utc).date().isoformat(),
                                size=len(b), sha256=hashlib.sha256(b).hexdigest(), status="download verified"))
    (OUT / "station-sources.json").write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n")


def save(name, table):
    assert table.index.is_unique and table.index.is_monotonic_increasing
    print(name, len(table), table.isna().sum().to_dict())
    table.to_csv(OUT / (name + ".csv"), date_format="%Y-%m-%dT%H:%M:%SZ")


def horn(raw):
    table = pd.read_csv(raw / "peak_and_timing_2024_08_2025_07.csv")
    dates = pd.to_datetime(table.pop("date"), format="%Y.%m.%d")
    assert list(dates) == list(pd.date_range("2024-08-01", "2025-07-31"))
    for col in table.columns[1::2]:
        t = pd.to_datetime(table[col], format="%Y.%m.%d %H:%M")
        assert t.isna().equals(table[col[:-3]].isna())
        assert ((t.dt.normalize() == dates) | t.isna()).all()
        assert (t.dropna().dt.minute % 12 == 0).all()
        assert t.dropna().dt.hour.between(11, 19).all()
        table[col] = t
    table.index = dates.dt.strftime("%Y-%m-%d")
    save("hrn", table)


def read(p):
    return pd.read_csv(p, sep="\t", index_col=0).dropna(how="all", axis=1)


def nck(raw):
    tables = {}
    for v in ["f1", "f2", "f3", "a1", "a2", "a3"]:
        t = read(raw / f"NCK_{v}_2023_02_10-20.txt")
        assert list(t.index) == [i / 2 for i in range(48)]
        dates = pd.to_datetime(t.columns, format="%Y/%m/%d")
        assert list(dates) == list(pd.date_range("2023-02-10", "2023-02-20"))
        tables[v] = t.T.to_numpy().ravel()
    save("nck", pd.DataFrame(tables, index=pd.date_range("2023-02-10", periods=528, freq="30min", name="timestamp")))
    tables = {}
    for v, years in [("f1", "1994-2014"), ("f2", "1994-2009"), ("f3", "2000-2009")]:
        t = read(raw / f"NCK_{v}_{years}.txt")
        assert list(t.columns) == [f"{h} UT" for h in range(24)]
        t.columns = range(24)
        t.index = t.index.str.replace("/", "-")
        tables[v] = t.stack(future_stack=True)
    monthly = pd.DataFrame(tables).sort_index()
    monthly.index.names = ["month", "ut"]
    save("nck-monthly", monthly)
    special = pd.read_csv(raw / "NCK_f1_1996_03_05-10.txt", sep="\t").dropna(how="all", axis=1)
    special.columns = ["1996-" + s.replace("/", "-") for s in special.columns]
    special.index.name = "sample_index"
    save("nck-1996", special)
    path = raw / 'NCK_f1_ENSO.txt'
    rows = [line.rstrip().split('\t') for line in path.read_text().splitlines()]
    assert all(len(row) == 9 for row in rows)
    enso = pd.DataFrame(rows[1:], columns=rows[0]).set_index('Time [UT]').astype(float)
    enso.columns = enso.columns.str.strip(",")
    save("nck-enso", enso)


def derived(raw):
    table = pd.DataFrame(index=pd.date_range("1993-07-09", "2016-12-31", name="date"))
    with ZipFile(raw / "NCK_SR_DPFV_correlations.zip") as z:
        for mode in ("1", "2"):
            for month in ("January", "July"):
                with z.open(f"NCK_SR_mode{mode}_{month}_DPFV_correlations.txt") as f:
                    t = pd.read_csv(f, sep=r"\s+", names=["year","month","day","r","flag"], skiprows=1)
                dates = pd.to_datetime(t[["year","month","day"]])
                assert list(dates) == list(table.index)
                assert t.r.dropna().between(-1, 1).all() and t.flag.isin([0, 1]).all()
                table[month[:3].lower() + mode] = t.r.to_numpy()
                if month == "January":
                    flag = t.flag
                else:
                    assert flag.equals(t.flag)
            table["flag" + mode] = flag.to_numpy()
    table.index = table.index.strftime("%Y-%m-%d")
    save("nck-dpfv", table)
    # Civil dates, time zone unspecified. A gap in a derived statistic can
    # reflect insufficient fit quality. No UTC boundaries are inferred.
    gaps = []
    for mode in ("1", "2"):
        missing = table["jan" + mode].isna().to_numpy()
        assert np.array_equal(missing, table["jul" + mode].isna())
        bounds = np.flatnonzero(np.diff(np.r_[False, missing, False])).reshape(-1, 2)
        assert (bounds[:, 1] - bounds[:, 0]).sum() == missing.sum()
        for i, j in bounds:
            stop = (pd.Timestamp(table.index[j-1]) + pd.Timedelta(days=1)).date().isoformat()
            gaps.append(dict(id=f"NCK-DPFV-{mode}-{table.index[i]}", channel="Ez", mode=mode,
                             start_date=table.index[i], exclusive_end_date=stop, days=j-i,
                             previous=table.index[i-1] if i else "",
                             following=table.index[j] if j < len(table) else "",
                             left_truncated=i == 0, right_truncated=j == len(table),
                             status="derived January and July r absent", doi="10.5281/zenodo.19386232"))
    pd.DataFrame(gaps).to_csv(OUT / "nck-dpfv-gaps.csv", index=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", default=".cache/station-products", type=Path)
    raw = parser.parse_args().cache
    OUT.mkdir(exist_ok=True)
    retrieve(raw)
    horn(raw)
    nck(raw)
    derived(raw)
