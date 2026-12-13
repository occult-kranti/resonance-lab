"""Noncommercial research use. Normalize Sierra Nevada station ten-minute spreadsheets."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
from zipfile import ZipFile
import httpx
import pandas as pd
import numpy as np
from datetime import datetime, timezone

OUT = Path(__file__).resolve().parents[1] / "data"
URL = 'https://digibug.ugr.es/bitstream/10481/78099/1/SSA_Principal_Components_SR.zip'
ROOT = 'SSA_Principal_Components_SR/'
DATES = pd.date_range("2013-03-01", "2018-08-15")
GRID = pd.date_range(DATES[0], periods=144 * len(DATES), freq="10min", name="timestamp")


def parse(b):
    # This versioned XLSX stores all headers as shared strings and numeric
    # observations as sparse cells, omitting blank cells entirely.
    with ZipFile(io.BytesIO(b)) as x:
        labels = re.findall(r"<t>(.*?)</t>", x.read("xl/sharedStrings.xml").decode())
        sheet = x.read("xl/worksheets/sheet1.xml").decode()
    assert labels == list(GRID[:144].strftime("%H:%M")) + list(DATES.strftime("%Y-%m-%d"))
    assert list(map(int, re.findall(r't="s"><v>(\d+)</v>', sheet))) == list(range(len(labels)))
    cols = {}
    for i in range(2, 146):
        a, b = divmod(i-1, 26)
        cols[(chr(64+a) if a else "") + chr(65+b)] = i-2
    cells = re.findall(r'<c r="([A-Z]+)(\d+)"><v>([^<]+)</v></c>', sheet)
    assert sheet.count("<c ") == len(cells) + len(labels)
    indices = np.fromiter(((int(r)-2)*144 + cols[c] for c,r,v in cells), dtype=int)
    assert np.all(np.diff(indices) > 0)
    values = np.full(len(GRID), np.nan)
    values[indices] = np.array([v for c,r,v in cells], dtype=float)
    assert np.isfinite(values[indices]).all()
    return values


def load(cache):
    cache.mkdir(exist_ok=True, parents=True)
    source = cache / "78099.zip"
    if not source.exists():
        r = httpx.get(URL, timeout=120, follow_redirects=True)
        r.raise_for_status()
        assert hashlib.md5(r.content).hexdigest() == 'dd3ef29e6caf94179863a17e3a995e26'
        source.write_bytes(r.content)
    b = source.read_bytes()
    assert hashlib.md5(b).hexdigest() == 'dd3ef29e6caf94179863a17e3a995e26'
    data = {}
    with ZipFile(source) as z:
        for i, component in enumerate(["NS", "EW"]):
            for key in ["fp1","fp2","fp3","p1","p2","p3","psi"]:
                name = component + "_" + key.replace("fp", "f")
                col = data[name] = parse(z.read(f"{ROOT}{key}_{i}.xlsx"))
                print(name, np.isfinite(col).sum(), np.nanpercentile(col,[0,25,50,75,100]), flush=True)
    return pd.DataFrame(data, index=GRID)


def registers(data, source):
    meta = dict(station="SN", name="Sierra Nevada, Poqueira", country="Spain",
                latitude=37+2/60, longitude=-(3+19/60), altitude_m=2500,
                authors=["Jesús Rodríguez-Camacho", "Alfonso Salinas Extremera"],
                title="Application of Singular Spectrum Analysis to the Schumann resonances measured at Sierra Nevada",
                license="CC BY-NC 4.0", license_url="https://creativecommons.org/licenses/by-nc/4.0/",
                doi="10.30827/digibug.78099", url=URL,
                retrieved=datetime.fromtimestamp(source.stat().st_mtime, timezone.utc).date().isoformat(),
                bytes=source.stat().st_size, sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                status="verified using OAI-PMH METS MD5", instrument="NS and EW magnetometers, 256 Hz nominal",
                channels="NS sensor 0, EW sensor 1. f1–3 peak Hz, p1–3 peak pT/√Hz, psi 6.35–23.75 Hz integrated power, pT² by dimensions",
                time_basis="UTC time grid. Interval midpoints rounded to nearest 10 min per thesis §6.1. Half-open gaps refer to absent labels, not physical start or stop instants.",
                coverage="[2013-03-01, 2018-08-16)", quality="possible fit masks or absent measurements. Post-February 2017 quality caution in thesis introduction.",
                modifications="14 spreadsheets reshaped, blank cells preserved, hourly medians from at least three of six marks",
                references=["https://digibug.ugr.es/handle/10481/80703?show=full","https://doi.org/10.1016/j.cageo.2022.105148"])
    (OUT / "sierra-source.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n")
    absent = {}
    for comp in ["NS", "EW"]:
        cols = data.filter(regex="^" + comp + "_")
        absent[comp] = cols.isna().all(axis=1).to_numpy()
        assert np.array_equal(absent[comp], cols.isna().any(axis=1))
    absent["NS+EW"] = absent["NS"] & absent["EW"]
    step = pd.Timedelta(minutes=10)
    def utc(i):
        return (GRID[0] + i*step).tz_localize("UTC")
    rows = []
    for comp, mask in absent.items():
        bounds = np.flatnonzero(np.diff(np.r_[False, mask, False])).reshape(-1, 2)
        assert (bounds[:, 1] - bounds[:, 0]).sum() == mask.sum()
        for i,j in bounds:
            start, end = utc(i), utc(j)
            cause = "unknown or masked fit"
            if start.date().isoformat() == "2014-07-02" and j-i >= 180:
                cause = "probable technical failure per thesis ch. 6 (Fig. 6.36)"
            if start.date().isoformat() in ("2017-02-26","2017-04-01") and j-i >= 1000:
                cause = "consistent with reported technical failure, dates uncertain (thesis intro)"
            rows.append(dict(id=f"SN-{comp}-{i}",station="SN",channel=comp,modes="1,2,3 and psi",
                             start_utc=start.isoformat(), end_utc=end.isoformat(),
                             local_start=start.tz_convert("Europe/Madrid").isoformat(),
                             local_end=end.tz_convert("Europe/Madrid").isoformat(),
                             seconds=(j-i)*600, minutes=(j-i)*10, hours=(j-i)/6, days=(j-i)/144,
                             start_truncated=i==0, end_truncated=j==len(GRID),
                             previous=utc(i-1).isoformat() if i else "",
                             following=end.isoformat() if j<len(GRID) else "",
                             confidence="high for missing spreadsheet cells", cause=cause,
                             source=meta["doi"]))
    events = pd.DataFrame(rows).sort_values("seconds", ascending=False)
    events.to_csv(OUT / "sierra-gaps.csv", index=False, float_format="%.8g")
    print(events.groupby("channel").minutes.agg(["count","sum","max"]))
    d = pd.DataFrame(absent, index=GRID).groupby(GRID.strftime("%Y-%m-%d")).sum()
    named = [("2014-07-02","2014-07-03"),("2014-11-05","2014-11-18"),("2016-07-04","2016-07-06")]
    d["published_absence"] = False
    for start, end in named:
        d.loc[start:end,"published_absence"] = True
        print(d.loc[start:end])
    d.to_csv(OUT / "sierra-missing.csv", index_label="date")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", type=Path, default=".cache/station-products")
    cache = parser.parse_args().cache
    data = load(cache)
    registers(data, cache / "78099.zip")
    g = data.groupby(data.index.floor("h"))
    hourly = g.median().where(g.count() >= 3)
    hourly.to_csv(OUT / "sierra-hourly.csv", date_format="%Y-%m-%dT%H:%M:%SZ", float_format="%.9g")
    data.to_csv(OUT / "sierra.csv.gz", date_format="%Y-%m-%dT%H:%M:%SZ", compression={"method":"gzip","compresslevel":5,"mtime":0})
