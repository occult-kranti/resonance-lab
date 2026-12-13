"""Attach date context without converting local observance names into UTC instants."""

from pathlib import Path
from datetime import datetime, timedelta
from collections import defaultdict
from bisect import bisect_left
import csv, json, gzip, io


def load(name):
    return json.loads(Path("data/" + name + ".json").read_text())


def read(name):
    with open("data/" + name + ".csv") as f:
        return list(csv.DictReader(f))


def export(name, rows):
    with (
        gzip.GzipFile("data/" + name + ".csv.gz", "wb", mtime=0) as f,
        io.TextIOWrapper(f, encoding="utf8", newline="") as out,
    ):
        w = csv.DictWriter(out, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
        print(name, len(rows))


events = defaultdict(list)
for t in load("astro") + load("culture"):
    events[t["date"]].append(t["name"] + " (" + t["group"] + ")")
space = load("space")["days"]


def context(d):
    a = space[d]
    return dict(
        lunar_angle=a[0],
        max_Kp=a[3],
        Ap=a[4],
        F107=a[5],
        Dst=a[6],
        labels=" | ".join(events[d]),
    )


fits = {r["date"]: r for r in read("sierra-fit-daily")}
cells = {
    (r["station"], r["channel"], r["mode"], r["metric"]): {a[0]: a for a in r["dates"]}
    for r in load("days")
}
out = []
for series in load("repeated"):
    st, ch, m, k = (series[f] for f in ["station", "channel", "mode", "metric"])
    for row in series["dates"]:
        d = row["date"]
        r = cells[st, ch, m, k].get(d, [None] * 13)

        def get(key):
            return cells.get((st, ch, 0 if key == "psi" else m, key), {}).get(
                d, [None] * 13
            )[7]

        x = dict(
            date=d,
            station=st,
            channel=ch,
            mode=m,
            metric=k,
            expected=r[1],
            valid=r[2],
            missing=r[3],
            coverage=(r[2] / r[1] if r[1] else None),
            scored=r[5],
            flagged=(r[6] if r[5] else None),
            median=r[7],
            mean=r[8],
            minimum=r[9],
            maximum=r[10],
            sample_sd=r[11],
            eligible=r[12],
            frequency_hz=get("frequency"),
            density=get("p"),
            amplitude=get("amplitude"),
            peak_pT=get("peak"),
            power=get("psi"),
            alt_fit_Q=fits.get(d, {}).get(ch + "_Q_isolated" + str(m))
            if st == "SN"
            else None,
            **context(d),
        )
        for key in ["gaps", "gapSeconds", "anomalies", "anomalySeconds"]:
            x[key] = row[key]
        for key in ["level", "flag_rate", "missing_rate"]:
            for var, val in row[key].items():
                x[key + "_" + var] = " ".join(val) if var == "controls" else val
        out.append(x)
export("repeated-context", out)
# Count readable first-mode one-hour slots that intersect a nominal SN gap.
polar = defaultdict(list)
for r in read("polar"):
    if r["hz"]:
        polar[r["station"] + "_" + r["channel"]].append(
            r["date"] + "T" + r["hour"].zfill(2) + ":00:00+00:00"
        )
for values in polar.values():
    values.sort()
joined = []
for group in ["episodes", "sierra-gaps"]:
    for r in read(group):
        a = r.get("start") or r["start_utc"]
        b = r.get("end") or r["end_utc"]
        day = datetime.fromisoformat(a).replace(hour=0, minute=0)
        last = datetime.fromisoformat(b)
        details = []
        while day < last:
            d = day.date().isoformat()
            details.append(dict(date=d, **context(d)))
            day += timedelta(days=1)
        other = r.get("other", "")
        if group == "sierra-gaps":
            floor = a[:13] + ":00:00+00:00"
            other = " | ".join(
                k
                + " "
                + str(bisect_left(v, b) - bisect_left(v, floor))
                + " readable intersecting F1 slots"
                for k, v in sorted(polar.items())
            )
        joined.append(
            dict(
                id=r["id"],
                register=group,
                start=a,
                end=b,
                other=other,
                context_by_date=json.dumps(
                    details, ensure_ascii=False, separators=(",", ":")
                ),
            )
        )
export("event-context", joined)
