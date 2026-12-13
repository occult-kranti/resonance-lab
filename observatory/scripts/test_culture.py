"""Verify the generated event layers using standard-library checks."""

import csv
import itertools
import json
import unittest
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"


def rows(name):
    with (DATA / name).open() as f:
        yield from csv.DictReader(f)


class CalendarTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.events = json.loads((DATA / "culture.json").read_text())

    def days(self, name):
        return [e["date"] for e in self.events if e["name"] == name]

    def test_range(self):
        dates = [e["date"] for e in self.events]
        self.assertEqual(dates, sorted(dates))
        self.assertGreaterEqual(min(dates), "1932-01-01")
        self.assertLessEqual(max(dates), "2026-12-12")
        self.assertEqual(
            len(dates), len({(e["name"], e["group"], e["date"]) for e in self.events})
        )

    def test_civil(self):
        # Hong Kong Observatory, Hebcal (sunset + 1 civil day), UK bank holidays
        for name, day in [
            ("Lunar New Year", "2024-02-10"),
            ("Dongzhi", "2024-12-21"),
            ("Passover", "2024-04-23"),
            ("Rosh Hashanah", "2024-10-03"),
            ("Good Friday", "2024-03-29"),
        ]:
            self.assertIn(day, self.days(name))
        self.assertEqual(
            [
                d
                for d in self.days("Western Easter")
                if "1961" <= d < "2026" and d.endswith("-04-04")
            ],
            ["1999-04-04", "2010-04-04", "2021-04-04"],
        )
        self.assertEqual(len(self.days("Maha Kumbh Mela")), 45)
        self.assertEqual(len(self.days("Laylat al-Qadr")), 7)

    def test_phase_replication(self):
        phases = list(rows("phase-checks.csv"))
        counts = Counter()
        self.assertEqual(len(phases), 4698)
        self.assertEqual(
            sum(r["utc"].startswith("1984-10") and r["phase"] == "180" for r in phases),
            1,
        )
        for row in phases:
            at = datetime.fromisoformat(row["utc"])
            phase = int(row["phase"])
            if 1961 <= at.year <= 2025 and at.month == at.day:
                counts[at.month, phase] += 1
            if (at.year, at.month, phase) == (1984, 10, 180):
                self.assertEqual(at.isoformat()[:16], "1984-10-09T23:58")
        self.assertEqual(
            [counts[m, 0] for m in range(1, 13)], [3, 0, 2, 3, 3, 2, 2, 3, 3, 1, 3, 4]
        )
        self.assertEqual(
            [counts[m, 180] for m in range(1, 13)], [1, 3, 2, 3, 1, 2, 1, 3, 2, 2, 3, 4]
        )
        for a, b in itertools.pairwise(phases):
            self.assertEqual((int(a["phase"]) + 90) % 360, int(b["phase"]))
            dt = datetime.fromisoformat(b["utc"]) - datetime.fromisoformat(a["utc"])
            self.assertTrue(timedelta(days=5) < dt < timedelta(days=10))

    def test_overlap(self):
        dates = list(rows("calendar-repeated.csv"))
        self.assertEqual(len(dates), 1140)
        for r in dates:
            d = datetime.fromisoformat(r["date"])
            self.assertEqual(d.day, d.month)
            # Verify digit sum by iterative decimal reduction.
            n = int(d.strftime("%Y%m%d"))
            while n > 9:
                n = sum(map(int, str(n)))
            self.assertEqual(r["numeric"].split(" | ")[0], f"Root {n}")
        totals = list(rows("calendar-coincidences.csv"))
        self.assertEqual(len(totals), 2 * 53 * 28)
        for r in totals:
            self.assertEqual(int(r["covered"]) + int(r["unavailable"]), int(r["days"]))
            self.assertLessEqual(int(r["coincident"]), int(r["covered"]))

    def test_coverage_and_shifts(self):
        design = list(rows("culture-flags.csv"))
        self.assertEqual(len(design), 34680)
        self.assertEqual(len(design[0]), 54)
        self.assertEqual(design[0]["date"], "1932-01-01")
        self.assertEqual(design[-1]["date"], "2026-12-12")
        for i, r in enumerate(design):
            self.assertEqual(
                r["date"], (datetime(1932, 1, 1) + timedelta(days=i)).date().isoformat()
            )
            self.assertTrue(set(r.values()) <= {r["date"], "0", "1", ""})
            self.assertEqual(r["Lunar Diwali"] == "", r["date"] < "2001")
            self.assertEqual(r["Lunar Maha Kumbh Mela"] == "", r["date"][:4] != "2025")
        counts = {r["event"]: r for r in rows("calendar-shifts.csv")}
        self.assertEqual(counts["Lunar Diwali"]["common"], "299")
        self.assertEqual(counts["Lunar Ramadan"]["common"], "780")

    def test_calendar_drift(self):
        zones = {
            (r["zone"], r["phase"], r["start"]): r for r in rows("calendar-zones.csv")
        }
        for name, expected in [
            ("UTC", 56),
            ("Europe/Madrid", 55),
            ("America/New_York", 51),
            ("Asia/Tomsk", 56),
            ("Asia/Kolkata", 58),
        ]:
            self.assertEqual(
                sum(int(zones[name, p, "1961"]["repeats"]) for p in ("New", "Full")),
                expected,
            )
        self.assertEqual(zones["UTC", "New", "1961"]["root2"], "208")
        self.assertEqual(zones["UTC", "New", "1961"]["root6"], "2")
        self.assertEqual(zones["UTC", "New", "1933"]["root9"], "106")
        alias = {
            r["root"]: r
            for r in rows("calendar-root-alias.csv")
            if r["start"] == "1961" and r["end"] == "2025"
        }
        self.assertEqual(alias["2"]["mean_month_new"], "212")
        self.assertEqual(alias["6"]["mean_month_new"], "2")

    def test_midnight(self):
        checks = {
            (r["channel"], r["rule"], r["event"]): r
            for r in rows("calendar-midnight.csv")
        }
        self.assertEqual(len(checks), 8)
        for channel, count, lost in [("NS", 59, 4), ("EW", 57, 11)]:
            baseline = checks[channel, "all", "repeat"]
            omitted = checks[channel, "omit", "repeat"]
            self.assertEqual(int(omitted["hours_lost"]), lost)
            self.assertEqual(int(baseline["matched"]), count)
            self.assertEqual(int(omitted["matched"]), count)
            self.assertLess(
                abs(float(baseline["effect"]) - float(omitted["effect"])), 0.0006
            )
        self.assertEqual(len(list(rows("calendar-sierra.csv"))), 66)

    def test_intervals(self):
        ends = {}
        for row in rows("retrograde.csv"):
            p, a, b = row["planet"], row["start_utc"], row["end_utc"]
            self.assertLess(ends.get(p, ""), a)
            self.assertLess(a, b)
            ends[p] = b
        self.assertEqual(len(ends), 7)
        boundaries = list(rows("nakshatra.csv"))
        cycle = [b["nakshatra"] for b in boundaries[:27]]
        self.assertEqual(len(set(cycle)), 27)
        for i, b in enumerate(boundaries):
            self.assertEqual(cycle[i % 27], b["nakshatra"])
            if i:
                self.assertLess(boundaries[i - 1]["utc"], b["utc"])


if __name__ == "__main__":
    unittest.main()
