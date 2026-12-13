# Event comparison audit

**The browser and Python calculations agree. Large differences in data availability can still come from a handful of gaps.** The [event table](../data/event-summary.csv) compares each event date with symmetric pairs 7, 14, 21 or 28 days away. Both sides must qualify, and each matched target receives equal weight. Results below are descriptive.

## What counted as empty?

Inside a series' first and last documented dates, an empty day has either no archived entry or no valid reading in an acquired record. A partially observed day with one usable value counts as nonempty even if it fails daily signal eligibility. Outside the span the outcome is unknown. The separate missing-slot outcome requires a documented grid.

Each cell below gives **matched dates (difference in percentage points)** for empty days in first-mode north–south frequency. Positive values mean more empty dates at the event than at its controls.

| Event | SOUSY | Vernadsky | Sierra Nevada |
|---|---:|---:|---:|
| Christmas | 7 (−19.64) | 18 (−2.78) | 5 (−2.50) |
| Full moon | 89 (−1.40) | 232 (+0.75) | 67 (−0.37) |
| New moon | 90 (−4.86) | 233 (−0.54) | 67 (−0.56) |
| All repeated dates | 87 (+1.72) | 225 (−3.22) | 65 (+1.54) |
| All M and X flare dates | 233 (+0.04) | 727 (−1.40) | 254 (+0.08) |
| All planetary cluster onsets | 2 (−31.25) | 24 (−8.16) | 3 (0.00) |

The −31.25 points at SOUSY come from only two onset dates, both readable. Sierra Nevada's 97 empty dates occur in eight runs, with 61 dates in the longest two. Many controls can land in one gap. Serial dependence, reused dates, overlapping labels, solar coverage changes and weekly lunar aliasing limit interpretation. No inference about equipment failure, physical disappearance or causation follows.

## Reproduction

[Four tests](../tests/test_event_replication.py) verified 9,050 rows across 362 labels and 25 series. Using the event book, Python reproduced all empty-day counts and the 5,154 supported differences. For the six groups above, independently rebuilding dates from calendar rules and source tables also reproduced matched target and control fractions for empty days and archive absence across all 25 series. The expanded flare list uses recorded M and X dates and excludes controls without coverage on the date and its predecessor. Cluster dates count distinct onsets.

Against the [original weekly contrasts](../data/contrasts.csv), all 7,125 comparable level, flag-rate and missing-rate counts agreed. Of these, 4,935 had estimates. Maximum absolute differences were below 0.000000043 in source units and 0.00000000005 in rates, consistent with export rounding. Two Chinese New Year labels share one prior definition. Eclipse subtypes and named seasons match the four earlier pooled calendars only after union, so their individual estimates were excluded from that comparison. Agreement checks computation on shared inputs. Independent data would be needed to test a new association.

```sh
python -m pytest -q tests/test_event_replication.py
```
