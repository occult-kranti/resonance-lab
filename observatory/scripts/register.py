"""Combine acquisition ledgers. Null means unresolved. Context files retain full domain-specific ledgers."""

import csv
import fnmatch
import json
from pathlib import Path


def data(name):
    return json.loads(Path("data/" + name + ".json").read_text())


def table(path):
    with open(path) as f:
        return list(csv.DictReader(f))


stations = {s["id"]: s for s in data("stations")}
fields = "id url station country coordinates instrument channel units cadence coverage native_time utc_conversion retrieved bytes sha256 license redistribution method quality status attribution".split()
out = []


def row(key, r, **extra):
    loc = stations.get(r.get("station"), {})
    base = dict(
        id=key,
        url=r.get("url", r.get("URL")),
        station=r.get("station"),
        country=r.get("country", loc.get("country")),
        coordinates=r.get(
            "coordinates", f"{loc['lat']}, {loc['lon']}" if loc else None
        ),
        instrument=r.get("instrument"),
        channel=r.get("channel", r.get("channels")),
        units=r.get("units"),
        cadence=r.get("cadence", r.get("rate")),
        coverage=r.get("coverage", r.get("period")),
        native_time=r.get(
            "zone", r.get("time", r.get("time_basis", r.get("timestamp")))
        ),
        utc_conversion=r.get(
            "zone", r.get("time", r.get("time_basis", r.get("timestamp")))
        ),
        retrieved=r.get(
            "retrieved", r.get("retrieved_utc", r.get("retrieved_utc_date"))
        ),
        bytes=r.get("size", r.get("bytes")),
        sha256=r.get("sha256"),
        license=r.get("license", r.get("rights", r.get("reuse"))),
        redistribution="See per-record license and required credit",
        method=r.get(
            "method", r.get("extraction", r.get("changes", r.get("modifications")))
        ),
        quality=r.get("flags", r.get("quality")),
        status=r.get("status", r.get("response")),
        attribution=r.get("authors", r.get("creators")),
    )
    base.update(extra)
    out.append(
        {
            k: json.dumps(v, ensure_ascii=False) if type(v) in (list, dict) else v
            for k, v in base.items()
        }
    )


for i, r in enumerate(data("station-sources")):
    row("station-" + str(i), r)
row(
    "sierra-archive",
    data("sierra-archive"),
    redistribution="Metadata and verification only",
    attribution=data("sierra-archive")["author"],
    method="ZIP member validation",
    native_time="UTC",
    utc_conversion="none",
)
for i, r in enumerate(data("station-candidates")):
    row("candidate-" + str(i), r, redistribution="Withheld")
for f in ["sierra-source", "sierra-fit-source"]:
    row(
        f,
        data(f),
        cadence="10 min",
        units="Hz, pT/√Hz, pT² by dimensions, fit-specific widths and ratios",
        instrument="NS and EW magnetometers, 256 Hz nominal",
        channel="NS/EW, modes 1–3 and band integral",
        redistribution="Attribution and noncommercial use only",
    )
for r in data("deposits"):
    key = r["file"]
    if r["doi"].endswith("5919944") and key.endswith(".zip"):
        site = key[:3].upper()
        row(
            key,
            dict(r, station=site),
            instrument="ELF magnetic antennas",
            channel="NS/EW mode 1 and spectrogram",
            units="Hz, relative palette",
            cadence="daily chart, hourly trace summary",
            coverage=key[4:8],
            native_time="UT",
            utc_conversion="UT as UTC at hourly precision",
            method="PNG axes, color segmentation and display reduction",
            quality="See polar-images.csv and spectrum-exclusions.json",
        )
    elif r["doi"].endswith("4276361"):
        site = key.split("_")[0]
        p = data("profiles")[key[:-4]]
        cols = list(p["values"])
        row(
            key,
            dict(r, station=site),
            channel=key.split("_")[1][:-4],
            instrument="electric antenna" if site == "NCK" else "magnetic coils",
            units=p["units"],
            coverage=cols[1] + " to " + cols[-1],
            cadence="monthly composite, " + str(len(p["values"]["Hour"])) + " UT bins",
            native_time="UT",
            utc_conversion="aggregate only",
            method="TSV profiles",
            quality="No daily support",
        )
    elif key == "19days.txt":
        row(
            key,
            r,
            channel="Global and regional intensity",
            units="normalized",
            coverage="2019-01-13/31",
            cadence="daily",
            method="delimited values",
            quality="no clear UTC alignment",
        )
    elif key.endswith(".csv"):
        row(
            key,
            r,
            channel=key,
            instrument="Metronix magnetometer",
            units="see README_en.docx",
            method="CSV",
            quality="217 selected events, no daily control grid",
        )
    else:
        row(key, r, method="source documentation")
methods = data("archive-methods")
for key, r in data("archive-discovery").items():
    m = next(
        (
            v
            for v in methods.values()
            if isinstance(v, dict)
            and any(fnmatch.fnmatchcase(key, k) for k in v["keys"])
        ),
        {},
    )
    row("archive-" + key, {**m, **r}, redistribution="metadata only")
for r in table("data/wera-index.csv"):
    row(
        r["series"] + "-" + r["month"],
        {**methods["wera_monthly"], **r},
        coverage=r["month"],
        redistribution="metadata only",
    )
for i, r in enumerate(table("data/ranges.csv") + table("data/segment.csv")):
    row(
        "range-" + str(i),
        dict(r, station="SN", license="CC BY 4.0"),
        method="ZIP byte range " + r["start"] + " to " + r["end"] + " exclusive",
        quality="Not a full-file SHA",
        status="verified HTTP range",
        instrument="magnetometers",
        channel="NS/EW",
        units="ADC counts",
        cadence="256 Hz nominal",
        coverage="2013–17 directory or 2015-01-01 segment",
        native_time="UTC",
        utc_conversion="none",
        attribution="Salinas et al. See record in URL",
    )
for i, r in enumerate(table("reports/2-space-inputs.csv")):
    row(
        "context-" + str(i),
        r,
        channel=r["file"],
        status="retrieved",
        method="scripts/space.py",
        license="See reports/2-space.md and reports/5-space.md",
        redistribution="Context products only, retain source credits",
    )
for i, r in enumerate(table("reports/culture-sources.csv")):
    row(
        "calendar-" + str(i),
        r,
        method=r["purpose"],
        status=r["http"],
        redistribution=r["reuse"],
    )
assert len(out) == len(set(x["id"] for x in out))
with open("data/source-register.csv", "w") as f:
    w = csv.DictWriter(f, fields)
    w.writeheader()
    w.writerows(out)
print(len(out), "source records")
