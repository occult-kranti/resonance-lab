# Reading the observation exports

From the observatory root, after acquiring the source tables and building their calendar flags, run the analysis and checks.

```sh
python -m scripts.sr_analysis
python -m pytest -q tests/test_detector.py tests/test_matching.py tests/test_sr_analysis.py tests/test_sr_exports.py
```

The full build took 63 seconds here. The 31 checks include one independent NumPy calculation of every Sierra Nevada hourly median from the ten-minute cells. All 669,984 entries, including missingness, agreed to within 5 × 10⁻⁹ in source units. The input files are polar.csv, nck.csv, hrn.csv, sierra-hourly.csv, culture-flags.csv, space-flags.csv and space.json under data/. The checks also read sierra.csv.gz. Keep the [protocol](protocol.md) with any derivatives.

## Measurement keys

Station, channel, mode and metric identify one series. NS and EW refer to north–south and east–west magnetic components. Ez is vertical electric. The mode number is an index, with 0 reserved for band-integrated data.

| Key | Quantity and time basis |
|---|---|
| VER and SOU, frequency | Vernadsky and SOUSY hourly medians of digitized plotted traces in hertz. Missing means insufficient trace support, potentially occlusion. |
| SN, frequency | Sierra Nevada hourly median of spectral peak frequency in hertz. |
| SN, p | Peak magnetic amplitude spectral density in picotesla per square root hertz. |
| SN, psi | Band-integrated power over 6.35–23.75 Hz, picotesla squared by dimensions. |
| NCK, frequency and amplitude | Nagycenk half-hour native slots. Hertz and unspecified source amplitude units. |
| HRN, peak | Hornsund daily peak in picotesla in the 11–19 UT window. A full reporting date represents one summary only. |

Time grids use nominal UTC. The [Granada thesis](https://digibug.ugr.es/handle/10481/80703?show=full) §6.1 describes rounded interval centers with up to five minutes of rounding uncertainty. The exported half-open slots align to labels and indicate data availability on that grid only. Clock drift and processed quality masks can affect measurements. Sierra Nevada requires ≥3 of six readings for each hourly median. Nagycenk requires ≥1 of two. A blank hour in SN has fewer than three valid readings. Consult native gap reports for individual ten-minute slots. Descriptive SN daily summaries use accepted hourly medians. NCK availability and descriptive summaries retain half-hour values, while scores use hourly medians. Valid NCK hours cannot meet the 20-comparator rule.

## Files

- [days.json](../data/days.json) has one object per series. Each dates row holds UTC date, expected count, valid count, missing count, invalid count, scored count, flagged count, median, mean, minimum, maximum, sample standard deviation and signal eligibility. Missing source days absent from the series remain unknown. Zero flags with zero scores conveys no anomaly information.
- [repeated.json](../data/repeated.json) includes all 12 targets for every year touched. Gaps and anomalies count episodes touching the date. Durations clip to the UTC day and are null without support. Each outcome records usable weekly controls, its difference and the minimum and maximum differences across complete pairs. A pair range describes control spread only. The record cannot provide a confidence interval from one date. Join date keys to days.json and calendar tables.
- [episodes.csv](../data/episodes.csv) uses half-open UTC bounds, with display offsets from Europe/Madrid, Europe/Budapest, Arctic/Longyearbyen or the approximate fixed −03 at Vernadsky. Previous and next refer to available valid slot starts and can cross unknown archive stretches. Censor flags signal undocumented adjacent slots. Evidence points to a source field or first and last chart member. Join intermediate dates via polar.csv. Other lists readable/acquired counts at other stations for the same mode and metric, with coverage limited to temporal overlap. Empty indicates no comparable support. Status high and low describe a robust directional screen. Missing describes loss of recoverable information.
- [scores.csv](../data/scores.csv) lists every flagged slot, baseline median, median absolute deviation, scale and robust score. [detection.csv](../data/detection.csv) gives threshold/window combinations and eligibility. [availability.csv](../data/availability.csv) groups by year, month, UTC hour and total. Starts count the first slot of each gap. Fractions use acquired support only. Distinguish coverage of a chart or processed product from hardware reliability.
- [contrasts.csv](../data/contrasts.csv) reports targets in each source span, documented days, dates with a reading, eligible outcomes, symmetric pairs, matched dates and represented years. The signed effect is target minus controls. Level is the median in source units, flag_rate the fraction of scored slots flagged, missing_rate the missing fraction of documented slots. Multiply rate differences by 100 for percentage points. Lower and upper are nominal 95% intervals. The p, holm and bh columns are raw, Holm and Benjamini–Hochberg probabilities. Blank means inference unavailable. The two year-pattern rows per outcome are descriptive with observed_years and observed_mean.

Positive shift means the response day follows an event by that many days. Culture labels receive ±1 day checks, solar flares, halo ejections and high F10.7 receive days 0 through 4. Solar eclipses count as lunar-alignment events. A zero in report-based catalogs denotes no recorded event within stated coverage, which can include internal monitoring gaps. Noon phase matching is omitted for lunar and lunisolar events. The [calendar plan](calendar-protocol.md) defines the civil conventions. Numerical, astronomical and cultural coincidences have no implied causal interpretation.
