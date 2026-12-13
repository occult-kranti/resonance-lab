"""Offline checks of native station signals, indices and incremental releases."""

import hashlib
import json
from datetime import date
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from scripts import recent_data as source
from scripts import refresh_year as updates
from scripts import year_charts as annual

DATA = Path(__file__).resolve().parents[1] / "data"
RECENT = DATA / "recent"
INDEX = json.loads((DATA / "years/index.json").read_text())
VALUES = json.loads((DATA / "years/values.json").read_text())


def read(name):
    return json.loads((RECENT / name).read_text())


def test_snapshots_match_observed_bins_and_archive_days():
    files = read("fchu-index.json")
    assert set(range(2021, 2027)) <= {int(d[:4]) for d in files}
    for day, entry in files.items():
        year = day[:4]
        i = date.fromisoformat(day).timetuple().tm_yday - 1
        item = read(entry["product"])
        assert (
            entry["productSha256"]
            == hashlib.sha256((RECENT / entry["product"]).read_bytes()).hexdigest()
        )
        assert (
            entry["prefixSha256"] == item["sha256"]
            and item["date"] == day
            and item["duration"] == 180
        )
        for ch in "HD":
            grid = np.array(item[ch + "map"], dtype=float)
            assert grid.shape == (120, 17)
            assert np.isfinite(grid).any(axis=0).sum() == item["windows"][ch]
            expected = source.band(item[ch])
            assert VALUES[year]["fchu" + ch][i] == expected
            assert source.band(item[ch][:28] + [None] + item[ch][29:]) is None
    for y, record in VALUES.items():
        if "fchu" not in record:
            continue
        assert sum(n == 1 for n in record["fchu"]) == sum(
            d.startswith(y) and any(read(r["product"])["windows"].values())
            for d, r in files.items()
        )


def test_plate_coil_time_frequency_mapping():
    for y in range(2021, 2027):
        meta = next(r for r in INDEX["years"] if r["year"] == y)
        d = f"{y}-01-01"
        raw = read("FCHU-" + d + ".json")
        with Image.open(DATA / "years" / meta["file"]) as im:
            for j, ch in enumerate("HD"):
                for k in [0, 31, 57, 119]:
                    for c in [0, 8, 16]:
                        v = raw[ch + "map"][k][c]
                        if v is None:
                            continue
                        ix = round(1 + 39 * min(1, max(0, (v + 25) / 25)))
                        w = round(8 * meta["days"] / 12) - 10
                        x = INDEX["left"] + int((c + 0.5) * w / 17)
                        z = meta["inset"][0] + 251 * j + 2 * (119 - k)
                        assert im.getpixel((x, z)) == tuple(annual.COLORS[ix])
            for j, k in enumerate(("esk", "kil", "abi", "ath")):
                for i, v in enumerate(VALUES[str(y)][k]):
                    pixel = im.getpixel(
                        (INDEX["left"] + 8 * i + 2, meta["listingTop"] + 40 * j + 12)
                    )
                    assert (pixel == (133, 190, 255)) == (v == 1)


def test_index_counts_and_uncertain_coverage():
    index = read("isee-index.json")
    assert (
        sum(len(v) for y in index.values() for v in y["station"]["sites"].values())
        >= 21350
    )
    assert (
        sum(len(set(d["dates"])) for d in read("sgo-index.json")["stations"].values())
        >= 4344
    )
    assert sum(sum(v == 1 for v in r.get("esk", [])) for r in VALUES.values()) >= 1397
    empty = "2023-06-01"
    bgs = read("bgs-proof.json")
    assert any(
        r["url"].endswith(empty) and "uniform" in r["verification"]
        for r in bgs["samples"]
    )
    assert VALUES["2023"]["esk"][date.fromisoformat(empty).timetuple().tm_yday - 1] == 1
    assert {r["year"] for r in read("tomsk-confirmed.json")["examples"]} >= set(
        range(2021, 2027)
    )


def test_poland_inputs_and_units():
    for day, exposure in [("2022-01-15", 20), ("2023-09-01", 600)]:
        product = read(day + ".json")
        assert product["date"] == day
        assert product["metadata"]["secondsSampledPerColumn"] == exposure
        assert "count" in product["metadata"]["units"]
        for key in ("NS", "EW"):
            assert np.shape(product[key]) == (80, 144)
            assert np.isfinite(product[key]).all()


