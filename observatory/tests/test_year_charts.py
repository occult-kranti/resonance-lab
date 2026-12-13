"""Read the published annual products back, independently of the drawing loop."""

import gzip
import hashlib
import json
from datetime import date, timedelta
from pathlib import Path
from zipfile import ZipFile

from PIL import Image

from scripts.year_charts import COLORS, dates

DATA = Path(__file__).resolve().parents[1] / "data"
OUT = DATA / "years"
INDEX = json.loads((OUT / "index.json").read_text())
YEARS = INDEX["years"]
VALUES = json.loads((OUT / "values.json").read_text())


def test_every_calendar_year_and_download():
    last = date.fromisoformat(INDEX["through"]).year
    assert [r["year"] for r in YEARS] == list(range(1993, last + 1))
    assert (
        sum(r["days"] for r in YEARS) == (date(last + 1, 1, 1) - date(1993, 1, 1)).days
    )
    assert sum(r["days"] for r in YEARS if r["year"] <= 2026) == 12418
    assert (OUT / INDEX["archive"]).stat().st_size == INDEX["size"]
    height = sum(h + 3 for _, _, h in INDEX["tracks"].values())
    with ZipFile(OUT / INDEX["archive"]) as z:
        assert z.testzip() is None
        assert len(z.namelist()) == len(YEARS) + 1
        assert (
            z.read("sources-and-methods.md")
            == (DATA.parent / "docs" / "years.md").read_bytes()
        )
        for r in YEARS:
            y = r["year"]
            days = (date(y + 1, 1, 1) - date(y, 1, 1)).days
            assert days == r["days"] == len(dates(y))
            assert dates(y)[-1] == f"{y}-12-31"
            assert all(len(v) == days for v in VALUES[str(y)].values())
            source = OUT / r["file"]
            assert z.read(r["file"]) == source.read_bytes()
            assert hashlib.sha256(source.read_bytes()).hexdigest() == r["sha256"]
            with Image.open(source) as image:
                assert image.format == "PNG"
                assert image.size == (r["width"], r["height"])
                assert image.width == 280 + 8 * days
                assert str(y) in image.info["Title"]
                assert image.info["Source"]
                image.verify()
            with Image.open(OUT / f"strip-{y}.png") as tile:
                assert tile.size == (days * 8, height)
                rendered = tile.convert("RGBA")
                pos = 0
                for k, (_, _, h) in INDEX["tracks"].items():
                    assert (rendered.getpixel((0, pos + h // 2))[3] == 255) == (
                        k in r["tracks"]
                    )
                    pos += h + 3


def test_spectral_support_agrees_with_daily_explorer():
    approved = json.loads((DATA / "dates.json").read_text())
    removed = json.loads((DATA / "spectrum-exclusions.json").read_text())
    for site, total in [("VER", 6423), ("SOU", 2253)]:
        found = set()
        for y in YEARS:
            mask = y["spectra"].get(site)
            if mask:
                assert len(mask) == y["days"]
                found.update(
                    (date(y["year"], 1, 1) + timedelta(days=i)).isoformat()
                    for i, v in enumerate(mask)
                    if v == "1"
                )
        assert len(found) == total
        assert found == set(approved[site]) - set(removed[site])


def test_calendar_offsets_not_compressed_across_gaps():
    order = json.loads((DATA / "spectra" / "index.json").read_text())
    for year, d in [(2002, "03-06"), (2009, "12-31"), (2020, "02-29"), (2020, "12-31")]:
        y = next(r for r in YEARS if r["year"] == year)
        labels = order["Ver_" + str(year)]
        day = f"{year}-{d}"
        if day not in labels:
            day = labels[-1]
        within = (date.fromisoformat(day) - date(year, 1, 1)).days
        assert y["spectra"]["VER"][within] == "1"
        with gzip.open(DATA / "spectra" / f"Ver_{year}.bin.gz") as stream:
            stream.seek(labels.index(day) * 17280)
            raw = stream.read(17280)
        with Image.open(OUT / y["file"]) as image:
            for band in [0, 1]:
                for level in (0, 25, 50, 59):
                    for block in (0, 3, 7):
                        k = band * 8640 + level * 144 + block * 18
                        values = [x for x in raw[k : k + 18] if x]
                        avg = round(sum(values) / len(values)) if values else 0
                        x = INDEX["left"] + 8 * within + block
                        top = y["bounds"][0] + band * (300 + 114)
                        assert image.getpixel((x, top + level * 5 + 2)) == tuple(
                            COLORS[avg]
                        )
            if year == 2002:
                # Before the first archive day the full year keeps its hatched margin.
                assert image.getpixel((INDEX["left"] + 4, y["bounds"][0] + 80)) in [
                    (25, 39, 56),
                    (44, 64, 83),
                ]


def test_coverage_is_not_signal():
    for y in (2021, 2022):
        record = VALUES[str(y)]
        assert {
            "captures",
            "feed",
            "fchu",
            "fchuH",
            "fchuD",
            "esk",
            "ath",
            "abi",
            "kil",
        } <= set(record)
        assert any(
            cnt and power is None for cnt, power in zip(record["kil"], record["fchuH"])
        )
        assert all(
            v is None or bool(present)
            for v, present in zip(record["fchuD"], record["fchu"])
        )
    feed = [
        x for year in VALUES.values() for x in year.get("feed", []) if x is not None
    ]
    assert sum(feed) == 63984
    assert feed.count(0) * 24 == 5688
    assert VALUES["2026"]["feed"][-1] is None
    assert VALUES["2026"]["sample"][86] == 7.865
    assert VALUES["2024"]["HRNEW"][226] is None  # August 14
    assert sum(v is not None for v in VALUES["2023"]["NCKEz"]) == 11
    assert VALUES["2020"]["feed"][63] == 0
    assert VALUES["2020"]["VERNS"][63] is not None


def test_every_signal_point_matches_published_daily_medians():
    for s in json.loads((DATA / "days.json").read_text()):
        if s["mode"] != 1 or s["metric"] not in ("frequency", "peak"):
            continue
        key = s["station"] + s["channel"]
        for row in s["dates"]:
            d = date.fromisoformat(row[0])
            assert VALUES[str(d.year)][key][d.timetuple().tm_yday - 1] == row[7]
