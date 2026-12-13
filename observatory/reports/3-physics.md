# Atmospheric physics · paired signals and missing records · 13 December 2026 UTC

## Hornsund peak strength and lightning

The [Hornsund source](https://doi.org/10.5281/zenodo.20330408) provides the strongest first-mode east–west field segment in 11–19 UT and the highest lightning counts for three products in the same daily window. Each product chooses its own 12-minute segment. Counts cover 40°S–35°N, 20°W–55°E, which excludes substantial source regions outside Africa. The satellite instrument counts flashes and groups, and the World Wide Lightning Location Network counts strokes. These have distinct detection efficiencies and definitions.

| Peak comparison | Paired / 365 | Raw Pearson r [95%] | Month-centered r [95%] | Same bin | Median absolute time difference |
|---|---:|---:|---:|---:|---:|
| MTG flashes | 357 | 0.749 [0.684, 0.803] | 0.717 [0.655, 0.782] | 40 | 36 min |
| MTG groups | 358 | 0.687 [0.577, 0.774] | 0.624 [0.511, 0.728] | 2 | 108 min |
| WWLLN strokes | 364 | 0.144 [−0.044, 0.305] | 0.158 [0.064, 0.277] | 21 | 96 min |

For each complete pair, subtract the two respective monthly means for the centered comparison. For descriptive uncertainty, sample 5,000 paired records of length 365 with replacement in contiguous nonwrapping seven-day blocks, keeping missing dates, trimming the last block, refitting means, and taking 2.5th and 97.5th percentiles. Edge dates have reduced sampling probability. These are pointwise descriptive intervals in one year of preselected peaks. No p-values, multiple-comparison decisions, delay inference or claims of out-of-sample replication. Month centering leaves weather autocorrelation, diurnal selection and detector differences. An intensity association alone cannot establish simultaneous peaks. The two MTG measures share a platform.

## Nagycenk frequency and amplitude

For 10–20 February 2023, 525 of 528 paired half-hours contributed in each mode. Mode 1 ranged from 7.725 to 8.042 Hz, median 7.910 Hz. The largest source amplitude (6.273, units unspecified) occurred 19 February at 19:30 UT immediately after two missing slots, with frequency 7.744 Hz. The greatest frequency occurred 11 February at 13:00 UT. Correlations of frequency with amplitude in modes 1, 2 and 3 are −0.234, −0.715 and +0.538. Removing daily means gives −0.152, −0.753 and +0.612. Instrument response, source geometry and joint peak estimation could contribute. Eleven days give insufficient support for stable empirical uncertainty or anomaly scoring with the specified minimum.

A separate daily [derived series](https://doi.org/10.5281/zenodo.19386232) lacks correlations in both modes on 382 of 8,577 source dates and either mode on 407 dates. Availability in `nck-dpfv-availability.csv` includes uncertain reported values in the numerator and identifies their count. The first calendar year starts 9 July.

## Sierra Nevada recovery and quality

A suggestion from the visualization reviewer led to the [noncommercial spreadsheet source](https://doi.org/10.30827/digibug.78099) and an additional acquisition during analysis. The ordinary item page failed with HTTP 502. OAI-PMH METS via HTTPX provided the download address and MD5. The [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) source by Jesús Rodríguez-Camacho and Alfonso Salinas Extremera was reshaped and aggregated for noncommercial research. See `sierra-source.json` for modifications and attribution. Fourteen spreadsheets contain an explicit daily grid, 1 March 2013 through 15 August 2018, 144 columns from 00:00 to 23:50. UTC timing is inferred from the [author's thesis, chapter 7, pp. 142–144](https://digibug.ugr.es/handle/10481/80703?show=full) and [processing paper](https://doi.org/10.1016/j.cageo.2022.105148). Nominal labels do not resolve clock drift. The workbook dates extend beyond the four-year study in that paper.

The source spreadsheets contain **3,658,564 numeric cells**. Each of the seven fields has 266,544 north–south and 256,108 east–west readings among 287,136 possible marks per component. Frequency is the location of a fitted spectrum peak, amplitude its height in pT/√Hz, and psi the power integral over 6.35–23.75 Hz (pT² by dimensions). The source masks some poor fits. An empty cell leaves the reason unknown. No filling step from the deposited singular spectrum code was run. A valid hourly median needs at least three of six marks.

The native register contains 1,039 north–south and 5,320 east–west missing runs plus 503 intersections. Intersections total 197,640 minutes. The longest is [2017-02-26 21:50, 2017-03-30 12:30) UTC, 45,520 minutes. The intersection category overlaps the other two and must be filtered separately. The processing paper section 2.2 lists 19 dates lacking measurements. Only 12 of them have all 144 slots empty on both components in this deposit. Preserve this discrepancy rather than discarding reported values or attributing the gaps to maintenance.

## Reproduction

Run `python scripts/physics_study.py`, `python scripts/sierra.py --cache ../raw/physics` and `python -m pytest -q tests/test_sierra.py`. Four checks pass, including a complete native gap reconstruction. Follow up with displacement controls, quality sensitivity and independent recalculation.