def test_uk_rollover_refuses_erasures_and_diverging_components(tmp_path, monkeypatch):
    monkeypatch.setattr(updates, "ROOT", tmp_path)
    path = tmp_path / "bgs-proof.json"
    source.put(path, {"years": {}})
    days = ["2026-12-30", "2026-12-31", "2027-01-01", "2027-01-03", "2027-01-04"]

    def response(url):
        return json.dumps({"availability": {"CH1-North": days, "CH2-East": days}}), {}

    monkeypatch.setattr(updates, "request", response)
    cutoff = date(2027, 1, 3)
    assert updates.uk(cutoff) == {2026, 2027}
    assert updates.uk(cutoff) == set()
    assert json.loads(path.read_text())["years"]["2027"]["listed_utc_intervals"] == [
        ["2027-01-01", "2027-01-02"],
        ["2027-01-03", "2027-01-04"],
    ]
    saved = path.read_bytes()
    days.remove("2027-01-01")
    with pytest.raises(ValueError):
        updates.uk(cutoff)
    monkeypatch.setattr(
        updates,
        "request",
        lambda url: (
            json.dumps({"availability": {"CH1-North": days, "CH2-East": days[1:]}}),
            {},
        ),
    )
    with pytest.raises(ValueError):
        updates.uk(cutoff)
    assert path.read_bytes() == saved


def test_sample_sheet_reuses_annual_pixels_and_respects_missingness():
    assert (
        INDEX["valuesSHA256"]
        == hashlib.sha256((DATA / "years" / "values.json").read_bytes()).hexdigest()
    )
    for row in INDEX["years"]:
        if row["year"] < 2021:
            continue
        y = row["year"]
        with Image.open(DATA / "years" / f"months-{y}.png") as wall:
            assert wall.size == (216, 240)
            for m in range(12):
                d = date(y, m + 1, 1)
                i = d.timetuple().tm_yday - 1
                entry = VALUES[str(y)]["fchu"][i]
                if not entry:
                    assert wall.crop((18 * m, 0, 18 * m + 17, 240)).getbbox() is None
                    continue
                values = read(f"FCHU-{d}.json")
                for j, ch in enumerate("HD"):
                    v = values[ch + "map"][31][8]
                    if v is None:
                        continue
                    ix = round(1 + 39 * min(1, max(0, (v + 25) / 25)))
                    assert wall.getpixel((18 * m + 8, 120 * j + 88))[:3] == tuple(
                        annual.COLORS[ix]
                    )
    assert VALUES["2022"]["fchu"][date(2022, 10, 1).timetuple().tm_yday - 1] == 0
    assert VALUES["2022"]["fchuH"][date(2022, 10, 1).timetuple().tm_yday - 1] is None


def test_automatic_update_rechecks_missing_hours_and_skips_existing(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(updates, "ROOT", tmp_path)
    sources = tmp_path / "fchu-index.json"
    attempts = tmp_path / "unavailable.json"
    source.put(attempts, {})
    source.put(sources, {"2026-12-01": {}, "2026-12-02": {}, "2026-12-03": {}})
    missed = "2026-12-04"
    calls = []

    def missing(raw, day):
        calls.append(str(day))
        source.put(raw / "20261204.json", {"status": 404})

    monkeypatch.setattr(updates.fchu_fetch, "acquire", missing)
    monkeypatch.setattr(source, "merge_samples", lambda raw, processed: None)
    assert updates.canada(date.fromisoformat(missed), tmp_path) == {2026}
    assert updates.canada(date.fromisoformat(missed), tmp_path) == set()
    assert calls == [missed, missed]
    assert json.loads(attempts.read_text()) == {missed: {"status": 404}}

    def found(raw, day):
        (raw / "20261204.bz2").write_bytes(b"")

    monkeypatch.setattr(updates.fchu_fetch, "acquire", found)
    monkeypatch.setattr(
        updates.fchu_daily, "process", lambda f: {"windows": {"H": 17, "D": 17}}
    )
    assert updates.canada(date.fromisoformat(missed), tmp_path) == {2026}
    assert json.loads(attempts.read_text()) == {}
