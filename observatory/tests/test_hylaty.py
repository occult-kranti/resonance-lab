"""Offline unit checks. No downloads and no simulated values enter published products."""

import unittest
from datetime import datetime

import numpy as np

from scripts.hylaty import RATE, SAMPLES, parse_ascii, parse_ela11, psd


class TestHylaty(unittest.TestCase):
    def test_ascii(self):
        rows = (
            b"".join(f"{i} {i - 2} {1 - i}\r\n".encode() for i in range(SAMPLES))
            + b"60096 54"
        )
        x = parse_ascii(rows)
        self.assertEqual(x.shape, (SAMPLES, 2))
        np.testing.assert_array_equal(x[1], [-1, 0])
        with self.assertRaises(ValueError):
            parse_ascii(rows.replace(b"1 -1 0", b"0 -1 0", 1))
        with self.assertRaises(ValueError):
            parse_ascii(rows[:500])

    def test_ela11_header_and_sectors(self):
        count = 901443
        stamp = datetime(2023, 9, 1, 0, 10)
        sectors = np.zeros((8838, 512), np.uint8)
        # Repeating 5-byte records, with a nonzero two-byte sector trailer.
        sectors[:, :510] = np.tile([0b1001, 0, 19, 255, 255], 102)
        sectors[:, 510:] = [193, 67]
        data = bytearray(sectors.tobytes())
        data[:65] = bytes(65)
        data[16:35] = b"01.09.2023 00:101 3"
        data[-4:] = count.to_bytes(4, "big")
        data[512:517] = bytes([0b0011, 0, 0, 255, 255])
        x = parse_ela11(data, stamp)
        self.assertEqual(x.shape, (count, 2))
        np.testing.assert_array_equal(x[88], [19, -1])
        np.testing.assert_array_equal(x[89], [-131072, 131071])
        np.testing.assert_array_equal(x[90], [19, -1])
        with self.assertRaises(ValueError):
            parse_ela11(data, datetime(2023, 9, 1))
        data[-4:] = bytes(4)
        with self.assertRaises(ValueError):
            parse_ela11(data, stamp)

    def test_density_units(self):
        turns = np.arange(SAMPLES)[:, None] / 12000 * np.array([32, 56])
        x = np.sin(2 * np.pi * turns) * np.array([10.0, 20.0]) + np.array([-122.0, 0.0])
        p = psd(x)
        self.assertEqual(p.shape, (80, 2))
        np.testing.assert_array_equal(np.argmax(p, axis=0), [16, 28])
        # Density integrated with the native spectral spacing recovers sine variance.
        np.testing.assert_allclose(
            p.sum(axis=0) * 2 * RATE / 12000, [50, 200], rtol=1e-10
        )
        with self.assertRaises(ValueError):
            psd(np.zeros_like(x))


if __name__ == "__main__":
    unittest.main()
