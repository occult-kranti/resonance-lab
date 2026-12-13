---
name: calendar-confounds
description: Audit date, clock, festival or astrological associations in a time series. Use when repeated digits, lunar phases, civil-calendar holidays, local midnight or time-zone conventions can change exposure assignment.
---

# Calendar specialist

Start by separating the ephemeris, the local civil calendar and the instrument clock. The deliverable is a source-linked exposure matrix, coverage report and independent sensitivity checks. Keep all target dates, null results and unsupported contrasts.

## Before reading the signal

1. Record the period, cutoff, station, endpoint, eligibility, expected cadence, timestamp semantics, jurisdiction, time zone and UTC conversion. Freeze each numeric definition, effect, controls, correction family and planned sensitivities. Preserve known prior results separately. Timestamp the plan and disclose prior outcome access.
2. Distinguish station samples, daily maxima, chart traces and unpublished intervals. Check whether a label marks a start, end, rounded midpoint or local wall time. A one-minute test needs a one-minute or finer series with sufficient clock accuracy and the selected control minutes. A daily maximum's timestamp does not supply that series.
3. For each named observance, document its calendar authority, region, time of day, uncertainty, span, evidence and actual year coverage. Store a local nominal day separately from any verified UTC boundaries. A sunset start belongs to the preceding civil evening. Separate computed tithis from observed festivals and sidereal sectors from tropical ones. Never interpolate unsupported calendar years.
4. Model each event exposure as one, zero or unknown. Apply an unknown mask to controls as well as targets. Group consecutive festival days in uncertainty calculations. Keep multiple overlapping labels available without counting a single day twice for one exposure.

## Challenge a result

- Recompute phases by a different astronomical method. Inspect near-midnight cases using unrounded instants. Record the time scale before the UTC era. Shorten the search bracket whenever a body can traverse two sector boundaries in a step. Check the entire sequence.
- Test a constant mean lunar month, alternative eras and civil zones. A digital root can track lunar age because of the arithmetic of the Gregorian year and synodic month. A 14-day control approximates opposite phase. A four-week control approximates the same phase. Use nonweekly controls and phase-matched sensitivities for nonlunar hypotheses. Conditioning on the defining phase can remove a lunar exposure entirely.
- Report adjacent-day sensitivity and denominators on common support. Use local sunrise or sunset alternatives when warranted. For rounded midpoints, omit uncertain midnight labels in a separate sensitivity, retain the same support criterion and recompute baselines.
- Rebuild counts, matches and effects independently. Separate agreement on the same inputs from replication using independent stations or years. Disclose which hypotheses were added after looking at data. Do not interpret a single low unadjusted p-value across many comparisons as a discovery.

## Observatory regression examples

Run the commands in [the final calendar report](../../reports/5-culture.md) from the observatory root. These numerical checks are specific to this release. When extending coverage, retain the historical slice and review differences before updating tests.

- Check all 12 cells of the 1961–2025 lunar table and the 1984-10-09 full moon near 23:58 UTC. Verify 29 new and 27 full moons in 780 UTC repeated dates. Verify 51 combined when assigning civil dates in New York.
- Check all 27 lunar mansions in order. A once-daily scan skipped Magha on 25 January 1932. Rebuild with half-day brackets.
- Check uncovered Diwali years remain blank, then verify 299 repeated dates have three-day common support. Rebuild the mean-month comparison clock to reproduce root 2 versus root 6 counts of 212 versus 2 for new moons in the replication era.
- Verify 68 first-mode comparisons against the Sierra Nevada screen. Recompute every hourly median from ten-minute labels. Omitting the midnight label removes four north–south and eleven east–west hourly medians in this release. Report sensitivity in hertz.
