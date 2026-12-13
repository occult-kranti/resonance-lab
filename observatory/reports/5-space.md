# Round 5 · Astronomy and space-weather release notes

The [daily context](../data/space.json) spans 34,680 civil dates, 1932-01-01 through 2026-12-12. All counts and estimators use the stated cutoff even if a provider releases later revisions. The [source ledger](2-space-inputs.csv) identifies 58 files totaling 60,128,758 bytes. The [data dictionary and credits](2-space.md) cover units, independent validation, missing codes, attribution and reuse. Keep the [access log](1-space-access.csv), including unsuccessful candidates, separate from the release inputs.

## Event contract

Each [event](../data/astro.json) has a date, name and group. UTC appears only where a time is available. Before 1961 the timestamp is an approximate UT1 proxy. The geocentric ephemeris does not predict local visibility. A source date with multiple labels can contribute to each relevant screen, so totals by label are not disjoint event counts.

| Group | Definition | Entries |
|---|---|---:|
| Moon | Four elongation phases, geocentric distance extrema, supermoon and micromoon labels | 7,540 |
| Planet | 2,731 conjunctions and 1,601 oppositions in apparent longitude, plus 36 alignment group onsets | 4,368 |
| Season | Solar longitude quadrants, Northern Hemisphere names | 379 |
| Eclipse | Greatest eclipse in NASA century tables, 211 solar and 217 lunar | 428 |
| Sun | 1,036 full halo reports, 644 plasma starts near Earth and 431 days with 491 X-class reports | 2,111 |
| Geomagnetic | Daily maximum planetary Kp at least 5 | 5,588 |

The [binary flags](../data/space-flags.csv) use 1 for membership, 0 for no reported membership and empty cells outside known coverage. Geometric event dates are distinct from religious labels. M/X covers the legacy flare span, whereas the Sun group's X label selects only its strongest class. A flux screen uses observed F10.7 ≥150 solar flux units. A disturbance screen uses **daily mean** Dst ≤−50 nT. The annual and monthly coverage of one provider cannot be assumed for another. Treat intermittent catalog silence as uncertain.

## Rebuild from the observatory directory

Tested with CPython 3.12.14. The commands below assume a dedicated Python environment. Use the published phase-checks.csv from the calendar study and the digitized polar.csv for cross-checks. The tests also read the released station contrasts.csv. A context-only build can skip scripts/context_challenge.py and the station test if those station products are unavailable.

```sh
python -m pip install numpy==2.3.5 scipy==1.17.0 pandas==2.2.3 requests==2.34.2 urllib3==2.8.0 skyfield==1.55 jplephem==2.24 sgp4==2.27 statsmodels==0.15.0 pytest==9.2.0
export OPENBLAS_NUM_THREADS=1
export SPACE_CACHE="$PWD/../raw/space"
python scripts/space.py
python scripts/check_space.py
python scripts/space_flags.py
python scripts/context_analysis.py
python scripts/solar_plot.py
python scripts/context_challenge.py
python -m pytest -q tests/test_space_context.py
```

The cache is outside the published product. Missing files are fetched via HTTPS with bounded retries. Use a fresh cache to refresh. A checksum mismatch halts the build. Review mutable data first, then run `python scripts/space.py --update` in a separate copy for a revised snapshot. Rerun every downstream command. Do not overwrite earlier releases. A byte-identical historical rebuild requires the original input bytes because the remote sources can change.

## Interpretation and handoff

- [Solar transport figure](../data/solar-delay.svg) compares matched probabilities of Kp ≥5. The [analysis](3-space.md) separates remote ejections from arrivals. Source credits include GFZ Niemegk under CC BY 4.0, the SOHO/LASCO CDAW catalog and Richardson and Cane [DOI 10.7910/DVN/C2MHTH](https://doi.org/10.7910/DVN/C2MHTH).
- [Vernadsky timing figure](../data/ver-timing.svg) uses the [polar chart deposit](https://doi.org/10.5281/zenodo.5919944) and GFZ Kp. Its [post-selection timing check](4-space.md) gives uncertain changes across the category threshold. The plotted intervals are pointwise. Neither figure shows a causal effect of a calendar date on a station.
- Specialist handoff. Resolve timing conventions at source. Compare every phase day against a second algorithm, inspect midnight boundaries and retain discrepant timestamps. Distinguish flare, ejection, shock, plasma and geomagnetic clocks. Keep the catalog denominator and availability separate. Freeze windows and exclusions before using station outcomes. Revisit image calibration, pre-event values and independent time splits before proposing a mechanism.

## Validation outcome

An isolated rebuild from the 58 cached files reproduced the serialized context products. A new direct check on 2,504 planetary conjunctions and oppositions from 1972 onward then exposed a worst-case angular residual of 31.75 arcseconds with the original daily spline near solar conjunction. Direct bisection of sign-changing intervals reduced the maximum residual to 0.0043 arcsecond. All 20,414 label/date pairs and the binary daily exposure flags were unchanged. This measures numerical agreement with the ephemeris, not physical accuracy. Sub-day double crossings within a single sampling interval can still escape detection. Checks also cover unique labels and timestamps, daily coverage, the 4,698 independent lunar phase dates, two USNO years and four seasonal transitions. Seven offline tests passed.
