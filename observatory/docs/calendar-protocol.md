# Calendar analysis plan, version 1

Filed during discovery, before viewing station outcomes. The previous study's lunar counts are known, so their recalculation is a replication. No symbolic mechanism is assumed. Civil dates, astronomical instants, labels defined by convention, and instrument readings must remain distinguishable.

## Frozen definitions

Use the proleptic Gregorian calendar and UTC days [00:00, next 00:00). Replicate 1961–2025 separately. Extend to the acquisition date and earlier station years when supported, marking partial years. Apply the same filters to targets and controls. Count each label at most once per date and display overlapping labels. All new comparisons are exploratory. Report adjusted results and negative findings under the statistical protocol. Report unsupported tests rather than substitute a different date or resolution.

- Month equals day, pooled and separately by month. Compare to bilateral ±7, ±14, ±21 and ±28 days with both controls inside the study and neither month-equals-day. Keep alternative exclusions in a separate sensitivity check. For lunar outcomes also estimate the unconditional rate over all dates, since four-week matching tracks lunar phase.
- Numeric strings are zero-padded YYYYMMDD. Test palindrome, year with four identical digits, year of form ABAB, and digital root 1 + ((sum of all digits − 1) mod 9), separately for 1 through 9 and pooled for 3, 6 and 9. Fibonacci requires both calendar month and day in {1, 2, 3, 5, 8, 13, 21}. A year-wide feature cannot be estimated with same-year matching. Treat as descriptive unless replicated across many independent years.
- Time windows are one minute starting at HH:MM UTC, pooled equal hours and minutes from 00:00 through 23:23, separately 11:11, 12:12, 22:22 and 03:33. Require native one-minute or finer resolution and sufficient clock accuracy. No rounding hourly data to a selected minute.
- For an astronomical event use its UTC instant and corresponding UTC day. Use geocentric apparent ecliptic longitude of date. Tropical signs are equal 30° sectors from the equinox. Sidereal signs subtract Lahiri ayanamsa, the chosen angular offset. Count crossings in both directions for the Sun and Mercury through Neptune, excluding Earth. Retrograde stations are changes of sign of apparent tropical longitudinal velocity. Record reversals separately from retrograde-state days. Sidereal lunar nakshatras divide the full circle into 27 equal sectors. These are labels for positions and directions, without evidence of electromagnetic coupling.
- For Indian tithi proxies use the Moon minus Sun longitude modulo 360° at 06:00 India Standard Time (00:30 UTC). The tithi is one plus the index of the containing 12° interval, starting at zero. Record Amavasya 30, Purnima 15, Ekadashi 11 and 26. Fixed clock time approximates a morning reading. Actual sunrise, local rules, skipped or repeated tithis and fasting conventions may differ. Keep these separate from exact new and full moons.

## Jurisdiction and overlap

Primary comparison uses the nominal Gregorian date of the local daytime label as a UTC date key. This tests calendar co-labeling only. Do not convert a festival to a UTC instant by appending midnight. For claims concerning timing, require local start/end evidence and a separate actual-overlap analysis. Use adjacent-day shifts to probe date uncertainty, disclose all shifts and correct additional tests. Fixed-season holidays can confound any recurring-date result. For lunar observances check conditioning on phase before any interpretation.

| Calendar | Candidate exposure | Convention and uncertainty |
|---|---|---|
| Christian | Western and Orthodox Easter, Western Good Friday and Pentecost, December 25 | Gregorian computus or Julian paschalion converted to Gregorian. Fixed Christmas covers only December 25 jurisdictions. |
| Jewish | Passover, Rosh Hashanah, Yom Kippur, Hanukkah | Hebrew calendar, first daytime date, begins preceding local sunset. Diaspora and Israel can differ in later days. |
| Islamic | Ramadan and Muharram, Eid al-Fitr, Eid al-Adha | Saudi Umm al-Qura civil conversion. Days begin preceding sunset. Sighting decisions may differ by jurisdiction or date. No universal date assumed for Laylat al-Qadr. |
| Hindu | Maha Shivaratri, Chaitra and Sharad Navaratri starts, Diwali, Holi, Guru Purnima, Makar Sankranti | India calendar tables where covered. Regional variants and festival spans remain uncertain. Add Kumbh Mela only from a dated jurisdictional source. |
| Buddhist and Tibetan traditions | Buddha Purnima, Vesak, Gyalpo Losar | Keep Indian, regional Buddhist and Nepalese calendars distinct. Avoid treating a regional label as universal. |
| Chinese | Lunar New Year, Dongzhi where available | Civil date for East Asian calendar, Hong Kong reference. |
| Other | Additional solstice festivals and esoteric observances | Require dated source and jurisdiction. A physical solstice alone does not document a festival. |

Treat missing table coverage as unknown. Avoid inferring participation, intensity, causation or historical practice from a computed calendar date.
