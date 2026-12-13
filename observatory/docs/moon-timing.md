# Are new-moon hours unusually quiet at Vernadsky?

**Zero frequency flags are common in this record.** In the east–west channel at Akademik Vernadsky, about one in four calendars produced by shifting new moons within each year also yielded zero flags. The weekly control hours had an unusually high flag rate. The difference deserves independent testing, but the data do not establish a lunar effect.

I selected this comparison after seeing the [event-hour screen](event-hours.md). This is an independent calculation on the same observations. All rotation diagnostics are exploratory and unadjusted for that selection.

## What was measured

The first-mode frequency was digitized from charts dated 6 March 2002 through 31 December 2020. A flag marks an unusually high or low frequency relative to the local same-hour baseline. An unflagged hour says nothing about an absence of electromagnetic activity. Of 153,595 scored hours, 1,013 were flagged (0.660%).

| Phase | UTC event hours | Scored | Flags |
|---|---:|---:|---:|
| New moon | 233 | 220 | 0 |
| First quarter | 233 | 218 | 0 |
| Full moon | 233 | 215 | 0 |
| Last quarter | 233 | 215 | 2 |

Every scored new-moon hour had a reading. Thirteen dates lacked an archived chart. These dates were excluded from the flag rate. Counts come from fresh calculations on [the digitized series](../data/polar.csv) using the [protocol](protocol.md). The [Moshier phase check](../data/phase-checks.csv) agreed with the astronomical catalog on all four sets of event hours. The recomputed score availability and flag indicators matched the original series at every hour.

## How the comparison changes

For each target, average the scored control flags at the same UTC hour across complete symmetric pairs. Then weight matched targets equally. Weekly distances are 7, 14, 21 and 28 days. Nonweekly distances are 5, 11, 17 and 23 days. The same calendar date cannot be both exposure and control. The frequency flag threshold is an absolute robust score above 3.5.

| Quantity | Weekly | Nonweekly |
|---|---:|---:|
| Matched targets / pairs | 217 / 807 | 218 / 797 |
| Control flags / control slots | 17 / 1,614 | 14 / 1,594 |
| Weighted target minus control, percentage points | −1.306 | −1.051 |
| Original nominal 95% year-block interval, points | −1.913 to −0.796 | −1.715 to −0.493 |
| Original sign test, Holm adjusted across 177 contrasts | 0.0257 | 0.2934 |
| Mean weighted control rate after rotating years | 0.635% | 0.624% |
| Within-year rotations, absolute-effect tail | 0.0236 | 0.0525 |
| Within-month rotations, absolute-effect tail | 0.0261 | 0.0641 |

The weighted control rate differs from dividing pooled flags by pooled slots because targets have unequal numbers of complete pairs. The weekly controls had three, four, four and six flags at the four distances, respectively. A control rate at least as high as the observed 1.306% occurred with a within-year upper-tail estimate of 0.00475. Thus the contrast involves a concentration of control flags as well as the zero target count.

## Rotating the dates

For each of 19,999 draws, rotate the dates by one uniform integer offset per calendar year, independently across years. Wrap within that year's portion of the archive. Keep each UTC hour, all observed values and all gaps fixed. Recompute exclusions, availability, complete pairs and weighted contrasts for every schedule. Repeat using independent offsets within each year-month. This second check preserves season more closely but distorts lunar spacing and changes pair availability. Neither check preserves every feature of the actual calendar.

The absolute-effect tail counts simulated differences at least as large in magnitude as the observation, including ties and adding one to numerator and denominator. These estimates differ from comparing annual signs. With no target flags, every informative year necessarily contributes a negative difference. Fourteen annual contributions were nonzero for weekly controls. If signs were symmetric and independent, unanimity in either direction would have probability 2/2¹⁴. Sparse, unequal target and control counts make that assumption questionable. Even under within-year rotations, unanimity in at least 14 informative years was uncommon (8 of 19,999 draws). The contrast is sensitive to what is randomized.

## Does missingness explain the zero count?

Enumerating all allowable offsets separately for each year and convolving the resulting count distributions gives an exact **25.37%** probability of zero flags under this rotation model. Conditioning on exactly 220 scored event hours gives **24.22%**. Within months these probabilities are 21.27% and 20.37%. The observed 13 absent charts lie within the central 95% of the within-year simulations (11–20). Among 1,608 simulated schedules with exactly 220 scored event hours, the absolute-effect tails were 0.0236 and 0.0497. Conditioning on the count alone cannot determine whether the missing dates were systematically different.

No rotation creates observations for the missing hours. Instrument changes, seasonal structure, trace extraction, calendar boundaries and the original selection can still affect this comparison. A useful replication would freeze the timing, control design and threshold before examining a separate station or period.

## Reproduce

Run `python scripts/moon_timing.py` and `python -m pytest -q tests/test_moon_timing.py` from the observatory directory. The [rotation results](../data/moon-timing.csv) use NumPy seed 39121. Rates are fractions. The q025 and q975 fields describe simulated schedules, independent of the original confidence intervals. The unanimous-years statistic counts informative years only when all signs agree, otherwise zero. The exact-zero field comes from enumeration. Small differences from the simulated lower tail reflect Monte Carlo sampling.
