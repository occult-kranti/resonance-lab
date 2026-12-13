# Atmospheric physics · challenge and reconstruction · 13 December 2026 UTC

## What survived

A second implementation with Python's statistics library reproduced all three month-centered Pearson coefficients to 11 decimal places. Each control uses complete triples within the same month. Move the lightning observation by −14, −7, +7 or +14 days, recompute means on matched subsets and compare with unshifted values.

| Peak product | Paired days across checks | Same-date r range | Shifted r range | Removing outer 1% per tail of each variable |
|---|---:|---:|---:|---:|
| MTG flash | 189–267 | 0.696–0.760 | 0.054–0.124 | 0.685, n=343 |
| MTG group | 190–269 | 0.568–0.616 | −0.010–0.078 | 0.635, n=343 |
| WWLLN stroke | 196–280 | 0.148–0.260 | −0.063–0.081 | 0.161, n=348 |

Removing one month in turn left the flash coefficient in 0.687–0.730. For each matching day compare the Hornsund peak clock with all other valid lightning dates in its month, then average the individual match proportions. Exact bin overlap with flashes is 11.2% on target dates and 5.9% on those other dates. Groups yield 0.6% and 1.2%, strokes 5.8% and 3.4%. The strength association survives displacement checks best for flashes. Timing differs by product. Daily maxima cannot determine propagation speed or identify a particular causative discharge. These are descriptive controls using overlapping data. There is no independent station-year replication or inferential test.

Nagycenk on ten days excluding 19 February has 480 half-hour pairs. Frequency–amplitude r is −0.187, −0.696 and +0.518 for modes 1–3. After subtracting each clock slot's mean across those days, values are −0.440, −0.222 and +0.028. The apparent third-mode relation is particularly sensitive to diurnal structure.

## Sierra Nevada corrections

The [author's thesis](https://digibug.ugr.es/handle/10481/80703?show=full) §6.1 clarifies that the raw UTC starts become **interval midpoints rounded to the nearest 10 minutes** in the tables. Durations are for half-open runs of labels. Checking the independently deposited timing arrays found all 289,180 midpoints within five minutes of the grid. Start and stop instants of equipment failures remain uncertain.

From March 2013 through February 2017 all 25 calendar dates without raw file starts in both archive catalogues also lack all processed marks. Only 12 of those dates match the 19 listed in the processing paper. Two listed dates (5–6 November 2014) each have 24 file starts per sensor. File presence does not establish usable data. The thesis (Fig. 6.36 discussion) attributes a July 2014 interruption to station failure. Its introduction describes a technical failure after February 2017 and poorer quality afterward. The stated two-month duration conflicts with spreadsheet values on March 30–31 and much of April. Retain the measured label runs.

Thesis Tables 6.1–6.2 provide a separate acceptance rule. Applying those ranges would reject 1,331 additional NS and 251 EW marks. Full-period median first-mode peaks stay 7.8125 and 7.625 Hz. Different processing can change local event flags despite stable medians.

## Alternate fit product

[Rodríguez-Camacho and Salinas Extremera](https://doi.org/10.30827/Digibug.78098), [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/), provided another processing of the same instruments. The 2,133-day grid extends through 1 January 2019 with the last timestamp on 28 December 2018. Trailing blanks are censored. The time mask is distinct from each sensor's fit mask. A timestamp exists for 3,603 NS and 14,039 EW slots blank in the main spreadsheets. Jointly accepted first-mode peaks have median absolute differences of 0.0524 Hz (264,903 NS pairs) and 0.0703 Hz (249,190 EW pairs). Do not fill blanks or count both products as separate stations.

Daily medians use unmasked entries. The column fp gives fitted total peak frequency, p its amplitude spectral density, f the individual fitted center, s its width parameter, and psi the band power integral. Correction in round 5. Evaluation of the deposited fitting curves identifies s as the **half** width at half amplitude, despite full-width language elsewhere in the source. See the [physics guide](../docs/physics.md) for the isolated-component half-power ratio. A nonzero saturation fraction in an interval means some subwindows saturated. It does not imply that every sample clipped. No source notebooks were executed.

Run `python scripts/physics_challenge.py` and `python scripts/sierra_fits.py --cache ../raw/physics`. Full controls, overlap audit, fit provenance and daily summaries are in `physics-challenge.json`, `sierra-archive-comparison.csv` and `sierra-fit-*` under data.
