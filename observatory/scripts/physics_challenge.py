"""Independent arithmetic and negative controls for station products."""
import csv
import json
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from statistics import correlation, fmean

import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parents[1] / "data"


def centered(pairs):
    groups = defaultdict(list)
    for key, a, b in pairs:
        groups[key].append((a,b))
    x, y = [], []
    for block in groups.values():
        a, b = zip(*block)
        x.extend(np.subtract(a, fmean(a)))
        y.extend(np.subtract(b, fmean(b)))
    return correlation(x, y)


def horn(previous):
    with (DATA / "hrn.csv").open() as f:
        rows = {datetime.fromisoformat(d["date"]): d for d in csv.DictReader(f)}
    out = {}
    for name, record in previous.items():
        paired = []
        for day, d in rows.items():
            if d["SR_max"] and d[name]:
                paired.append((day.month, float(d["SR_max"]), float(d[name])))
        r = centered(paired)
        assert abs(r-record["month_centered"]["r"]) < 1e-11
        # Exclude the outer percent of either marginal, descriptively.
        a, b = np.quantile(np.asarray(paired)[:,1:], [.01,.99], axis=0)
        trimmed = [(m,x,y) for m,x,y in paired if a[0] <= x <= b[0] and a[1] <= y <= b[1]]
        displacements = []
        for days in [-14,-7,7,14]:
            common = []
            shifted = []
            delays = []
            for day, d in rows.items():
                other = day + timedelta(days=days)
                e = rows.get(other)
                if e and day.month == other.month and d["SR_max"] and d[name] and e[name]:
                    common.append((day.month,float(d["SR_max"]),float(d[name])))
                    shifted.append((day.month,float(d["SR_max"]),float(e[name])))
                    delays.append(d["SR_max_ts"][11:] == e[name+"_ts"][11:])
            displacements.append(dict(offset=days, pairs=len(common), same=centered(common),
                                      shifted=centered(shifted), clock_matches=sum(delays)))
        # Monthly clock coincidence if pairing different dates from the same month.
        matches = []
        for day, d in rows.items():
            if d["SR_max_ts"]:
                others = [e[name+"_ts"][11:] for date,e in rows.items()
                          if date.month == day.month and date != day and e[name+"_ts"]]
                if d[name+"_ts"]:
                    matches.append(others.count(d["SR_max_ts"][11:]) / len(others))
        out[name] = dict(recomputed=r, trimmed_r=centered(trimmed), trimmed_n=len(trimmed),
                         leave_month_out=[centered([p for p in paired if p[0] != m]) for m in range(1,13)],
                         displaced=displacements, same_clock_other_dates=fmean(matches),
                         same_clock_same_date=record["same_bin"]/len(paired))
    return out


def nck():
    with (DATA / "nck.csv").open() as f:
        rows = list(csv.DictReader(f))
    results = []
    for mode in "123":
        keep = [(d["timestamp"][11:16], float(d["f"+mode]), float(d["a"+mode])) for d in rows
                if d["timestamp"][:10] != "2023-02-19" and d["a"+mode] and d["f"+mode]]
        _, x, y = zip(*keep)
        results.append(dict(mode=mode, n=len(keep), without_feb19=correlation(x,y),
                            without_feb19_and_clock_centered=centered(keep)))
    return results


def sn():
    # Parse member names without relying on aggregated counts or inferring station uptime.
    archive = pd.read_csv(DATA / "granada.csv")
    parts = archive.file.str.extract(r"/smplGRTU1_sensor_([01])_(\d{6})\d{4}$").dropna()
    parts[1] = pd.to_datetime(parts[1], format="%y%m%d").dt.strftime("%Y-%m-%d")
    starts = pd.crosstab(parts[1], parts[0]).rename(columns={"0":"files_NS","1":"files_EW"})
    m = pd.read_csv(DATA/"sierra-missing.csv", index_col="date").loc["2013-03-01":"2017-02-28"]
    combined = m.join(starts.reindex(m.index, fill_value=0))
    combined.to_csv(DATA/"sierra-archive-comparison.csv",index_label="date")
    # Apply chapter 6 parameters as a sensitivity, never overwrite release values.
    cuts = dict(NS=dict(p1=(.13,.8),p2=(.1,.8),p3=(.08,.8),f1=(6.8,8.35),
                        f2=(13.18,15.19),f3=(19.15,21.98)),
                EW=dict(p1=(.1,.8),p2=(.08,.8),p3=(.08,.8),f1=(6.7,8.22),
                        f2=(12.82,14.98),f3=(18.4,22.6)))
    data = pd.read_csv(DATA/"sierra.csv.gz", index_col=0)
    results = {}
    for component in ("NS","EW"):
        flags = pd.DataFrame({k: (~data[component+"_"+k].between(*v)) &
                              data[component+"_"+k].notna() for k,v in cuts[component].items()})
        x = data[component+"_f1"]
        exclude = flags.any(axis=1)
        empty = combined[component].eq(144)
        matches = combined["files_"+component].eq(0)
        results[component] = dict(outside={k:int(v) for k,v in flags.sum().items()},
                                  rejected=int(exclude.sum()), f1_median=x.median(),
                                  sensitivity_median=x.mask(exclude).median(),
                                  no_file_starts=int(matches.sum()), no_marks=int(empty.sum()),
                                  no_file_starts_and_no_marks=int((matches & empty).sum()),
                                  absent_dates_no_file_starts=int((matches & combined.published_absence).sum()))
    return results


if __name__ == "__main__":
    earlier = json.loads((DATA / "physics-study.json").read_text())
    report = dict(hrn=horn(earlier["hrn"]), nck=nck(), sn=sn())
    (DATA/"physics-challenge.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
