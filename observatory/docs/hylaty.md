# Hylaty ELF spectrograms

Two reconstructions from the [Jagiellonian University Hylaty station](https://www.oa.uj.edu.pl/elf/index/stations1.htm), 49.2° N, 22.5° E, Poland. The ELA11 magnetometer records horizontal magnetic variations in the extremely low frequency (ELF) band. Power in these records includes atmospheric sources, interference, receiver response and noise. Peaks near nominal Schumann modes warrant investigation. A bright band alone cannot identify its cause.

| Date | Input | What each of the 144 columns represents |
| --- | --- | --- |
| 2022-01-15 | [Jerzy Kubisz, Hylaty ELA11](https://doi.org/10.57903/UJ/NSRSLE), CC0 1.0 | First 60,096 sample pairs (about 20 seconds) every 10 minutes. The 144 excerpts total about 48 minutes. |
| 2023-09-01 | [Jerzy Kubisz and Janusz Młynarczyk, Hylaty ELA11](https://doi.org/10.57903/UJ/LOGPP8), CC0 1.0 | Both consecutive five-minute records for each ten-minute interval over a full day. |

These dates reflect archive and processing choices. The 2022 sampling design skips about 580 seconds per ten-minute interval. Exclude the skipped time from any inference about instrument interruptions. The September 2023 archive also lists 29 other days outside this extraction. The different exposure times and lack of calibrated receiver transfer functions prevent direct comparisons of physical amplitude or event prevalence.

## Reading the data

Each date JSON contains two 80-row × 144-column arrays, NS for north–south and EW for east–west. Row number *r* starting at zero covers `[0.5 × r, 0.5 × (r + 1))` Hz. Column number *c* starts `10 × c` minutes after midnight. The station documents Universal Time (UT) in its [earlier format description](https://www.oa.uj.edu.pl/elf/index/data3.htm). We assume the same convention for ELA11 and approximate UT as UTC. This timing assumption requires confirmation for subsecond work. The channel order in 2022 is inferred from the older station documentation and dataset notes.

Each value is 10 log₁₀ of the estimated power spectral density divided by 1 count²/Hz, rounded to 0.01 dB. Values are instrument-relative. No field calibration, detrending across records, gap interpolation or theoretical frequency template enters the data. The two channels remain separate.

1. Use the published nominal rate of 901,442/300 samples per second. For each continuous segment use a one-sided Welch estimate, subtracting each window mean and applying a periodic Hann window of 12,000 samples with 6,000 samples of overlap. Short remainders at segment ends fall outside the complete windows.
2. Average the two Fourier ordinates within each half-hertz band. The native spacing is approximately 0.2504 Hz. Average the two five-minute spectra in linear units when both are used. Convert to decibels only after averaging.
3. The method includes the lowest frequency bin. Low-frequency drift and strong transients may dominate. A local maximum within a search band is descriptive and carries no statistical significance by itself.

## What appears in the two spectra

For each channel, take the median across the 144 columns in each displayed half-hertz bin. The table gives the lower edge in Hz of the largest median within five fixed search intervals. A 7.5 entry represents the bin from 7.5 to below 8 Hz. Broad maxima appear in the same general regions on both dates. A single-bin difference alone gives weak evidence for a frequency shift, especially with unequal sample durations. This calculation provides a descriptive check of the reconstructions and does not estimate a fitted mode or significance.

| Day and channel | 5.5–10.5 Hz | 12–17 Hz | 18.5–23.5 Hz | 25–30 Hz | 31.5–36.5 Hz |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2022-01-15 NS | 8.0 | 14.0 | 20.5 | 26.5 | 32.0 |
| 2022-01-15 EW | 7.5 | 14.0 | 20.5 | 25.5 | 32.5 |
| 2023-09-01 NS | 7.5 | 14.0 | 20.0 | 26.5 | 32.5 |
| 2023-09-01 EW | 7.5 | 13.5 | 20.5 | 26.5 | 32.5 |

## Provenance and verification

The manifest `hylaty-sources.json` gives the repository URLs, coordinates, license, dates, exposure, stored size, original MD5 values, downloaded SHA-256 hashes and derived JSON hashes. Retrieval timestamps come from the cache file modification times. The script requests bytes 0 through 1,099,999 of each selected 2022 text file, validates the returned range, discards the incomplete final row, checks sequential sample counters starting at zero and retains the first 60,096 rows. The prefix hashes cover the downloaded bytes only. A separate acquisition of the complete 00:00 file matched repository MD5 `7a2c6125ae5fbf178ed8918c22d11638` and contained 901,442 rows. The complete file also matched the extracted prefix byte for byte. Its SHA-256 was `34d05b9200412569fae5ee89363efce411b145a26b7728a853e0042a63b03321`.

The 2023 ZIP is verified as a whole using the publisher's MD5. Each member is read with CRC validation and checked against its expected five-minute header. The [repository README](https://uj.rodbuk.pl/api/access/datafile/18815) describes the sampling rate and 18-bit data. Its linked format page documents an earlier 16-bit generation. The ELA11 layout below is an empirical reconstruction based on the byte structure, continuity of decoded counts and consistency of the sample counters. It lacks independent confirmation by the instrument team.

- Retain the first 510 bytes of each 512-byte sector. Skip 65 bytes at the beginning of the resulting stream. Use the big-endian four-byte sample count at the end of the original member.
- In each five-byte pair, bits 3–2 and 1–0 of the first byte supply the high two bits of NS and EW respectively. Bytes 1–2 and 3–4 supply the corresponding low 16 bits in big-endian order. Subtract 131,072 to center the unsigned 18-bit readings. A constant offset cancels in the window mean subtraction.
- Reject unexpected sample counts, inconsistent timestamps, flat channels and unusable spectra. The builder stops if required inputs fail, preventing partial windows from being presented as complete. Both examples use a fixed sampling plan.

In September's day, all 288 timestamps matched their file names. The footer counts were 901,442 pairs for 200 records and 901,443 for 88 records, totaling 259,615,384 pairs. Seven channel values crossed the signed 16-bit range. Interpreting only the lower words as signed 16-bit integers created four discontinuities of 32,768 counts or more. The 18-bit interpretation eliminated those abrupt steps within all files. This consistency supports the decoder without establishing absolute calibration.

See [Kułak et al. (2014)](https://doi.org/10.1002/2014RS005400) for station measurement methods and [the January 2022 study](https://doi.org/10.1029/2023JD040318) for scientific context.

## Reproduce

Use Python 3.11 or newer with NumPy, SciPy and Requests. The extraction used Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0 and Requests 2.34.2. Choose an empty private cache outside the web root with at least 1 GB free. About 854 MB are downloaded on the first run. Repeated runs reuse cached inputs.

```sh
python -m pytest tests/test_hylaty.py
python scripts/hylaty.py /path/to/cache /path/to/output
python scripts/verify_hylaty.py /path/to/cache /path/to/output
```

The offline tests use generated input to check column ordering, record boundaries, sample counters, rejection of corrupt inputs, known sinusoid frequencies and integrated power. No generated values enter the two spectrogram products.

A second implementation checks the published JSON hashes, dimensions, finite values and selected columns against the actual records. It uses NumPy FFT and explicit window normalization instead of SciPy Welch. For binary records it reconstructs the signal by integrating modular differences of the low 16 bits, assuming all successive steps are smaller than 32,768 counts and initial values fit in a signed 16-bit word. The checks include 00:00, 06:00, 12:00, 18:00 and 23:50 plus any columns containing 16-bit range crossings. Allowed discrepancy is 0.005 dB, half a rounding step.

All three unit tests passed. The independent calculation matched the published values for five columns in 2022 and seven in 2023, including 17:40 and 20:30, the two columns with 16-bit range crossings. This checks 1,920 values across both channels and all frequency bins. It cannot independently establish the station timing, absolute calibration or channel orientation.
