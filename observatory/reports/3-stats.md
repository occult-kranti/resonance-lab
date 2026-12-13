# Round 3 · What the station data support

The first screen yields **one candidate geomagnetic association** and **one suspicious pattern in chart readability**. Neither establishes a mechanism. None of the eligible numeric, astrological or cultural contrasts passed either multiplicity correction at 0.05. Most sources are too short for formal tests. Individual repeated dates such as 12/12 cannot reach 20 observations in the longest measured series.

## Geomagnetic result to challenge

At Akademik Vernadsky, on days with at least one Kp ≥ 5 interval, the median first-mode north–south (NS) plotted frequency averaged **0.00924 Hz higher** than controls. Of 594 targets, 563 had charts, 556 passed signal eligibility and 523 had both controls for at least one weekly lag. The estimate uses 1,385 symmetric pairs across 19 years. Nominal 95% year-bootstrap interval +0.00687 to +0.01222 Hz, two-sided Monte Carlo p = 0.000030, Holm 0.02949, Benjamini–Hochberg (BH) 0.00984.

The nonweekly estimate was +0.00794 Hz (529 targets, Holm 0.02460). The phase-matched estimate weakened to +0.00571 Hz (488 targets, Holm 0.54057). Vernadsky east–west (EW) was −0.00203 Hz on weekly matching (527 targets, Holm 1). That directional disagreement matters. The same weekly NS comparison was +0.01039 Hz at SOUSY (159 targets) and +0.01658 Hz in the Sierra Nevada numeric series (162). The corresponding EW differences were +0.01183 and −0.00617 Hz. Neither shorter record met the year criterion. A positive NS direction is a useful replication target, with plausible confounding by latitude, source geometry, fit or display bias, solar cycles and season. Geomagnetic thresholds mark Earth responses and can occur after solar events.

Lunar eclipse dates at Vernadsky had **0.89 percentage points fewer unreadable NS hours** than weekly controls, a coverage result (43 of 44 targets, 154 pairs, 19 years, nominal 95% interval −1.36 to −0.51 points, p = 0.000030, Holm 0.02949, BH 0.00984). The nonweekly estimate was −0.57 points (Holm 0.92540). Sparse gaps make the symmetric sign assumption especially doubtful. Check an alternative calendar null before interpreting.

## Repeated dates

Each target contributes its daily median minus the average of eligible control medians. These estimates pool the 12 recurring dates, with all month-equals-day dates excluded from controls.

| Series, mode 1 | Targets in span | Chart or record | Eligible | Matched | Pairs | Difference, Hz | Nominal 95% interval, Hz | Holm |
|---|---:|---:|---:|---:|---:|---:|---|---:|
| Vernadsky NS | 225 | 216 | 212 | 209 | 754 | +0.00134 | −0.00167 to +0.00425 | 1 |
| Vernadsky EW | 225 | 216 | 214 | 210 | 760 | −0.00198 | −0.00596 to +0.00219 | 1 |
| SOUSY NS | 87 | 73 | 73 | 72 | 223 | +0.00430 | 8 years only | — |
| SOUSY EW | 87 | 73 | 73 | 72 | 223 | −0.00061 | 8 years only | — |
| Sierra Nevada NS | 66 | 66 | 61 | 59 | 220 | +0.01572 | 6 years only | — |
| Sierra Nevada EW | 66 | 66 | 59 | 57 | 199 | +0.00829 | 6 years only | — |

Vernadsky NS/EW pooled flag-rate differences were −0.14 and −0.05 percentage points, missing-rate differences +0.08 and −0.24 points, all Holm 1. The smallest numeric p-value was 0.00441 for digital root 4 on the nonweekly NS frequency screen (Holm 1, BH 0.09434). Digit patterns can alias lunar phase. Phase controls are included. The 11:11 and other minute-level screens cannot be evaluated on these hourly or daily data. A difference near zero with wide uncertainty cannot rule out small effects.

## Reconstruction and eligibility

| Series | Documented slots | Readable | Scored | Eligible days | Flagged slots |
|---|---:|---:|---:|---:|---:|
| Vernadsky NS | 154,152 | 152,926 | 152,836 | 6,361 | 956 |
| Vernadsky EW | 154,152 | 153,668 | 153,595 | 6,384 | 1,013 |
| SOUSY NS | 55,896 | 55,612 | 55,612 | 2,323 | 150 |
| SOUSY EW | 55,896 | 55,805 | 55,805 | 2,323 | 165 |
| Sierra Nevada NS mode 1 frequency | 47,856 | 44,601 | 44,439 | 1,830 | 640 |
| Sierra Nevada EW mode 1 frequency | 47,856 | 43,517 | 43,339 | 1,752 | 939 |
| Hornsund daily peak | 365 | 364 | 364 | 364 | 1 |
| Nagycenk half-hour slots per series | 528 | 525 | 0 | 0 | — |

Across polar charts, 2,284 of 417,848 scored component-hours exceeded 3.5 in absolute value. Holding the ±28-day window fixed, thresholds 3 and 4 flagged 4,367 and 1,346. At threshold 3.5, ±14 days flagged 3,547 of 405,428 and ±56 flagged 1,474 of 418,011. These selections depend on methodology.

The longest polar trace gap was 37 hours in Vernadsky EW starting 1 May 2011 00:00 UTC. Sierra Nevada had a 758-hour gap in hourly support across both components from 26 February 2017 22:00 until 30 March 2017 12:00 UTC. During that window SOUSY EW had 758/758 readable plotted hours and Vernadsky EW 734/734 on acquired charts. Distinguish missing processed values from instrument interruption. Across all 25 series, 6,869 missing intervals and 5,124 high/low intervals count overlapping components, modes and measurements separately. Do not sum them as station downtime.

## Statistical limits and next checks

[The protocol](../docs/protocol.md) was frozen before outcomes. Each contrast needs ≥20 matched targets and ≥10 represented years for inference. Of 31,575 exported rows, 22,263 had matched comparisons, 984 met inferential criteria, all at Vernadsky. This family includes all eligible designs, shifts, channels, events and endpoints. At 0.05 there were 147 unadjusted, 13 BH and 3 Holm results. BH is exploratory because tests overlap. The 3 Holm results cover two questions. Dependence across years, reused controls and asymmetric contrasts can invalidate nominal uncertainty.

Year-block bootstrap intervals use 4,999 draws. For adequate resolution under Holm, 199,999 sign draws plus the observed statistic were set before running the full screen. All draws use seed 7301. Check exact signs, a calendar displacement null, time shifts, covariates and simultaneous observations in round 4. Review [the data dictionary](../docs/statistical-exports.md) and all contrasts before interpreting a subset.
