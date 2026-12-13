# Fort Churchill snapshots

Each column is a **three-minute snapshot, 00:00:00–00:03:00 UTC**. The right endpoint is excluded. This captures 1/480 of a day. An unobserved interval outside the snapshot is outside the design. A failed download, a clipped capture, a flagged measurement and a quiet ELF spectrum have distinct meanings. The sampling design cannot establish what happened throughout the day or support claims about a global disappearance.

## Reproduce locally

Use Python 3.10 or newer with NumPy and SciPy. Tests ran on Python 3.12, NumPy 2.3.5 and SciPy 1.17.0. No data are bundled with the tests. Each local input is named `YYYYMMDD.bz2` and contains either the first 100,000 or 160,000 compressed bytes of the corresponding hour or the whole file. A single sample can be retrieved as follows.

```sh
mkdir -p incoming
curl --fail --location --range 0-99999 \
  https://data.carisma.ca/ICM/100Hz/2024/10/10/20241010FCHU00.ICM100.bz2 \
  -o incoming/20241010.bz2
OPENBLAS_NUM_THREADS=1 python scripts/fchu_daily.py incoming snapshots --jobs 4
python -m pytest tests/test_fchu_daily.py
```

The processor does no downloading. It accepts one local file or a directory and writes one compact `YYYYMMDD.json` per successful reduction. In Python, call `fchu_daily.process(path)` to obtain the same dictionary. A matching input hash, day, output dimensions and algorithm version permit reuse. Use `--force` to recompute. Failed inputs are printed to standard error and the command exits nonzero after completing the remaining files. A failed replacement leaves an older successful file intact. Match each result to its input hash before including it in a new release.

## Data and checks

* [CARISMA induction coil data](https://data.carisma.ca/ICM/100Hz/) come from FCHU, Fort Churchill, Canada, near 58.763° N, 265.920° E (94.080° W). [The ASCII format](https://www.carisma.ca/images/format_icm.png) identifies H and D as different coils with readings in picotesla (pT). The processor checks the station, calendar date, location within 0.1°, coil identifiers, units and 100 Hz sample rate.
* The initial HTTP range is bytes 0 through 99,999 inclusive. If no complete block is available, the downloader requests bytes 0 through 159,999. Python's streaming BZ2 decompressor can return complete blocks before end-of-stream. Only the first 18,000 consecutive 100 Hz records are used. An incomplete BZ2 stream cannot establish the integrity of the full file. If too little is decoded, the capture fails. The JSON fields `sha256` and `bytes` describe just the consumed compressed prefix, including when the local file is larger.
* The grid must be exactly 000000.000 through 000259.990 with 10 ms spacing. Short records, duplicate, missing, reordered, off-grid or wrong-hour labels fail the capture. The provider's timing flags are preserved as counts. X denotes system time, G denotes free-running GPS, P denotes pulses counted, and digits count satellites in view. Labels on the expected grid cannot guarantee clock accuracy.
* Exclude nonfinite readings and sentinel magnitudes at least 9,999,999 pT, including 9,999,999.999. Each channel is checked separately. No values are filled or interpolated. The output includes `rows`, valid sample counts under `valid`, accepted periodogram counts under `windows`, coil serials and timing flags. The field `duration` is in seconds.
* On each channel, take 2,000-sample (20 s) segments every 1,000 samples (10 s). Discard any segment containing an invalid reading. Seventeen overlapping segments are possible. Remove each segment's mean and apply a periodic Hann window. Compute one-sided power spectral density, correct the median for finite segment count as in [SciPy median Welch](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.welch.html), then average five consecutive 0.05 Hz values in linear units. The tests compare this directly with SciPy on complete data, including an impulsive disturbance.
* For each of the 120 H or D values, index k covers the half-open band [k/4, (k+1)/4) Hz. The reported level is 10 log₁₀(P / (1 pT²/Hz)) rounded to 0.01 dB. Here P is the bin mean spectral density. Nonpositive density or no usable window gives JSON null. No instrument-response correction or Schumann mode fitting is applied. The 0–30 Hz range covers possible lower resonance bands and local noise. It excludes the 33.8 Hz region.

## Time-resolved maps in version 3

The `Hmap` and `Dmap` matrices have 120 frequency rows in ascending order and 17 time columns. At zero-based index j, a column uses the individual periodogram from seconds [10j, 10j + 20) after midnight. The centers run from 00:00:10 through 00:02:50 UTC with a 10-second step. Adjacent windows overlap by half and are dependent. Display row zero at the bottom of the frequency axis. Each column uses the same linear averaging of five frequency ordinates and conversion to decibels as the snapshot summary. Individual columns have no temporal median or median bias correction. An invalid window retains its original position as a full column of nulls. An independent discrete Fourier transform test checks each valid column, including the columns either side of a known gap.

Four actual prefixes dated 2021-06-01, 2024-10-10, 2025-09-05 and 2026-12-01 passed with 18,000 readings and 17 accepted windows per channel. The two 2021 and 2026 checks also used full native files. These spot checks establish parser compatibility only.

## Attribution

The authors thank I.R. Mann, D.K. Milling and the rest of the CARISMA team for data. CARISMA is operated by the University of Alberta, funded by the Canadian Space Agency.

Mann, I. R., et al. (2008), The upgraded CARISMA magnetometer array in the THEMIS era, *Space Science Reviews*, 141, 413–451, [doi:10.1007/s11214-008-9457-6](https://doi.org/10.1007/s11214-008-9457-6). [CARISMA data use requirements](https://www.carisma.ca/datause) encourage value-added products with attribution. These reductions use native measurements. The provider's published quick-look spectra are excluded.
