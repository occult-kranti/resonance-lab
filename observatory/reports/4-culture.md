# Round 4 · Calendar challenge and independent station checks

The changing date patterns have an arithmetic explanation. The station comparisons do not establish a reproducible effect of calendar symbols. The checks below are descriptive, selected after discovery. No additional significance claims come from these checks.

## Change the calendar

Using independent Moshier phase times and iterative digit sums, I changed the civil time zone before assigning dates. Historical IANA time zones include daylight saving changes. Before 1972 the conversion uses UT1 as a UTC proxy. Each row covers 780 repeated dates and 804 new and 804 full moons in 1961–2025.

| Civil zone | Repeated dates with a new / full moon | New moons on roots 2 / 6 |
|---|---:|---:|
| UTC | 29 / 27 | 208 / 2 |
| America/New_York | 26 / 25 | 208 / 3 |
| Europe/Madrid | 29 / 26 | 210 / 2 |
| Asia/Kolkata | 27 / 31 | 211 / 3 |
| Asia/Tomsk | 25 / 31 | 210 / 4 |

Exact repeated-date coincidences range from 51 to 58. The imbalance between roots 2 and 6 persists under those zone changes, but reverses in the earlier 1933–1960 UTC comparison (13 versus 22 among 346 new moons, root 9 most common). Full calendar years 2013–2018 put the largest number of new moons at root 4 (25 of 74). The date convention and era matter. These are overlapping retrospective samples. The earlier lunar dates had already been examined in round 3. [Full tables](../data/calendar-zones.csv) include every root.

## Recompute the station contrasts

I read the [Sierra Nevada hourly series](../data/sierra-hourly.csv), built separate per-day dictionaries of hourly values, checked same-hour neighboring days one at a time and recomputed eligibility with standard-library medians. I derived digital roots by repeated digit addition. I independently enumerated both symmetric date-pair sets and the nearest eligible ±15° lunar-phase matches on either side within 40 days. All 68 checks matched the [main screen](../data/contrasts.csv) in target, eligible and matched counts, and effects to within 1 × 10⁻¹⁰ Hz. These checks reuse the hourly input and daily phase values. They verify the calculations, without adding independent data.

| First mode | Eligible / targets | Weekly, Hz (n) | Nonweekly, Hz (n) | Phase matched, Hz (n) |
|---|---:|---:|---:|---:|
| Repeated dates, NS | 61 / 66 | +0.01572 (59) | +0.01802 (60) | −0.00026 (61) |
| Repeated dates, EW | 59 / 66 | +0.00829 (57) | +0.00388 (58) | +0.00330 (58) |
| Roots 3/6/9, NS | 609 / 664 | +0.00383 (595) | +0.00447 (509) | +0.00255 (605) |
| Roots 3/6/9, EW | 584 / 664 | +0.00002 (560) | +0.00253 (479) | −0.00100 (576) |

NS denotes north–south and EW east–west. Values are differences in daily median frequency relative to matched controls. Sample size n counts matched targets. These may be dependent. The six represented years are below the minimum of ten for the planned uncertainty estimates. The NS repeated-date difference largely disappears under phase matching. Control choice also changes the target subset and sampling season, so this is not proof of a lunar driver. [Every checked numeric contrast](../data/calendar-sierra.csv) is retained.

The smallest nominal p-value in the main numeric screen came from Vernadsky NS root 4 on nonweekly matching. Of 765 dates, 718 had charts, 714 were eligible and 703 matched over 19 years. The difference was +0.00224 Hz (nominal 95% year-block interval +0.00100 to +0.00349). The raw p-value of 0.00441 became 1 under Holm correction and 0.09434 under Benjamini–Hochberg. The phase-matched interval includes zero. A chart-derived difference cannot establish the precision of the original instrument.

## Probe holiday uncertainty

Nominal Gregorian observances can cross other civil-day boundaries. I shifted the label by a day in both directions and retained only repeated dates where all three labels were known. Of 299 such dates for Diwali, two fell one day before, one on and zero one day after the holiday. For Eid al-Fitr the corresponding counts were 2, 4 and 2 of 780. See [all denominators](../data/calendar-shifts.csv). These shifts test sensitivity to the date convention.

A notable nominal association in the full screen involved the 06:00 India time Ekadashi proxy. At Vernadsky NS, 454 target days gave 423 charts, 419 eligible and 414 matched. The weekly contrast was +0.00269 Hz (nominal 95% interval +0.00137 to +0.00402, raw p = 0.001635, Holm 1, Benjamini–Hochberg 0.06704). A lunar angle label cannot distinguish a symbolic observance from a physical phase-related or seasonal process.

For Sierra Nevada, replacing 06:00 by calculated [sunrises](../data/calendar-sunrise.csv) in Delhi, Mumbai or Kolkata changed 2–4 date assignments relative to 131 original targets. Swiss Ephemeris used approximate city coordinates, a sea-level flat horizon, 1,013.25 hPa pressure and 15 °C. This models timing uncertainty only. NS differences stayed near +0.027 Hz. EW estimates changed sign across cities and ranged from −0.00206 to +0.00222 Hz. Testing [all 15 opposite tithi pairs](../data/calendar-tithi.csv) shows adjacent positive bins in NS and a different maximum in EW. No replicated festival-specific effect follows.

Run `python scripts/challenge_calendar.py` after building the calendar, station and contrast inputs. The 68 checks cover 60 digital-root, six repeated-date and two Ekadashi estimates. The round 3 overlap extracts were refreshed after the expanded Vernadsky and Sierra Nevada records arrived.
