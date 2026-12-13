# Round 3 · Why the date itself can predict lunar phase

![Ephemeris counts against a fixed lunar clock, by digital root](../docs/calendar-alias.svg)

The digital root of a date is surprisingly informative about lunar phase **within a particular era**. Among 804 new moons in 1961–2025, 208 occurred on dates with root 2 and just two on root 6. Among 804 full moons the same roots gave 6 and 201. But the most frequent root for a new moon changed from 9 in 1932–1960 to 1 in 1961–1992 and 2 in 1993–2025. Each interval was chosen for a descriptive check after seeing the pooled pattern. In the predeclared pooled 3/6/9 category, 533 of 7,914 dates had a new or full moon (6.74%). Across all dates it was 1,608 of 23,741 (6.77%).

## A calendar-only explanation

As a post hoc diagnostic, start a clock on 6 January 2000 at 18:14 UTC, a rounded Moshier new moon. Advance by a constant 29.5305888531 days per cycle and place full moons half a cycle later. Use the same rule backwards. This clock yields **212 versus 2** new moons on roots 2 and 6 and **5 versus 194** full moons. It has no instrument, seasonal, geomagnetic, astrological or behavioral inputs. [Counts for every root and era](../data/calendar-root-alias.csv) show how closely date arithmetic reproduces the concentration. No fitting to station outcomes was done.

To see the source of the drift, use [NASA's calendar constants](https://eclipse.gsfc.nasa.gov/SEhelp/calendars.html). Let Y be years and M months since a reference January, with M reset to zero each January, and D the day number within a month. The encoded date modulo 9 has the residue of Y + M + D plus a fixed offset because 10 has residue 1. Write elapsed days approximately as A × Y + B × M + D, where A is 365.2425 days and B is A/12. At a fixed phase the elapsed days equal a constant plus an integer number of mean lunations L = 29.5305888531 days. Subtracting 27 times this integer preserves the residue. The year coefficient then becomes 1 − 27A/L, within 0.0565 of a multiple of nine. Likewise 1 − 27B/L leaves about 0.1714, and 1 − 27/L about 0.0857. Thus changing years advances the preferred root only slowly. The half-cycle offset shifts it by 4.5 modulo nine. Unequal calendar months, leap years, fractional days and real lunar motion broaden the peaks. This heuristic explains the structure. The plotted calculation uses actual Gregorian dates.

## Repeated dates and exposure support

| Calendar diagnostic | 1961–2025 | 1932–12 Dec 2026 |
|---|---:|---:|
| All repeated dates | 780 | 1,140 |
| New / full moons | 29 / 27 | 44 / 40 |
| At least one cultural, tithi, ingress or station label | 378 | 563 |
| Mercury retrograde at UTC noon | 149 | 219 |
| Fibonacci dates | 2,275 | 3,325 |
| Palindromes | 5 | 5 |

Mercury was retrograde at noon on 149/780 repeated dates (19.10%) versus 4,555/23,741 all dates (19.19%). Coverage varies by tradition. For example, one repeated date matched the India Diwali table among 300 covered targets. The other 480 were unclassified. Ramadan overlapped 64/780 dates. It spans a month and cannot be compared directly with one-day events. The same opportunity imbalance applies to apparent retrograde intervals and transition instants.

Both the five YYYYMMDD palindromes and the single ABAB year (2020) give weak historical contrasts. The four-identical-digit year definition has zero support. After the round 4 archive refresh, of 780 repeated dates, source rows appeared on 73 at SOU, 216 at VER, 66 at SN, 12 at HRN and none in the short NCK frequency window. The initial round 3 snapshot had 35 dates at VER and predated the SN series. The separate NCK daily variation product lists 281. Counts here include any listed date even if values are missing. They are upper bounds before data quality, eligibility and paired-control checks. Archive periods overlap and cannot be added.

At ±14 days, 1,014/1,558 comparisons fell within 15° of opposite lunar phase. At ±28 days the mean angular separation was just 18.68°. Both can distort a pooled new-or-full comparison. Use the preregistered nonweekly sensitivity, and phase matching for numeric station contrasts. Do not adjust away the defining phase of a lunar exposure.

## Clock-time support

The HRN daily peak timestamps lie on a 12-minute grid. Two of the 364 listed maxima landed at 12:12 UTC. Only 00:00 and 12:12 lie on that grid among equal hour/minute candidates. The reported maxima fall in a daytime window, leaving just 12:12 among those possibilities. The values 11:11, 22:22 and 03:33 cannot appear. A timestamp identifying a daily maximum does not supply the full series or the ±7 and ±14 minute controls. Hourly charts, ten-minute and half-hour estimates and daily summaries also fail the one-minute rule. The pair of Granada sample files used for a spectral demonstration cannot support a historical matched-clock test. All predefined clock tests remain unsupported in these series.

These are descriptive calendar counts with no inferential screening, p-values or calibrated physical effects. The separate statistical workflow handles outcome eligibility and multiple testing. Future replication should hold out both periods and stations and check numerical exposures against their actual lunar phase distributions.

## Reproduce

After generating the cultural, space and station inputs, run `python scripts/calendar_overlap.py` then `python scripts/calendar_figure.py`. The inputs include only dates and timestamp fields from station products. Results include [every repeated date](../data/calendar-repeated.csv), [numeric coverage](../data/calendar-numerics.csv), [all 53 event flags by date category](../data/calendar-coincidences.csv) and [lag diagnostics](../data/calendar-alias.csv). A missing date in a station series is outside this comparison.
