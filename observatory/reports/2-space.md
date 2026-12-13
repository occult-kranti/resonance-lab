# Round 2 · Calibrating calendar and space-weather context

The build joins 34,680 complete civil dates from 1932-01-01 through 2026-12-12. The 20,414 event labels include calculated sky positions, catalog entries and classifications. They are **context**, independent of the station instruments. No calendar or space-weather row establishes that an ELF station recorded anything.

## Reproduce the snapshot

Use Python 3.12 with NumPy, SciPy, Requests and Skyfield 1.55. Run `OPENBLAS_NUM_THREADS=1 python scripts/space.py` followed by `python scripts/check_space.py` from the observatory directory. The check also reads agent 5's independent `data/phase-checks.csv`. Set `SPACE_CACHE` to a private external directory to override the default ../raw/space. [Input ledger](2-space-inputs.csv) gives 58 source files, original URLs, dates, byte counts and hashes. See [initial access failures and alternatives](1-space-access.csv). A changed file interrupts the build. Compare the versions before using `--update` to accept a revised ledger. The source archives can change retrospectively. To refresh, point to a fresh cache and review those changes. The optional `--cached-sky` reuses local sky calculations only when their source and code are unchanged.

## Daily values and coverage

The keys in `data/space.json` are fields (ordered columns) and days (ISO date → array). Missing data are null. Kp slots in `data/kp3.json` are the eight successive three-hour intervals starting at 00 UTC.

| Fields | Definition | Non-null dates |
| --- | --- | ---: |
| angle, moonKm, sunAU | Apparent Moon minus Sun ecliptic longitude modulo 360° and geometric Earth-center distances in km and astronomical units, sampled at noon | 34,680 |
| kp, ap | Maximum three-hour planetary Kp and **daily Ap** index, both dimensionless | 34,680 |
| f107 | Observed 10.7 cm radio flux, local noon, 1 solar flux unit = 10⁻²² W m⁻² Hz⁻¹ | 28,502 |
| definitive | GFZ status, 0 preliminary, 1 Kp final only, 2 Kp and sunspot numbers final | 34,680 |
| dst | Daily disturbance storm time index, nT | 23,340 |
| wind | Daily solar wind speed, km/s | 20,412 |
| imf, bz | Daily interplanetary field magnitude and signed geocentric solar magnetospheric northward component, nT | 20,370 |
| imfHours, windHours | Hours contributing to each OMNI daily average, including zero | 23,357 |
| cme | SOHO/LASCO coronal mass ejection reports, including poor events | 11,191 |
| icme | Richardson/Cane interplanetary CME plasma/field starts near Earth | 10,996 |
| flaresMX | GOES M- and X-class soft X-ray flare reports by file date, September 1975 through 2016 | 15,098 |

GFZ −1 and OMNI field-specific fill codes map to null. OMNI averages can be based on one hour. Restrict coverage explicitly in analyses. The three catalog counts total 43,559, 644 and 6,833 reports. Zero means no entry within the archive span. Instrument and catalog gaps can hide events. NOAA's corrected 2015 file adds 13 M/X records over its earlier release. A LASCO halo means apparent encirclement of the Sun, which can include ejections traveling away from Earth. The ICME clock measures plasma arrival, separate from the remote observation and any preceding shock. Kp ≥5 in at least one slot defines the storm-day flag. A solar flare and a geomagnetic storm have different origins and time scales.

## Ephemeris and validation

- `data/astro.json` groups events by date. JPL DE440s and Skyfield locate 0°, 90°, 180° and 270° apparent longitude differences and seasonal solar longitude crossings. Distances use simultaneous geometric positions. Sign-changing radial velocities yield lunar perigee and apogee by bisection. Supermoon and micromoon are descriptive full-moon labels below 360,000 km and above 405,000 km respectively.
- Geocentric planetary barycenter conjunctions and oppositions are sign changes of the sine of the relative apparent longitude. Daily samples bracket crossings, then direct bisection refines the time. Very close double crossings can be missed. Alignment marks the first noon with a particular maximal group of at least four planets from Mercury through Neptune excluding Earth in a 10° longitude arc. Apparent conjunction does not imply a close physical encounter. Season names use Northern Hemisphere terminology. Eclipse times are greatest eclipse globally, with no local visibility test.
- Before 1961 the Z field is a retrospective **UT1** calendar proxy. From 1961 to 1971 the [USNO TAI minus UTC table](https://maia.usno.navy.mil/ser7/tai-utc.dat) supplies drift corrections. Skyfield handles subsequent leap seconds. Treat sub-second digits as numerical output. An initial pass using extrapolated modern offsets disagreed with the independent calendar on one pre-1961 civil day. Historical correction resolved that discrepancy.
- All 4,698 independent Swiss Ephemeris phase labels and days agree. Median absolute difference was 1.0345 seconds and maximum 5.069 seconds. USNO minute-resolution comparisons had maxima of 31.74 s for 50 phases in 1984, 39.705 s for 50 phases in 2024 and 34.202 s for four 2024 seasonal crossings. The maximum exceeds ideal rounding alone, so retain second-scale model uncertainty. 1984-10-09T23:58:09.538Z remained outside 10/10.
- NOAA GOES-16 Geostationary Lightning Mapper provided a 20-second Western Hemisphere sample at 2024-01-01T00:00Z. Reading `flash_quality_flag` with h5py returned 144 records with flag 0 and one each with 3 and 5. Excluded from inference because global lightning and continuous coverage are unavailable.

## Credits and reuse

- Geomagnetic Observatory Niemegk, GFZ [Kp dataset](https://doi.org/10.5880/Kp.0001) and observed flux from Dominion Radio Astrophysical Observatory / Natural Resources Canada. Daily summaries and three-hour series adapted under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). WDC-SILSO, Royal Observatory of Belgium, Brussels sunspot numbers are CC BY-NC 4.0. Daily numbers and cycle assignments by month of minimum stay in the external cache as sunspot-nc.json.
- NASA SPDF OMNI2 and participating missions, with Dst from WDC for Geomagnetism, Kyoto. NOAA NCEI GOES reports and NOAA GOES-16 GLM. SOHO is a project of international cooperation between ESA and NASA. The CDAW CME catalog is generated and maintained at the CDAW Data Center by NASA and The Catholic University of America in cooperation with the Naval Research Laboratory. [Richardson and Cane ICME catalog](https://doi.org/10.7910/DVN/C2MHTH), Harvard Dataverse lists CC0 1.0.
- JPL planetary ephemeris and US Naval Observatory services. Eclipse Predictions by Fred Espenak and Jean Meeus (NASA's GSFC). Published values are derived context and factual summaries. Except where stated above a separate redistribution license was not verified. Original kernels, images and full provider files remain outside the site. Preserve attribution and review provider terms before republishing or commercial use.
