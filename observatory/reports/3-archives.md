# Round 3 · Archive case studies

[Computed descriptive summaries](../data/archive-summary.json) · [Feed coverage](../data/gci-coverage.csv) · [Availability chart inventory](../data/wera-index.csv) · [Registration and time conventions](../data/archive-methods.json)

## Tomsk · 28 March 2026 · four fitted modes

The [station example](https://sos70.ru/?page_id=1079) contains 415 consecutive three-minute records, 86.46% of a full day by row count. The first and last time labels read 00:00 and 20:42. The 65 later slots were outside the file, so the 195 minutes after 20:45 cannot be counted as lost monitoring. No empty cells or missing rows inside the example. Absolute clock conversion is unresolved. No hourly anomaly scores, calendar joins or individual episode claims are justified here.

| Mode | Frequency median (Hz) | Mean (Hz) | Range (Hz) | Interquartile range (Hz) | Amplitude median in source scale | Q median | Median range if one clock hour omitted (Hz) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 7.865 | 7.8205 | 7.217–8.515 | 0.3725 | 7.140 | 5.124 | 7.853–7.877 |
| 2 | 13.948 | 13.8637 | 12.616–14.674 | 0.5105 | 5.312 | 5.993 | 13.926–13.965 |
| 3 | 19.963 | 19.9951 | 18.816–20.957 | 0.3510 | 4.852 | 6.427 | 19.956–19.979 |
| 4 | 25.773 | 25.7194 | 24.151–27.288 | 0.8855 | 3.484 | 5.933 | 25.740–25.804 |

The final column is sensitivity to omitting observations one source clock hour at a time, including the incomplete hour. It has no confidence level. Frequency locates a peak. Amplitude describes peak strength. The dimensionless quality factor Q measures sharpness. [The station](https://sos70.ru/?page_id=43) calculates several quantities from the same spectra. Shared fit errors, interference and changing source mixtures can therefore couple those quantities.

An exploratory lead concerns mode 3. The within-file Spearman rank correlation between fitted amplitude and Q was +0.814. The other modes gave +0.064, +0.469 and +0.304 in order 1, 2, 4. Amplitude–frequency correlations for modes 1 through 4 were −0.087, −0.421, −0.339 and −0.436. A single partial day and serially correlated observations cannot establish independent replication. No p-values or selected significance claims. Challenge by removing slow variation, using time shifts and looking for equivalent behavior in independently fitted data. Treat all eight inspected pairs as exploratory.

## Hylaty · 10 July 2014 · 14:00–14:05 UT

[Two receivers](https://www.oa.uj.edu.pl/elf/index/data1.htm) shared the same five-minute scene in southeast Poland. There were 52,787 counter-verified pairs on Ela7 and 266,335 on Ela10 with no missing indices. North–south (NS) and east–west (EW) antenna outputs are analog-to-digital converter (ADC) counts.

| Device | Direction | Maximum mean bin density in 6–10 Hz (counts²/Hz) | Contrast (dB) |
| --- | --- | ---: | ---: |
| Ela7 | NS | 237.546 | 4.17 |
| Ela7 | EW | 230.255 | 1.40 |
| Ela10 | NS | 791.331 | 4.85 |
| Ela10 | EW | 588.056 | 2.38 |

Each channel placed its maximum in **[7.5, 8.0) Hz**. 7.75 Hz is the bin center. Welch estimates use one-sided density, a Hann window, mean subtraction, 20 seconds per segment and half overlap, with sample rates computed as row count divided by 300 seconds. Average each spectrum in half-hertz bins from 4 to 40 Hz. The contrast is 10 log₁₀ of the ratio between the selected bin density and mean bin density over [4,6) and [10,12) Hz. Changing the window to 10 or 30 seconds preserved the winning bin. Searching for a maximum biases this contrast upward. No significance threshold, calibrated field amplitude, long-run frequency shift or independent site agreement inferred. A control should test a second implementation and leakage from nearby bins.

## HeartMath · ancillary export

The [public chart endpoint](https://nocc.heartmath.org/power_levels/public/charts/power_levels.php?start=1704067200&end=1735689600) yielded 63,984 distinct rows in 69,672 internal hourly slots (91.84%). The six per-row fields are excluded from signal inference pending verified units and station mapping. The full [gap ranking](../data/archive-summary.json) covers 30 absent-row intervals. The longest two UTC ranges are [24 June, 27 August 2026), 1,536 hours, and [4 March, 5 May 2020), 1,488 hours. Each UTC hour of day has 237 absent slots. All intervals start and end at midnight. This supports investigating export-day grouping before any station explanation. Probe narrower requests and compare responses with yearly exports.

Six of 95 month-equals-day labels inside the observed span lacked every row. The missing dates were 4 April 2020, 4 April and 9 September 2024, and 1 January, 7 July and 8 August 2026. Other days had 231 absent dates across 2,808 labels. This is an export accounting check. Long gaps group the dates, and independence assumptions for simple binomial tests fail. [Complete monthly and yearly counts](../data/gci-coverage.csv) clip boundary periods and include zero-gap years.

## WERA · monthly availability calendars

The public index exposed 415 PNG links across three directories. The first pass decoded 161 monthly images, covering 4,900 calendar cells. 4,573 held recognized numeric labels, 319 were blank and 8 unresolved. These figures describe the first pass, with cumulative progress in the [summary](../data/archive-summary.json). Counts can exceed 288. The [January 2006 chart](https://www.oa.uj.edu.pl/elf/index/data/dat_Ela7/2006-01.png) shows 576 and ELA6 in the directory labeled Ela7. Do not infer a constant reporting cadence, receiver identity or subdaily gap from folder names or colors.

The detector uses the fixed 1,589 × 1,036 geometry, Gregorian Monday-first weekly grid, adaptive center-cell threshold and normalized connected components. Compare each digit with masks from five manually read charts. Require mean absolute pixel error at most 0.095 and a 0.045 margin over the second digit. Blank white cells and unresolved results are separate categories. Unrecognized images require manual review. Only aggregate counts are published. A separate chart sample should test digit recognition and directory interpretation.

## Rebuild

After [acquisition](2-archives.md), run the analysis and tests below. A later cache will include more calendar files as the rate-limited download proceeds. Nine tests passed in this round, including a synthetic spectral peak with stronger out-of-band interference, a New Year interval split and ambiguous calendar cells.

```sh
python scripts/archive_analysis.py ../raw/archives --out ../archive-audit
python -m pytest -q scripts/test_archives.py
```
