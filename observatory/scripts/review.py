"""Independent review using the extracted plots, date arithmetic and published adjustments."""

from datetime import timedelta
from pathlib import Path
from statistics import mean
import json, csv
from zipfile import ZipFile
import numpy as np
import cv2
import sys
import networkx as nx
import duckdb

folder = Path(sys.argv[1]) / "5919944"
space = json.loads(Path("data/space.json").read_text())["days"]
db = duckdb.connect()
db.execute("CREATE TABLE obs AS SELECT * FROM read_csv_auto('data/polar.csv')")
print(
    db.sql(
        "select station,channel,count(*),count(hz) from obs group by all order by all"
    ).fetchall()
)
assert db.sql("select count(*) from obs").fetchall()[0][0] == 420096
centers = dict(
    db.sql("""select date,median(hz) from obs
    where station='VER' and channel='NS' and hz is not null group by date""").fetchall()
)
# Eligibility depends on same-hour baseline support. Re-derive using independent SQL.
db.execute("""CREATE TABLE baselines AS
    select a.date, a.hour, a.hz, count(b.hz) as support, mad(b.hz) as spread
    from (select * from obs where station='VER' and channel='NS' and hz is not null) a
    join (select * from obs where station='VER' and channel='NS' and hz is not null) b
    on a.hour=b.hour and abs(a.date-b.date) between 1 and 28
    group by all""")
eligible = set(
    d
    for (d,) in db.sql("""select date from baselines
    where support>=20 and spread>0 group by date
    having count(*)>=20 and count(distinct floor(hour/6))=4""").fetchall()
)
targets = {
    "repeat": lambda d: d.month == d.day,
    "Kp >= 5": lambda d: space[d.isoformat()][3] >= 5,
}
rows = list(csv.DictReader(open("data/contrasts.csv")))
result = {}
for k, is_target in targets.items():
    deltas = []
    count = 0
    for d in sorted(eligible):
        if not is_target(d):
            continue
        pairs = []
        for lag in (7, 14, 21, 28):
            l, r = d - timedelta(days=lag), d + timedelta(days=lag)
            if (
                l in eligible
                and r in eligible
                and not is_target(l)
                and not is_target(r)
            ):
                pairs.append((centers[l] + centers[r]) / 2)
        if pairs:
            deltas.append(centers[d] - mean(pairs))
            count += len(pairs)
    published = next(
        r
        for r in rows
        if r["event"] == k
        and r["station"] == "VER"
        and r["channel"] == "NS"
        and r["outcome"] == "level"
        and r["design"] == "weekly"
        and r["shift"] == "0"
    )
    result[k] = dict(targets=len(deltas), pairs=count, effect=mean(deltas))
    print(k, result[k])
    assert (
        len(deltas) == int(published["matched"])
        and count == int(published["pairs"])
        and abs(mean(deltas) - float(published["effect"])) < 1e-7
    )
# Use a second trace estimator on a fixed sample. Compare saturated pixels with known RGB, instead of column centers.
differences = []
for station, dt in db.sql(
    """select distinct station,date from obs where day(date)=12 and month(date)=12 order by all"""
).fetchall():
    year = dt.year
    rows = db.sql(
        f"select channel,hour,hz,file from obs where station='{station}' and date='{dt}' and hz is not null"
    ).fetchall()
    if not rows:
        continue
    with ZipFile(folder / f"{station.title()}_{year}.zip") as z:
        img = cv2.imdecode(
            np.frombuffer(z.read(rows[0][-1]), np.uint8), cv2.IMREAD_COLOR
        )
    for ch, h, f, _ in rows:
        colors = (
            [(189, 114, 0), (255, 0, 0)] if ch == "NS" else [(25, 83, 217), (0, 128, 0)]
        )
        strip = img[22:414, round(33 + h * 521 / 24) : round(33 + (h + 1) * 521 / 24)]
        mask = np.logical_or.reduce([cv2.inRange(strip, c, c) for c in colors])
        if h >= 17:
            mask[:51] = 0
        yy, xx = np.where(mask)
        if len(set(xx)) >= 11:
            differences.append(abs(8.2 - (np.median(yy) + 1) * 0.7 / 393 - f))
result["trace_check"] = dict(
    paired_hours=len(differences),
    difference_hz_percentiles_50_95_100=np.percentile(
        differences, [50, 95, 100]
    ).tolist(),
)
print(result["trace_check"])
assert len(differences) > 600 and np.median(differences) < 0.003
net = json.loads(Path("data/network.json").read_text())
g = nx.DiGraph()
g.add_nodes_from(n["id"] for n in net["nodes"])
for a, r, b in net["edges"]:
    assert a in g and b in g and r
    g.add_edge(a, b)
assert nx.is_weakly_connected(g)
Path("data/review.json").write_text(json.dumps(result, indent=2))
