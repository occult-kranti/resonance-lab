"""Independent processing cross-check for the same Sierra Nevada instruments, CC BY-NC 4.0."""
import argparse
import hashlib
import io
import json
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZipFile

import httpx
import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parents[1] / "data"
URL = "https://digibug.ugr.es/bitstream/10481/78098/1/Study_of_Anomalies.zip"
MD5 = "47736efa422c57717ea7d2102fa82fa2"


def fetch(folder):
    folder.mkdir(exist_ok=True, parents=True)
    source = folder / "78098.zip"
    if not source.exists():
        temp = source.with_suffix(".tmp")
        with httpx.stream("GET", URL, timeout=120, follow_redirects=True) as r, temp.open("wb") as f:
            r.raise_for_status()
            for part in r.iter_bytes():
                f.write(part)
        assert hashlib.md5(temp.read_bytes()).hexdigest() == MD5
        temp.replace(source)
    with source.open("rb") as f:
        assert hashlib.file_digest(f, "md5").hexdigest() == MD5
    return source


def audit(source):
    z = ZipFile(source)
    def read(key):
        path = "Study_of_Anomalies/Data/Series/" + key + "_t.npy"
        return np.load(io.BytesIO(z.read(path)), allow_pickle=False)
    missing = read("Ma_t")
    assert missing.dtype == bool and missing.shape == (2133,144)
    grid = pd.date_range("2013-03-01", periods=missing.size, freq="10min", tz="UTC")
    dates = grid[::144].strftime("%Y-%m-%d")
    assert dates[-1] == "2019-01-01"
    primary = pd.read_csv(OUT / "sierra.csv.gz", usecols=["NS_f1","EW_f1"])
    bounds = np.flatnonzero(np.diff(np.r_[False, missing.ravel(), False])).reshape(-1,2)
    events = []
    for a,b in bounds:
        events.append(dict(id=f"SN-fit-{a}", start_utc=grid[a].isoformat(),
                           end_utc=(grid[b-1]+pd.Timedelta(minutes=10)).isoformat(),
                           missing_minutes=(b-a)*10,left_truncated=a==0,right_truncated=b==len(grid)))
    pd.DataFrame(events).to_csv(OUT / "sierra-fit-missing.csv", index=False)
    summary = pd.DataFrame({"date":dates,"absent":missing.sum(axis=1)})
    with source.open("rb") as f:
        meta = dict(url=URL, doi="10.30827/Digibug.78098", license="CC BY-NC 4.0",
                    authors="Jesús Rodríguez-Camacho and Alfonso Salinas Extremera",
                    title="Notebooks to study the anomalies detected in the Schumann resonances at the Sierra Nevada ELF station",
                    station="SN", period="2013-03-01 to 2019-01-01", cadence="10 min",
                    timestamp="Nominal UTC midpoint labels, timestamps checked against sensor array",
                    sha256=hashlib.file_digest(f,"sha256").hexdigest(), bytes=source.stat().st_size,
                    retrieved=datetime.fromtimestamp(source.stat().st_mtime, timezone.utc).date().isoformat(),
                    status="Verified archive, selected Series arrays read",
                    units="f and fp in Hz, p in pT/√Hz, s in Hz (half width at half amplitude), psi in pT² by dimensions. Q_isolated is a dimensionless derived single-component half-power ratio, median of positive fits.",
                    changes="Counts, daily medians and gap audit. Alternate processing of same station, keep separate.")
    for i, comp in enumerate(["NS","EW"]):
        mask = read("Ma_"+str(i))
        assert mask[missing].all()
        stamps = read(f"t_{i}")
        assert np.array_equal(stamps == '0', missing)
        t = pd.to_datetime(stamps[~missing], utc=True, format="mixed")
        midpoint = t + pd.Timedelta(minutes=5)
        error = (midpoint - grid[~missing.ravel()]).total_seconds()
        d = {k:read(f"{k}_{i}") for k in ["sat","psi"]+[f"{v}{m}" for m in range(1,4) for v in ("fp","f","p","s")]}
        # Check Eq. 8 (Salinas et al.) against the provided amplitudes at each
        # component center, rather than inferring width convention from captions.
        d.update({k:read(f"{k}_{i}") for k in ["a","b"]+[f"{v}{m}" for m in range(1,4) for v in ("a","as")]})
        width_errors = []
        for mode in (1,2,3):
            x = d[f"f{mode}"]
            errors = []
            for factor in (1,2):
                with np.errstate(invalid="ignore", divide="ignore"):
                    fitted = d["a"]*x+d["b"] + sum(d[f"a{j}"]/(1+(factor*(x-d[f"f{j}"])/d[f"s{j}"])**2) for j in (1,2,3))
                errors.append(float(np.median(np.abs(fitted[~mask] - d[f"as{mode}"][~mask]))))
            assert errors[0] < 1e-7 and errors[1] > 1e-3
            width_errors.append(dict(mode=mode, half_width_median_absolute_error=errors[0],
                                     full_width_median_absolute_error=errors[1]))
        def med(value):
            return pd.DataFrame(np.where(mask,np.nan,value)).median(axis=1).to_numpy()
        summary[f"{comp}_accepted"] = (~mask).sum(axis=1)
        summary[f"{comp}_masked_present"] = (mask & ~missing).sum(axis=1)
        summary[f"{comp}_any_saturation"] = ((d["sat"]>0) & ~missing).sum(axis=1)
        summary[f"{comp}_psi"] = med(d["psi"])
        for mode in (1,2,3):
            for k in ("fp","p","f","s"):
                name=k+str(mode)
                summary[comp+"_"+name] = med(d[name])
            f, width = d[f"f{mode}"], d[f"s{mode}"]
            summary[f"{comp}_Q_isolated{mode}"] = med(np.divide(f,2*width*np.sqrt(np.sqrt(2)-1),
                out=np.full_like(f,np.nan), where=(width>0) & (f>0) & (d[f"a{mode}"]>0)))
        previous = primary[comp+"_f1"].to_numpy()
        other = np.where(mask,np.nan,d['fp1']).ravel()[:len(previous)]
        absent = missing.ravel()[:len(previous)]
        meta[comp] = dict(width_tests=width_errors, accepted=int((~mask).sum()), masked_present=int((mask & ~missing).sum()),
                          any_saturation=int(summary[f"{comp}_any_saturation"].sum()),
                          labels_error_gt_300s=int((abs(error)>300).sum()),
                          missing_in_both=int((np.isnan(previous) & absent).sum()),
                          primary_empty_supplement_present=int((np.isnan(previous) & ~absent).sum()),
                          jointly_accepted=int(np.isfinite(previous-other).sum()),
                          median_abs_f1_discrepancy_hz=float(np.nanmedian(abs(previous-other))))
    z.close()
    summary.to_csv(OUT / "sierra-fit-daily.csv",index=False,float_format="%.9g")
    (OUT / "sierra-fit-source.json").write_text(json.dumps(meta,indent=2,ensure_ascii=False)+"\n")
    print(meta)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--cache",type=Path,default=".cache/station-products")
    audit(fetch(parser.parse_args().cache))
