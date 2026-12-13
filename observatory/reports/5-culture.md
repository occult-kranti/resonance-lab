# Round 5 · Calendar release and reproducibility

## Station clock correction

The [Sierra Nevada deposit](https://doi.org/10.30827/digibug.78099) by Jesús Rodríguez-Camacho and Alfonso Salinas Extremera uses interval midpoints rounded to a ten-minute UTC grid according to [the thesis](https://digibug.ugr.es/handle/10481/80703?show=full), §6.1. The ten-minute marks within each hour retain their date and hour labels. Half-open gaps count absent labels. Timing and physical duration of any actual instrument interruption remain uncertain. The archive carries a separate quality caution after February 2017. License [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).

I independently rebuilt all 47,856 hourly medians or missing entries in each first-mode component from 287,136 rows per component. Every value and absence agreed with the published analysis file. A valid hour requires three of six marks. As a post hoc sensitivity to uncertain midnight boundaries, I removed each nominal 00:00 mark and retained the three-value threshold. This changed 974 north–south and 1,235 east–west hourly results, including four and eleven newly unsupported hours. I recomputed baseline eligibility and weekly contrasts from these altered series.

| Repeated date first-mode contrast | Original Hz | Without midnight Hz | Matched targets in both |
|---|---:|---:|---:|
| North–south | +0.01572 | +0.01517 | 59 |
| East–west | +0.00829 | +0.00821 | 57 |

The [midnight sensitivity](../data/calendar-midnight.csv) also includes pooled digital roots 3, 6 and 9. These six calendar years support descriptive contrasts only. Their small changes under this particular omission do not establish that the repeated dates have a special effect. The [lunar-phase control](4-culture.md) changed the estimate more.

## Rebuild from the observatory root

The calendar component ran under Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0, python-dateutil 4.0.0, holidays 0.110, convertdate 2.5.1, hijridate 2.6.0 and pyswisseph 2.10.3.2. The Linux system IANA time zone database was 2026b with tzdata 2026.6 also installed. To build pyswisseph from source on this Linux instance I used GCC, as described in the [source key](../docs/calendar-sources.md). The [source ledger](culture-sources.csv) records 45 retrievals including rejected candidates and access failures.

First regenerate the exposures. The historical cutoffs are fixed so the release can be rebuilt after the calendar advances.

```sh
python scripts/culture.py
python scripts/culture_flags.py
```

Use the released station and space tables, or rebuild them and run the main statistical pipeline before the following commands. The inputs are astro.json, space.json, polar.csv, nck.csv, nck-dpfv.csv, hrn.csv, sierra.csv.gz, sierra-hourly.csv and contrasts.csv in the data directory. These commands rewrite the derived calendar tables and figure.

```sh
python scripts/calendar_overlap.py
python scripts/calendar_figure.py
python scripts/challenge_calendar.py
python scripts/calendar_midnight.py
python scripts/test_culture.py
```

The isolated rebuild reproduced five core calendar files, eleven derived CSV files and the [calendar figure](../docs/calendar-alias.svg) byte for byte. Eight test groups passed. Independent calculations matched 68 Sierra Nevada contrasts from the analysis pipeline, including sample counts and effects within 10⁻¹⁰ Hz. This tolerance checks numerical agreement. Physical measurement uncertainty is much larger. The [reusable specialist instructions](../skills/calendar-confounds/SKILL.md) include regression cases and criteria for extending the study.

## Boundaries of the evidence

Only the documented regional calendars and computed proxies are represented. The unavailable primary pages remain unverified. Observed local moon sightings, individual participation and esoteric observances without adequate dated sources cannot be inferred. The [era and time-zone checks](4-culture.md) show why a lunar coincidence on a particular civil date may depend on convention. No adjusted numeric, cultural or astrological comparison in the station screen crossed the 0.05 threshold.
