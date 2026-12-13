# Lunar years and festival dates

The [daily calendar](../data/lunar-years.csv) has one row for every UTC date from 1 January 1932 through 12 December 2026, all 34,680 days. Each row joins by **the same printed Gregorian date**. A festival label describes the local civil date. Its observance can span portions of two UTC days.

| Calendar | Year convention | First day in file | Last day in file |
|---|---|---|---|
| Chinese lunisolar | Gregorian year in which month 1 begins | 1931, month 11, day 24 | 2026, month 11, day 4 |
| Saudi lunar Hijri | Anno Hegirae (AH), beginning 1 Muharram | 1350 AH, month 8, day 22 | 1448 AH, month 7, day 3 |

There are 96 Chinese year labels and 99 Hijri year labels. Both end years in each series are partial. The file covers 94 complete Chinese years and 97 complete Hijri years. Unsupported fields are blank. Every day here is covered.

## Reading a row

- **Chinese calendar.** The [Chinese agricultural calendar](https://www.hko.gov.hk/en/gts/time/lunarcal.htm) uses months beginning on the UTC+08:00 day of geocentric conjunction. Month 11 contains the December solstice. When two such month starts are 13 lunations apart, the first intervening month without a [major solar term](https://www.hko.gov.hk/en/gts/time/24solarterms.htm) repeats its preceding number. Use the year, month, day and leap flag together. The flag is 1 for a leap month and 0 otherwise. For example, 22 March 2023 began leap month 2. The release contains 35 leap months. Solar terms occur at multiples of 30° in apparent solar longitude. Swiss Ephemeris uses Moshier positions, with UT1 approximating civil time before 1972.
- **Islamic calendar.** [HijriDate 2.6.0](https://hijridate.readthedocs.io/en/stable/background.html) supplies the Saudi Umm al-Qura civil dates. Local moon sighting, religious rulings and sunset starts may yield other dates. The table gives 11 July through 7 August 1945 as Sha'ban 1364, an unusual 28 days. We preserve that historical table entry. It makes no claim about the physical length of a lunar cycle.

## Festival coverage

The [original calendar](../data/culture.json) includes Chinese New Year, Dongzhi, all dates of Ramadan and Muharram, both Eid dates and [other traditions](calendar-sources.md). The Bangladesh Laylat al-Qadr holiday follows a separate local source. The [supplement](../data/lunar-holidays.json) adds 576 estimated nominal dates. These descriptive labels were added after the original statistical screen.

| Source key | Rule, month/day | Occurrences per label |
|---|---|---:|
| chinese-rule | [Lantern Festival](https://www.britannica.com/topic/Lantern-Festival) 1/15, [Dragon Boat Festival](https://www.britannica.com/topic/Dragon-Boat-Festival) 5/5, [Mid-Autumn Festival](https://www.chinahighlights.com/festivals/mid-autumn-festival.htm) 8/15, [Double Ninth Festival](https://www.timeanddate.com/holidays/china/double-ninth-festival) 9/9. Use regular months only. | 95 |
| umm-rule | [Ashura](https://www.britannica.com/topic/Ashura-Islamic-holy-day) 1/10 and [Day of Arafah](https://www.timeanddate.com/holidays/saudi-arabia/arafat-day) 12/9. | 98 |

The dates indicate calendar conventions. They cannot verify historical participation, closure dates or physical effects. A Chinese month start or a Hijri observance need not coincide with a UTC new moon. Do not use either calendar to reconstruct events from other traditions.

## Verification and rebuild

On 13 December 2026 UTC the calculated Chinese entries agreed on every date with the [Hong Kong Observatory tables](https://www.hko.gov.hk/en/gts/time/conversion.htm). The Saudi entries agreed with [R. van Gent's Utrecht table](https://webspace.science.uu.nl/~gent0113/islam/ummalqura_converter.htm) on all 32,781 overlapping dates beginning 14 March 1937. The earlier 1,899 Saudi dates rely on HijriDate alone. These comparisons check published calendar conventions. Source datasets can share underlying records.

Run the first two commands from the observatory directory with the [pinned dependencies](../requirements.txt). The optional third command reads the public reference tables online.

```sh
python scripts/lunar_years.py
python -m pytest -q tests/test_lunar_years.py
python scripts/lunar_years.py --audit-hko --audit-umm
```

| Reference read in memory | Bytes | SHA-256 |
|---|---:|---|
| [Hong Kong Observatory annual text](https://www.hko.gov.hk/en/gts/time/calendar/text/files/T1932e.txt), concatenated in order 1932–2026 | 2,530,848 | `8bdf36b3707f08653b34cd0d8c4cf3937b79943ee8711259020cc74d4672588b` |
| [Utrecht month tables](https://webspace.science.uu.nl/~gent0113/islam/addfiles/islamcalendar_dat.js) | 66,054 | `71df3b398311f0a91f7046b76c03bdcedc1f1a5b58a745695a4d187c1c81f8b1` |

The verification reads numerical data only. Upstream texts and scripts remain with their publishers. [HijriDate license](calendar-licenses/hijridate/LICENSE).
