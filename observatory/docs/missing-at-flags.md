# Do missing records coincide with unusual readings elsewhere?

**Some gaps coincided with an unusual reading elsewhere. The direction was inconsistent.** In six of 12 station and component comparisons, missingness was higher during a flag. In the other six it was lower. Similar or larger differences often occurred when we displaced the target station by a day or a week. These records provide no consistent evidence for a shared interruption timed to unusual frequencies.

For example, Sierra Nevada lacked a north–south reading during **22 of 257** Vernadsky flags (8.56%) and **3,165 of 46,714** comparable unflagged hours (6.78%). Using SOUSY flags instead, the Sierra Nevada rates were **6 of 106** (5.66%) and **3,070 of 37,097** (8.28%). The two reference stations cover different periods.

## Exploratory design

Recorded 13 December 2026 UTC, before computing these conditional fractions. This follow-up was motivated by the missing-data hypothesis after the original anomaly screens and joint-missingness counts were known. It is outside the original family of tests. The results are descriptive.

Use hourly mode 1 frequency on the same component (NS or EW) at two different stations among Vernadsky (VER), SOUSY (SOU) and Sierra Nevada (SN). Study all six directions on both components. In the notation X ← Y, **X** is the station whose reading may be missing. **Y** supplies the flag. Anchor every comparison at a documented, scored Y hour. A station cannot flag its own missing value.

1. At zero shift, require an acquired X slot on the same UTC grid. Classify X as missing when its hourly value is absent, regardless of whether X has a usable local baseline. Unknown archive dates stay outside the denominator.
2. Compare the fraction of X slots missing among Y hours with absolute robust score above 3.5 to the same fraction among scored Y hours at or below 3.5. Report missing counts, denominators and their difference in percentage points. Show the high and low tails separately alongside the combined result. Require a nonempty denominator for each fraction.
3. For displacement controls keep the same Y hours throughout. Require X documentation on all five offsets −7, −1, 0, +1 and +7 days. Empty values count as documented when the archive provides the slot. Positive offsets look at later X slots. Compare the central result within this restricted set against the four displaced results. This checks timing without changing the Y sample.
4. Report distinct flagged UTC dates and dates with overlapping missingness to expose concentration within days. Avoid pooling components, directions or station pairs as independent observations. Do not attach significance labels or infer causes from these checks.

The [original scoring protocol](protocol.md) compares each value to the same hour on surrounding days within ±28 days, excluding the target. The median absolute deviation times 1.4826 sets the scale. At least 20 comparisons and a positive scale are required. A flag identifies an unusual frequency in a processed product. It does not measure signal strength.

## Same-hour comparisons

NS and EW refer to north–south and east–west magnetic components. Each fraction counts missing X slots over eligible hours in its Y category. The final column counts distinct UTC dates with overlap over dates with a flag. Differences in percentage points use unrounded rates.

| Missing X ← flagged Y | Component | During Y flag | During scored, unflagged Y | Difference, points | Dates |
|---|---|---:|---:|---:|---:|
| VER ← SOU | NS | 2/150 (1.33%) | 244/54,576 (0.45%) | +0.89 | 2/98 |
| VER ← SN | NS | 9/625 (1.44%) | 208/43,224 (0.48%) | +0.96 | 4/257 |
| SOU ← VER | NS | 1/257 (0.39%) | 278/54,502 (0.51%) | −0.12 | 1/122 |
| SOU ← SN | NS | 1/546 (0.18%) | 131/33,561 (0.39%) | −0.21 | 1/215 |
| SN ← VER | NS | 22/257 (8.56%) | 3,165/46,714 (6.78%) | +1.79 | 12/117 |
| SN ← SOU | NS | 6/106 (5.66%) | 3,070/37,097 (8.28%) | −2.62 | 3/66 |
| VER ← SOU | EW | 0/165 (0.00%) | 98/54,752 (0.18%) | −0.18 | 0/95 |
| VER ← SN | EW | 8/920 (0.87%) | 114/41,834 (0.27%) | +0.60 | 2/417 |
| SOU ← VER | EW | 0/305 (0.00%) | 91/54,605 (0.17%) | −0.17 | 0/157 |
| SOU ← SN | EW | 1/775 (0.13%) | 7/32,358 (0.02%) | +0.11 | 1/339 |
| SN ← VER | EW | 27/279 (9.68%) | 4,250/46,804 (9.08%) | +0.60 | 14/136 |
| SN ← SOU | EW | 11/115 (9.57%) | 4,026/37,221 (10.82%) | −1.25 | 9/67 |

Splitting flags by sign can produce large differences on very few dates. For SN ← VER EW, 14 of 86 high flags (16.28%) overlapped missing SN hours, concentrated on five dates. The low side had 13 of 193 (6.74%) on ten dates. Both compare with the same 9.08% unflagged rate. The [full table](../data/missing-at-flags.csv) retains all positive, negative and combined tails.

## Displaced-time checks

