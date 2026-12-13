# Is the event hour unusual?

This exploratory follow-up was specified on 13 December 2026 after the daily associations, cross-station screen and the 6 September 2017 flare graph were known. The web application shows individual dates and hours. This separate timing check uses all eligible event hours in the archive for each source. It is a new analysis family and cannot provide prospective replication.

## Design

Take the 24 hourly series from the 25-series archive. Exclude Hornsund's daily peaks. Use reported maxima of all M and X candidates with a usable time and the M and X subsets. Test the four principal Moon phases separately. Also examine conjunctions, oppositions and the combined planetary group onsets. Each onset time represents a noon sample, not a physical impulse. Regional observances lack comparable instants. Count at most one target per UTC hour per group. Two simultaneous flare peaks have one opportunity for an observation. The scored value summarizes the hour containing the target. Anticipatory or delayed responses cannot be isolated within an hourly value.

For each series and group compare five measures at the same UTC hour on ±7, 14, 21 and 28 days. Repeat at ±5, 11, 17 and 23 days to probe lunar aliasing. Require both members of each pair, excluding any date containing the selected exposure or without known catalog support. Keep targets on dates with reports even if adjacent catalog files could be incomplete. This availability rule cannot detect unreported events. Calculate target minus the average of its control hours, then weight targets equally.

- Measured value, when present, in source units.
- Absolute robust score above 3.5, among scored hours.
- Hourly reading missing within a documented grid. Either half-hour mark supports an hourly Nagycenk reading.
- No reading available, including an archive absence between the first and last dates of the series.
- No dated archive entry in that span.
- High and low flags are tabulated separately as counts. Only the combined flag enters the matched analysis.

Report counts, effects, nominal 95% calendar-year block bootstrap intervals and year sign-flip diagnostics as in the [original protocol](protocol.md), with both designs corrected together using Holm and Benjamini–Hochberg. Require at least 10 calendar years and 20 matched targets. Omit inference when fewer than five years have nonzero aggregate differences. This reduces degenerate gap comparisons. Clustering, asymmetric gap processes, solar cycles, repeated dates, shared instruments, changing data quality and year dependence can still invalidate these diagnostics. No temporal coincidence identifies a cause. These are associations in the available record and cannot determine what happened in an unobserved signal.

## Results

The [complete table](../data/event-hours.csv) includes all 2,400 combinations, with 177 supported tests. Five passed Holm 0.05. Four involve overlapping flare samples and the fifth is sensitive to the controls. They are leads from a retrospective screen. None of the supported tests on missing hours, absent charts or the combined no-reading outcome passed Holm 0.05. These results say nothing about the reasons for absent data.

| Vernadsky EW mode 1 | Matching | Matched hours | Difference | Nominal 95% interval | Holm p |
|---|---|---:|---:|---:|---:|
| M and X peak frequency | weekly | 1,205 | +0.01651 Hz | +0.01288 to +0.02070 | 0.02640 |
| M and X peak frequency | nonweekly | 1,193 | +0.01670 Hz | +0.01172 to +0.02146 | 0.03915 |
| M peak frequency | weekly | 1,115 | +0.01395 Hz | +0.01081 to +0.01767 | 0.02640 |
| M peak frequency | nonweekly | 1,108 | +0.01474 Hz | +0.01022 to +0.01946 | 0.03915 |
| New Moon flag rate | weekly | 217 | −1.306 pp | −1.913 to −0.796 | 0.02567 |
| New Moon flag rate | nonweekly | 218 | −1.051 pp | −1.715 to −0.493 | 0.29340 |

**Flares.** The Vernadsky span contained 1,408 distinct M/X peak hours. On EW, 1,344 were readable, 57 had no archive entry and seven more lacked an hourly value. Nine high and four low flags occurred among the 1,344. The no-reading rate for 1,298 matched hours was 4.47% against 6.64% at weekly controls, Holm p = 1. Read the [complete-window check](flare-timing.md) for timing, clustering and instrument concerns. The 1,143 complete windows gave +0.00901 Hz after accounting for the six-hour lead-up, with a pointwise interval +0.00765 to +0.01037 Hz. Flares, persistent solar activity, geomagnetic conditions, day–night geometry, lightning and signal processing can covary.

**Lunar phases.** Of 233 New Moon instants at the same site, 220 had readable EW estimates. Zero were flagged. The full Moon and first quarter also had zero EW flags in 215 and 218 scored hours, respectively. [Calendar rotations](moon-timing.md) put the chance of zero New Moon flags near one in four. The high weekly control rate accounts for much of the contrast. There is no reliable evidence here for a lunar suppression of anomalies.

**Planetary groups.** At Vernadsky NS, all 24 cluster onsets had readable noon values. No flag occurred in the onset hours. Three of the 24 calendar dates had at least one flag at another hour. The weekly contrast from 23 matched onsets was +0.00833 Hz (pointwise −0.00264 to +0.01651, Holm p = 1). Apparent angular proximity is a geometric selection. The results cannot establish a planetary influence.

## Table key

The outcome codes level, flag, missing, empty and archive follow the order above. Rates in the CSV are fractions. The eligible column counts independently of paired support. The hours, readings, absent, scored, high and low fields describe the full set of target hours before matching. The matched, years and pairs fields describe paired support. Informative counts years with an aggregate difference above 10⁻¹² in absolute value. Effect is the average signed difference. Lower and upper are the nominal interval. P is the unadjusted sign-flip diagnostic, holm and bh are adjusted. Use the [source code](../scripts/event_hours.py) and [tests](../tests/test_event_hours.py) for replication.
