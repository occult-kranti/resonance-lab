# Solar flare reports and planetary groups

[Supplemental events](../data/sky-events.json) · [Coverage by report date](../data/sky-coverage.csv) · [Base ephemeris](../data/astro.json) · [Builder](../scripts/sky_events.py)

## What the clocks mean

For Sun rows, **utc is the reported maximum**, to the minute, with zero seconds used for ISO formatting. The civil date follows this maximum. If the maximum was blank, later than the reported end, or more than eight hours after the start, utc is null and date falls back to the report date for browsing. The eight-hour limit is a conservative review rule for implausible midnight rollovers. No missing peak has been estimated. A result based on the report date and a result based on the peak can therefore differ.

The source report begins on reportDate. startUTC and endUTC retain its time limits. A maximum or end before the start rolls to the next UTC date. An hour code above 23, for example 24:12, already includes that rollover. Dates in this supplement describe the catalog and do not imply any station coverage. Long durations, conflicting fields and shared peak minutes are flagged in quality. Pre-1997 times can be optical. For timing studies of X-ray responses, restrict to 1997 onward, require a usable peak and inspect source flags.

| Field | Reading |
|---|---|
| source, observatory, line | Catalog, satellite or generic GOES identifier, one-based input line. Join on reportDate to the coverage ledger for URL and file checksum. |
| class | Peak soft X-ray class in the 0.1–0.8 nm band at Earth. M1 corresponds to 10⁻⁵ W m⁻², X1 to 10⁻⁴ W m⁻². M1.4 denotes 1.4 × 10⁻⁵ W m⁻². These are reported, rounded classes across changing instruments and processing. |
| swpcEvent, selected | Modern daily report event number and whether the forecaster chose this observation among several reports (+). The number is not a globally unique identifier. |
| quality | Legacy time flags are preserved in source order for start, end, maximum, with dashes for blanks. Modern A, B and U mean after, before and uncertain. “Reported” carries no independent calibration guarantee. |
| alternates, duplicateLine | Other SWPC readings associated with a candidate or the original location of a repeated legacy record. |

### Catalog changes and exclusions

The X-ray Flare dataset was prepared by and made available through NOAA's National Geophysical Data Center (NGDC). [Annual GOES XRS reports](https://www.ngdc.noaa.gov/stp/space-weather/solar-data/solar-features/solar-flares/x-rays/goes/xrs/) from September 1975 through December 2016 use the [NOAA fixed-width format](https://www.ngdc.noaa.gov/stp/space-weather/solar-data/solar-features/solar-flares/x-rays/documentation/miscellaneous/xray.fmt.REVISED). Columns 24–27 supply the maximum. Before 1997, times on optically correlated records refer to the optical flare. We retain single-digit multipliers as printed and flag their low precision. Otherwise the numeric code uses implied tenths. The 2015 corrected file replaces the initial file. Four identical rows from 2006 are collapsed here. Other legacy events sharing a peak minute are retained because different positions or start times can denote different flares. The older daily series counts all 6,833 raw M and X reports, including the duplicates.

