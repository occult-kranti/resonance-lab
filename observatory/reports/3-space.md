# Round 3 · Lunar calendar replication and solar transport

We recovered the **56 lunar coincidences** in the earlier summary. The weekly matched difference is small, with a 95% interval extending both above and below zero. A separate space-weather check shows that the date of a solar ejection and the arrival of plasma near Earth have different relationships with geomagnetic storms. **Neither analysis uses Schumann measurements.**

## Calendar replication

All dates are Gregorian, with the [historical time convention](2-space.md) before modern UTC. An event counts when its geocentric phase instant falls on the target day. The [event table](../data/calendar.json) gives each year and [pair audit](../data/calendar-pairs.csv) gives each selected control. The 1961–2025 window has 65 occurrences per row, the extended 1932-01-01 through 2026-12-12 window has 95. The extension overlaps the earlier period.

| Date | New, 1961–2025 | Full, 1961–2025 | New, extended | Full, extended |
|---|---:|---:|---:|---:|
| 1/1 |3|1|5|1|
| 2/2 |0|3|1|4|
| 3/3 |2|2|3|4|
| 4/4 |3|3|4|5|
| 5/5 |3|1|4|2|
| 6/6 |2|2|4|3|
| 7/7 |2|1|2|3|
| 8/8 |3|3|4|4|
| 9/9 |3|2|4|4|
| 10/10 |1|2|3|3|
| 11/11 |3|3|5|3|
| 12/12 |4|4|5|4|
| Total |29|27|44|40|

The first period has 56/780 (7.18%) coincidences and the extension 84/1,140 (7.37%). The additional 360 dates contribute 28, including the full moon of March 3 and new moon of October 10, 2026. Calculated December 12 new moons occurred in 1947, 1966, 1985, 2004 and 2023. Full moons occurred in 1970, 1989, 2008 and 2019. Western Easter coincides with April 4 in 1999, 2010 and 2021 in the [calendar reviewer’s table](../data/calendar-repeated.csv). The near-midnight full moon in October 1984 belongs to October 9 UTC. All 4,698 phase dates were cross-checked by a second astronomical algorithm.

### Why the previous control count differs

Apply ±7, ±14, ±21 and ±28 days. Require both controls inside the analysis period and neither control itself a repeated date. Cross-year pairs are permitted. Use at least one pair, with equal weights across targets and equal weights within each target. Of the 3,120 possible pairs in 1961–2025, only six are lost. January 1, 1961 has no comparison to its left, and December 12, 2025 lacks two late controls. That leaves **779 matched targets and 3,114 pairs**. The earlier summary's 776 targets and 3,022 pairs would require further undisclosed exclusions. We cannot reconstruct its reported 7.09% and 6.99% rates from the stated rules. January 1, 1961 contributes one unmatched lunar hit.

| Period and design | Matched dates | Pairs | Target | Controls | Difference in percentage points, 95% interval | Raw p | Holm |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1961–2025 weekly |779|3,114|7.06%|6.92%|+0.14 [−1.67, +1.96]|.8891|1|
| 1961–2025 nonweekly |779|3,115|7.06%|6.82%|+0.24 [−1.62, +2.07]|.8173|1|
| Extended weekly |1,138|4,552|7.38%|7.01%|+0.37 [−1.05, +1.86]|.6368|1|
| Extended nonweekly |1,138|4,552|7.38%|6.78%|+0.60 [−0.88, +2.14]|.4569|1|

New and full moons are about 14.8 days apart on average. A weekly design includes multiples near both a half and a whole lunar cycle. Among matched targets already containing a lunar event in the first period, 9.32% of the weighted weekly controls also contain one. With ±5, ±11, ±17 and ±23 day controls the corresponding proportion is zero because those gaps avoid the usual phase spacing. Both sets therefore condition the comparison. Neither yields convincing evidence of an excess. The dates and sky positions are deterministic. The resampling model describes variability under the stated assumptions, without creating independent observations.

## Solar transport check

![Storm-day probability differences and pointwise intervals for two event catalogs](../data/solar-delay.svg)

A storm day has at least one GFZ three-hour Kp value ≥5. The lag is the date of the storm observation minus the catalog date. We compare storm-day rates on matched sets using all lags from −4 through +4 days. [Full results](../data/solar-delay.json) include every lag, alternative offsets, time splits, uncertainty and adjusted values.

- SOHO/LASCO detected halo coronal mass ejections on 927 of 11,191 catalog days. Weekly matching retained 909 days and 2,666 pairs. Three days after a report the storm rate was 22.77% compared with 9.85% for matched dates. The difference was +12.92 percentage points [9.64, 16.33], Holm p=.0018. The nonweekly difference was +12.63 points. Weekly differences were +17.33 through 2010 and +9.89 from 2011.
- The Richardson/Cane catalog contains near-Earth interplanetary CME plasma starts on 637 of 10,996 days. Weekly matching retained 634 and 2,193 pairs. Same-day storm rates were 42.43% versus 9.30%, a difference of +33.13 points [28.14, 37.67], Holm p=.0018. The nonweekly difference was +33.40 points. The two time slices yielded +36.53 and +29.44 points.
- Storm rates were also elevated one day *before* a plasma onset (+8.42 points, Holm p=.0018). Shock and sheath effects can precede plasma classification. The −2 day remote-ejection contrast was +4.24 points, Holm p=.078. Eruptions cluster during active periods, and the catalogs capture different populations. These contrasts cannot establish travel times of particular ejecta. The daily lags and their intervals do not establish which neighboring peak is larger.

All catalog dates had complete Kp outcome windows. Remaining missingness includes intervals outside the two catalogs and unknown internal reporting gaps. A zero means no listed event. Solar cycles and repeated storms can create dependence between years. These overlapping data checks require independent external validation before a forecasting interpretation.

## Audit

The [original protocol](../docs/protocol.md) and [context definitions](../docs/context-protocol.md) describe 9,999 calendar-year bootstrap draws, sign randomization, pointwise intervals, Holm and Benjamini–Hochberg adjustments. Calendar and transport checks have four and 18 tests respectively, separate from station hypotheses. The [binary exposure file](../data/space-flags.csv) leaves uncovered dates empty. Rebuild using scripts/space_flags.py, scripts/context_analysis.py and scripts/solar_plot.py, in that order. Six offline checks in tests/test_space_context.py passed, including inspection of every selected calendar pair. The rendered figure was checked in headless Chromium.
