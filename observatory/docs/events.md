# Event explorer

[Open the explorer](https://occult-kranti.github.io/resonance-lab/observatory/#events) · [Download all event comparisons](../data/event-summary.csv) · [Independent audit](event-review.md) · [Event-hour analysis](event-hours.md)

The explorer joins 362 event choices to 25 dated frequency, amplitude, power and daily-peak series. A combination can legitimately have no observations. Several choices overlap, so the 9,050 summary rows are neither independent tests nor 9,050 discoveries.

## How to investigate a date

1. Select a family and an event, then select the physical quantity. VER and SOU are chart-derived polar frequency estimates. SN uses Sierra Nevada hourly summaries. NCK reports Nagycenk half-hour observations on a short interval. HRN has one Hornsund daily peak from a restricted window. NS and EW identify north–south and east–west components. Ez denotes the vertical electric field. M1, M2 and M3 denote resonance modes.
2. The default span runs between the first and last documented dates in that series. Choose a year system and a year for a month-by-month view. The wide view covers the Gregorian dates from 1993 to 12 December 2026. The 1993–2016 Nagycenk correlations describe the shape of daily frequency profiles and appear in the expanded station table where available. The earliest hourly series starts in March 2002. Earlier calendar dates can be investigated independently. No choice extends measurement coverage.
3. For a complete lunar year, choose **Lunar years → Every calendar day**, then a Chinese or Hijri year. Chinese years use the Gregorian year in which that lunar year begins. L marks a leap month. The Hijri calendar uses the Saudi Umm al-Qura convention. Observances are nominal civil dates. Jewish and Islamic observances often begin at local sunset. For some festivals the records cover only a first day or selected jurisdictions. Review [calendar sources](calendar-sources.md) and [year conventions](lunar-years.md).
4. Choose an event date or filter to flagged dates or gaps. Use the date link under the graph to revisit the selection. The time marker, when present, gives the selected event instant. Use the selector within Event context to switch peaks on a busy day. A specific clock minute belongs to an hourly summary. Its exact instantaneous signal is unknown. A 1–4 day lag changes the response date, without shifting the calendar label. At nonzero lag the event-hour marker is omitted.
5. The date table and dates CSV respect the status filter. The graphs comparing periods and the matched comparisons use all targets in the chosen period, avoiding selection on the outcome. Annual and monthly signal points average eligible daily medians. Slot fractions pool supported denominators. Day fractions exclude outside-span dates. The profile CSV provides target readings, baseline medians, signed robust scores and flags. A blank numeric field means unsupported. An unscored hour has no flag classification.

## Three examples

### Christmas, 2002–2020

The Vernadsky north–south first-mode series included 19 Christmas dates. The 2009 archive has no usable entry. The other 18 had 431 of 432 hourly readings. One hour crossed the flag threshold. On [25 December 2019](https://occult-kranti.github.io/resonance-lab/observatory/?family=Christian&event=Christmas&date=2019-12-25&series=3#events) the 11 UTC estimate was 7.8500 Hz against a 7.9239 Hz same-hour median, robust z = −3.86. The 21 UTC reading was missing. The two events were ten hours apart. The average daily median difference was +0.00099 Hz over 17 paired Christmas dates. This small sample does not support formal inference under the study's minimum of 20 matched dates.

### Flares on 6 September 2017

The [X-class view](https://occult-kranti.github.io/resonance-lab/observatory/?family=Solar+flares&event=X+class&date=2017-09-06&series=3#events) shows peaks at 09:10 and 12:02 UTC. All 24 Vernadsky NS hours were readable. Flags occurred at 01, 02 and 03 UTC. Neither peak hour was flagged. A single day-level coincidence would obscure that sequence. The [full flare study](flare-timing.md) uses complete windows across many dates. The legacy Space weather report-date series and the expanded Solar flares peak-date series use different clocks and coverage.

### When a date falls inside a gap

On [3 March 2017](https://occult-kranti.github.io/resonance-lab/observatory/?family=Repeated+dates&event=3%2F3&date=2017-03-03&series=11#events), the Sierra Nevada NS first-mode grid has no usable hours. The profile is blank for observations. Any dashed reference curve comes entirely from surrounding days. The cross-station table shows independent coverage on that date. The [interruption](findings.md) extends well before and after 3/3.

## Daily comparisons

Every event day counts once within a selection, even with multiple flares. Group onsets use the [geometry thresholds](sky-events.md). Repeating numbers follow the [original protocol](protocol.md). Machine time is UTC. A numeric pattern does not specify a physical cause. There is no complete minute-resolution data source supporting the repeating clock tests.

| Outcome | Eligible observations |
|---|---|
| Daily median | At least 20 scored hours across all four six-hour periods, or a valid daily peak for HRN |
| Flagged fraction | Flags divided by scored slots on eligible days |
| Missing slots | Missing divided by expected slots on a recorded grid, including completely missing days |
| No usable data | One if no archive entry or no valid observations, zero if there is any reading, within series bounds |
| No archive entry | One for an unsupported date between series endpoints, zero for a dated grid |

A flag requires an absolute robust score above 3.5 relative to the same hour in ±28 days, with at least 20 other valid hours and a positive median absolute deviation. Sparse comparator medians can appear for context without a score. The profile never joins lines across gaps. NCK daily counts use half-hour marks while the curve uses hourly medians. HRN shows only the published daily value. Its reported maximum time does not provide observations at other times. A single missing daily peak cannot establish 24 hours of downtime.

The controls use eligible symmetric pairs at ±7, 14, 21, 28 days or ±5, 11, 17, 23 days. The selected event is excluded from controls, as are known unsupported labels. For any repeated-date subset all day-equals-month dates are excluded. Both sides of a pair must qualify for the selected outcome. Controls can cross a year boundary. Lagged comparisons apply the same lag to responses on both sides. A control date without a reported event can still contain unrecorded activity. Whole-year patterns and the every-day view are descriptive only. Rate differences are percentage points. Reference pairs for each date are visible under the graph.

The [summary CSV](../data/event-summary.csv) uses the full series span, zero lag and weekly pairs. Prefixes level, flags, missing, empty and archive correspond to the five rows above. Suffixes n, target, control and delta count matched dates, their mean, the corresponding control mean and target minus control. Rates in the file are fractions. Contrasts are descriptive. The [original study](../data/contrasts.csv) and [separate timing analysis](event-hours.md) contain confidence intervals and corrected tests for supported hypotheses. Consult the [gap versus anomaly study](missing-at-flags.md) before interpreting gaps.

Source rights remain with the credited providers. See [attribution](../README.md), the [NOAA ledger](../data/sky-coverage.csv) and the [source register](../data/source-register.csv). Sierra Nevada adaptations are for noncommercial use under CC BY-NC 4.0.