The entries below are percentage-point differences on the **same anchor hours across all five columns**. The comparison set is stricter than the first table. For instance, requiring documentation a week either side leaves zero VER gaps among 895 flagged SN EW hours. All eight simultaneous overlaps in that comparison fell outside this stricter sample.

| Missing X ← flagged Y | Component | Y flags | −7 days | −1 day | Same hour | +1 day | +7 days |
|---|---|---:|---:|---:|---:|---:|---:|
| VER ← SOU | NS | 144 | −0.47 | −0.42 | +1.00 | −0.39 | +0.24 |
| VER ← SN | NS | 595 | −0.49 | +0.55 | +0.23 | +0.06 | +0.02 |
| SOU ← VER | NS | 202 | +0.55 | +0.06 | −0.41 | −0.46 | −0.53 |
| SOU ← SN | NS | 402 | +0.11 | +1.10 | −0.13 | −0.42 | +0.11 |
| SN ← VER | NS | 257 | −0.99 | +2.94 | +1.74 | +3.29 | +4.48 |
| SN ← SOU | NS | 106 | −5.42 | −0.74 | −2.64 | −3.64 | −0.01 |
| VER ← SOU | EW | 163 | −0.20 | −0.17 | −0.13 | −0.13 | +0.43 |
| VER ← SN | EW | 895 | −0.05 | −0.16 | −0.24 | −0.22 | −0.04 |
| SOU ← VER | EW | 240 | +0.32 | −0.10 | −0.10 | −0.13 | −0.19 |
| SOU ← SN | EW | 575 | +0.15 | −0.02 | +0.17 | −0.02 | −0.01 |
| SN ← VER | EW | 278 | +4.14 | +0.08 | +0.38 | +3.23 | +3.47 |
| SN ← SOU | EW | 115 | −2.66 | −2.80 | −1.08 | +4.00 | −1.42 |

## What the overlap rows represent

The [88 overlapping pair-component hours](../data/missing-at-flags-hours.csv) span 81 UTC hours, 41 dates, 41 distinct gap IDs and 52 distinct anomaly IDs. Of these 88 rows, 30 occur on 3 and 5 February 2017 alone. The following source checks describe the observed overlaps after inspection.

- **Sierra Nevada** accounts for 66 rows as X. Of those, 54 have no accepted ten-minute reading and 12 retain one or two of six. Three are required for an hourly estimate. In 46 of the 66, all six time labels are also absent in the [alternate processing](../data/sierra-fit-missing.csv). In seven, all six time labels are present in the alternate deposit despite no reading in the main product. Both deposits use the same station. A timestamp alone cannot establish a valid fit.
- **Polar charts** account for 22 rows as X. Fourteen have zero usable trace columns and eight have partial support below the required 11 columns. Curves can overlap or reach plot boundaries. Missing plotted information cannot establish that a sensor stopped.
- **An example on 5 February 2017** shows the difficulty of causal interpretation. At 12:00 UTC both Sierra Nevada components lack support. Both deposits show absent ten-minute labels in [11:10, 17:10) UTC. At Vernadsky the NS trace is 7.7979 Hz (robust score −9.12), while EW is 8.1947 Hz (+11.37). The latter rests on just 11 supported columns close to the upper plotting limit of 8.2 Hz. Both SOUSY traces remain readable. The [native gap register](../data/sierra-gaps.csv) and [scored observations](../data/scores.csv) preserve the evidence. The time labels are nominal. Sierra Nevada uses rounded interval midpoints.

Hours within a gap are correlated. A long gap can span several timing controls. Even a reference hour outside a selected X gap may come from the same storm or adjacent instrument problem. The unflagged comparison pools different seasons and observing conditions. Selection on Y being scorable excludes any hour where all stations are blank. For simultaneous absent values, use the [separate joint-absence analysis](../reports/4-stats.md). These checks cannot recover an unobserved true frequency at X. An independent test would need site logs, stable detection limits, a fixed event definition and a fresh observation period.

## Reproduction and columns

Run from the observatory directory after rebuilding the station summaries, alternate-fit time mask and episode register.

```sh
python -m scripts.hourly_profiles
python -m scripts.missing_at_flags
python -m pytest -q tests/test_hourly_profiles.py tests/test_missing_at_flags.py
```

In the [comparison CSV](../data/missing-at-flags.csv), scope joint uses contemporaneous documentation. Scope common requires documentation at all offsets. The y_tail field selects both, high or low. For a single tail, hours in the opposite tail are excluded from both fractions. y_scored counts all scored anchor hours including the opposite tail. Fractions range from zero to one. difference_pp is the signed difference times 100. A blank fraction means an empty denominator.

In the [overlap CSV](../data/missing-at-flags-hours.csv), join x_gap_id and y_flag_id to [episodes.csv](../data/episodes.csv). on_common_grid marks eligibility at all timing offsets. The chart_columns fields count usable plot columns. sn_native_support counts accepted first-mode readings per nominal hour. x_sn_alternate_absent counts alternate time labels absent out of six. Inapplicable evidence fields remain blank. Independent checks reconstruct denominators from daily counts and grid membership, recover missing overlaps from source slots, and verify each event link against its half-open bounds.
