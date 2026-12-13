"""Independent release checks over published CSV files. No network required."""
import csv
from pathlib import Path
from datetime import date, datetime, timedelta
import json

DATA = Path(__file__).resolve().parents[1] / "data"


def rows(name):
    with (DATA / (name + ".csv")).open() as f:
        return list(csv.DictReader(f))


def test_stations_and_licenses():
    sources = json.loads((DATA / "station-sources.json").read_text())
    assert len(sources) == len(set(r["url"] for r in sources)) == 13
    for r in sources:
        assert r["license"] == "CC BY 4.0"
        assert len(bytes.fromhex(r["sha256"])) == 32
        assert r["size"] > 0 and len(r["authors"]) > 0


def test_native_nck():
    r = rows("nck")
    assert len(r) == 528
    times = [datetime.fromisoformat(v["timestamp"].replace("Z", "+00:00")) for v in r]
    assert all(b - a == timedelta(minutes=30) for a, b in zip(times, times[1:]))
    for name in ("a1","a2","a3","f1","f2","f3"):
        assert [v["timestamp"] for v in r if v[name] == ""] == [
            f"2023-02-19T{t}:00Z" for t in ("18:30", "19:00", "21:30")]
    assert float(r[48]["f1"]) == 7.991


def test_dpfv_register():
    r = rows("nck-dpfv")
    assert len(r) == 8577
    for mode in ("1","2"):
        gaps = [a for a in rows("nck-dpfv-gaps") if a["mode"] == mode]
        covered = set()
        for gap in gaps:
            start = date.fromisoformat(gap["start_date"])
            end = date.fromisoformat(gap["exclusive_end_date"])
            assert (end - start).days == int(gap["days"])
            for i in range(int(gap["days"])):
                slot = (start + timedelta(days=i)).isoformat()
                assert slot not in covered
                covered.add(slot)
        assert covered == {v["date"] for v in r if v["jan"+mode] == v["jul"+mode] == ""}


def test_profiles():
    assert len(rows("nck-monthly")) == 21*12*24
    assert len(rows("nck-1996")) == 1245
    r = rows("nck-enso")
    assert len(r) == 24
    assert r[0]["Time [UT]"] == "00:00" and r[0]["May-Jun,2011"] == "7.912"


def test_hornsund_peak():
    r = rows("hrn")
    assert len(r) == 365
    assert [v["date"] for v in r if v["SR_max"] == ""] == ["2024-08-14"]
    assert all(v["SR_max_ts"].startswith(v["date"]) for v in r if v["SR_max"])