From January 2017 we use the [NOAA Space Weather Prediction Center edited event lists](https://www.ngdc.noaa.gov/stp/space-weather/swpc-products/daily_reports/solar_event_reports/) and their [field guide](https://www.ngdc.noaa.gov/stp/space-weather/swpc-products/daily_reports/solar_event_reports/docs/SolarEventReport.pdf). We read only XRA rows classified M or X. Maximum is the minute of peak flux. The end marks decay halfway to the pre-flare background. Cross-spacecraft reports of one peak minute are grouped. Same-instrument reports with identical start, maximum and class are grouped too. We prefer records without a duration above 12 hours, then the forecaster selection, then the first source line. Alternative reports are attached. This heuristic can merge simultaneous flares or miss duplicates with different peak minutes. Counts are catalog candidates, not independently verified physical events. The event lists are preliminary and can be revised. Original reports remain outside the application. Retain NOAA credits and check provider terms for redistribution.

The timing-free Tomsk response tables flare-x.csv and flare-y.csv cannot establish event times. Daily X-class labels in astro.json summarize the legacy reports. To count individual candidates, filter the supplement alone to group Sun. Do not add the daily labels again.

## Planetary groupings

The reference frame is geocentric apparent ecliptic longitude of date. We sample seven planetary barycenters at noon, Mercury through Neptune excluding Earth, with [JPL DE440s](https://ssd.jpl.nasa.gov/ftp/eph/planets/bsp/de440s.bsp) and Skyfield. Coverage is 1932-01-01 through 2026-12-12, using UT1 before 1961, historical UTC drift corrections for 1961–1971 and UTC with leap seconds afterward. The [base data](../reports/2-space.md) already provide 4,698 lunar phase instants, 1,259 perigees, 1,259 apogees and 36 multi-planet group onsets using a 10° arc. No base label is repeated here.

| Planets per combination | Enclosing arc | Supplement onsets |
|---:|---:|---:|
| 3 | ≤3° |103|
| 5 | ≤30° |32|
| 6 | ≤60° |35|
| 7 | ≤90° |9|

Sort longitudes and subtract the largest circular gap from 360°. This handles 359° and 1° as nearby angles. Compute each combination separately and record the first noon of a run as date and utc. The fields arcDeg and minArcDeg give the opening and smallest sampled spans in degrees. limitDeg is the threshold, lastDate is inclusive and days counts sampled noons. The first smallest sampled span occurs on tightestDate. Counts overlap across combinations and tolerances. Shorter sub-day groupings can be missed. Latitude, angular visibility, observer location, altitude and sunlight are outside this rule. These exploratory geometric definitions neither measure a force nor imply a terrestrial effect.

## Coverage and use as controls

The release has **8,995 flare candidates**, including 8,954 with usable reported times. Of 41 excluded maxima, 36 are missing and 5 fail chronology checks. Sixty-six peaks roll into the following date. Eight SWPC rows were retained as alternatives to their representative entries. Counts below are grouped by input date.

| Input | Available dates | No M/X report | M candidates | X candidates | Missing or invalid peak |
|---|---:|---:|---:|---:|---:|
| GOES annual, 1975-09-01 to 2016-12-31 |15,098|11,814|6,338|491|37|
| SWPC daily, 2017-01-01 to 2026-12-12 |3,623|2,824|2,056|110|4|

The ledger gives each date's URL, retrieval date, available flag, candidate count, peakMissing count, input size and SHA-256. Annual source hashes repeat on the included dates. The seven **empty files** returned HTTP 200 with zero bytes on 2017-11-22, 2019-07-18, 2019-07-24, 2019-07-26, 2019-07-29, 2019-07-30 and 2019-08-26. Three **unavailable** files returned HTTP 404 on 2025-12-30, 2025-12-31 and 2026-12-12. Retries confirmed these statuses on 2026-12-13 UTC.

- An available annual or daily input with reports = 0 means no M/X entry. The 765 explicit “NO EVENT REPORTS” lists also fall in that category. Instrument uptime and catalog completeness are not established.
- An empty or unavailable file has available = 0 with blank counts. Exclude these dates and dates beyond the coverage span from control pools. For peak-based day labels require both the current and preceding input date, accounting for midnight rollover. Treat either date's missing maxima as ambiguous. Distinguish threshold uncertainty from an absence of reports.
- The earlier station tests used the legacy daily screen. The added reports and grouping thresholds are supplementary exploratory exposures. They require separate prespecified hypotheses and multiple-comparison correction before inferential use.

## Reproduction

After the [base space build](../reports/5-space.md), retain its SPACE_CACHE setting. Run from the observatory directory using the same Python dependencies.

```sh
python scripts/sky_events.py --allow-partial
python -m pytest -q tests/test_sky_events.py
```

The partial flag acknowledges the ten unavailable inputs and leaves their counts blank. Use --offline to replay the stored swpc subdirectory. To refresh a mutable archive use a fresh cache, compare hashes, and run with --update only after review. The separate --allow-partial flag remains necessary if there are gaps.
