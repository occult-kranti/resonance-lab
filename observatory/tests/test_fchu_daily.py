"""Offline tests for the CARISMA FCHU processor. No source files are required."""

import bz2
import json
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path

import numpy as np
from scipy.signal import welch

from scripts import fchu_daily as f

HEADER = b"# FCHU 20240229 58.763 265.920 H188 D173 pT 100Hz\n"


def row(k, h=1, d=2, flag="X"):
    minute, rem = divmod(k, 6000)
    second, tick = divmod(rem, 100)
    return (
        f"00{minute:02d}{second:02d}.{tick:02d}0{h:13.3f}{d:13.3f} {flag}\n"
    ).encode("ascii")


def synth(n=18000):
    # Isolated, known signals. Make no claims that these are measured spectra.
    return b"".join(
        row(
            i,
            10000 + np.sin(2 * np.pi * 7.8 * i / 100),
            10100 + 2 * np.cos(2 * np.pi * 14.3 * i / 100),
        )
        for i in range(n)
    )


class DailyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body = synth()
        cls.source = HEADER + cls.body
        cls.raw = bz2.compress(cls.source)

    def test_end_to_end_bands_units_and_provenance(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "20240229.bz2"
            path.write_bytes(self.raw)
            r = f.process(path)
            self.assertEqual(r["date"], "2024-02-29")
            self.assertEqual(r["start"], "00:00:00Z")
            self.assertEqual(r["duration"], 180)
            self.assertEqual(r["rows"], 18000)
            self.assertEqual(r["sha256"], sha256(self.raw).hexdigest())
            self.assertEqual(r["bytes"], len(self.raw))
            self.assertTrue(r["url"].endswith("2024/02/29/20240229FCHU00.ICM100.bz2"))
            self.assertEqual(r["flags"], {"X": 18000})
            self.assertEqual(r["windows"], {"H": 17, "D": 17})
            self.assertEqual((len(r["H"]), len(r["D"])), (120, 120))
            self.assertEqual([np.argmax(r[ch]) for ch in "HD"], [31, 57])
            for key in ("Hmap", "Dmap"):
                self.assertEqual(np.shape(r[key]), (120, 17))
                self.assertTrue(np.isfinite(r[key]).all())
            json.dumps(r, allow_nan=False)

    def test_identical_to_scipy_median_welch(self):
        # Include odd and even numbers of valid windows and substantial outliers.
        rng = np.random.default_rng(534)
        for n in (2000, 3000, 4000, 5000, 90000, 360000):
            x = rng.normal(10200, 2, n)
            x[500] += 100
            frequencies, reference = welch(
                x,
                fs=100,
                nperseg=2000,
                noverlap=1000,
                window="hann",
                scaling="density",
                average="median",
                detrend="constant",
            )
            expected = 10 * np.log10(
                reference[frequencies < 30].reshape(120, 5).mean(1)
            )
            actual, count, _ = f._spectrum(x)
            self.assertEqual(count, n // 1000 - 1)
            np.testing.assert_allclose(actual, expected, rtol=0, atol=0.00500001)

    def test_periodogram_map_orientation_window_timing_and_holes(self):
        x = np.random.default_rng(171).normal(10000, 1, 18000)
        x[8500] = np.nan
        _, n, matrix = f._spectrum(x)
        self.assertEqual(n, 15)
        self.assertEqual(np.shape(matrix), (120, 17))
        for k in range(17):
            column = [row[k] for row in matrix]
            if k in (7, 8):
                self.assertEqual(column, [None] * 120)
                continue
            # Independent one-window Hann FFT, normalized for one-sided PSD.
            segment = x[k * 1000 : k * 1000 + 2000]
            taper = np.hanning(2001)[:-1]
            fft = np.fft.rfft((segment - segment.mean()) * taper)
            density = np.abs(fft) ** 2 / (100 * np.square(taper).sum())
            density[1:-1] *= 2
            reference = 10 * np.log10(density[:600].reshape(120, 5).mean(axis=1))
            np.testing.assert_allclose(reference, column, rtol=0, atol=0.00500001)

    def test_db_scaling(self):
        x = np.random.default_rng(123).normal(size=12000)
        p, _, _ = f._spectrum(x)
        q, _, _ = f._spectrum(2 * x)
        np.testing.assert_allclose(np.subtract(q, p), 10 * np.log10(4), atol=0.0100001)

    def test_independent_channel_fills(self):
        b = self.body.replace(row(0, 10000, 10102), row(0, 9999999.999, 10102))
        data, rows, _ = f._rows(b)
        self.assertEqual(rows, 18000)
        self.assertTrue(np.isnan(data["H"][0]))
        self.assertEqual(f._spectrum(data["H"])[1], 16)
        self.assertEqual(f._spectrum(data["D"])[1], 17)
        bad = row(0, -9999999.999, np.inf) + row(1, np.nan, np.nan)
        data, _, _ = f._rows(bad + self.body[2 * f.RECORD.itemsize :])
        self.assertTrue(all(np.isnan(data[ch][:2]).all() for ch in "HD"))

    def test_no_bridging_across_fill_or_absent_row(self):
        # A fill invalidates both containing windows. A missing row fails the grid.
        w = f.RECORD.itemsize
        before, after = self.body[: 1500 * w], self.body[1501 * w :]
        data, _, _ = f._rows(before + row(1500, 9999999.999, 10100) + after)
        self.assertEqual(f._spectrum(data["H"])[1], 15)
        self.assertEqual(f._spectrum(data["D"])[1], 17)
        for b in (before + after, before + after + row(18000), self.body[:-1]):
            with self.assertRaises(ValueError):
                f._rows(b)

    def test_only_first_180_seconds_of_first_100000_compressed_bytes(self):
        # A long BZ2 payload leaves an incomplete stream at the byte boundary.
        rng = np.random.default_rng(2026)
        payload = bz2.compress(
            self.source + row(18000) + self.body + rng.bytes(1300000)
        )
        self.assertGreater(len(payload), 100000)
        prefix = payload[:100000]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "20240229.bz2"
            path.write_bytes(payload)
            result = f.process(path)
            self.assertEqual(result["sha256"], sha256(prefix).hexdigest())
            self.assertEqual(result["bytes"], 100000)
            self.assertEqual(result["rows"], 18000)
            path.write_bytes(prefix)
            self.assertEqual(f.process(path), result)
            self.assertEqual(result["H"], f._reduce("20240229", self.raw, "test")["H"])
            path.write_bytes(prefix[:20])
            with self.assertRaises(ValueError):
                f.process(path)

    def test_absent_and_flat_spectra_are_not_fabricated(self):
        self.assertEqual(
            f._spectrum(np.full(4000, np.nan)), ([None] * 120, 0, [[None] * 3] * 120)
        )
        self.assertEqual(
            f._spectrum(np.full(4000, 123)), ([None] * 120, 3, [[None] * 3] * 120)
        )

    def test_complete_three_minute_grid(self):
        grid = f._time_grid()
        self.assertEqual(len(grid), 18000)
        self.assertEqual(grid[0], b"000000.000")
        self.assertEqual(grid[6000], b"000100.000")
        self.assertEqual(grid[-1], b"000259.990")
        body = b"".join(t + b"    10154.316    10249.425 X\n" for t in grid)
        values, n, flags = f._rows(body)
        self.assertEqual((n, flags), (18000, {"X": 18000}))
        self.assertTrue(np.isfinite(values["D"]).all())
        with self.assertRaises(ValueError):
            f._rows(body.replace(b"000055.000", b"000055.001", 1))

    def test_reject_wrong_header_or_wrong_day(self):
        for old, new in [
            (b"FCHU", b"ATH"),
            (b"20240229", b"20240228"),
            (b"pT", b"nT"),
            (b"100Hz", b"20Hz"),
            (b"H188", b"N188"),
            (b"58.763", b"10.763"),
        ]:
            bad = bz2.compress(HEADER.replace(old, new) + row(0))
            with self.assertRaises(ValueError):
                f._reduce("20240229", bad, sha256(bad).hexdigest())
        for day in ("20230229", "2024022", "2024-02-29"):
            with self.assertRaises(ValueError):
                f._date(day)

    def test_invalid_clock_and_bad_record(self):
        for bad in (
            row(0) + row(0),
            row(3) + row(2),
            row(0).replace(b".000", b".001", 1),
            row(0).replace(b"000000.", b"010000."),
            row(0, flag="Q"),
            row(0)[:-4],
            b"",
        ):
            with self.assertRaises(ValueError):
                f._rows(bad + self.body[f.RECORD.itemsize :])
        body = (
            b"".join(row(i, flag=c) for i, c in enumerate("XGP7"))
            + self.body[4 * f.RECORD.itemsize :]
        )
        self.assertEqual(
            f._rows(body.replace(b"\n", b"\r\n"))[2],
            dict(X=17997, G=1, P=1, **{"7": 1}),
        )

    def test_incremental_cache_requires_matching_digest_and_valid_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "20240229.bz2"
            out = src.with_suffix(".json")
            src.write_bytes(self.raw)
            job = (src, Path(tmp), False)
            self.assertEqual(f._save(job)[0], "processed")
            self.assertEqual(f._save(job)[0], "cached")
            out.write_text("{")
            self.assertEqual(f._save(job)[0], "processed")
            src.write_bytes(
                bz2.compress(HEADER + row(0, flag="P") + self.body[f.RECORD.itemsize :])
            )
            self.assertEqual(f._save(job)[0], "processed")
            self.assertEqual(json.loads(out.read_text())["flags"]["P"], 1)
            prev = out.read_bytes()
            src.write_bytes(b"bad compression")
            self.assertEqual(f._save(job)[0], "failed")
            self.assertEqual(prev, out.read_bytes())


if __name__ == "__main__":
    unittest.main()
