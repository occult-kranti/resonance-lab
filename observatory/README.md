# Schumann Resonance Research Observatory

[Open the observatory](https://occult-kranti.github.io/resonance-lab/observatory/) · [Findings](docs/findings.md) · [Source register](data/source-register.csv) · [Round reports](docs/decisions.md) · [Physics](docs/physics.md) · [Exports](docs/statistical-exports.md)

The [Live monitor](https://occult-kranti.github.io/resonance-lab/observatory/#live) displays a station-hosted Nagycenk chart. Fit today fills the chart with the estimated elapsed reporting window. Follow 10× tracks the latest 144 minutes. Full day shows the original. The UTC clock advances each second and the monitor checks the image every ten minutes while visible. Read [the feed notes](docs/live.md) for timing and source limitations. The separate [Event explorer](https://occult-kranti.github.io/resonance-lab/observatory/#events) and the other historical analyses use bundled observations. This noncommercial site needs no credentials or external scripts. From the directory above this one, run `python -m http.server 4191` and open `/observatory/`. The navigation to the parent workbench and Study Atlas requires the full gh-pages site. The main branch keeps the educational simulator separate.

## Yearly archive

[Yearly charts](https://occult-kranti.github.io/resonance-lab/observatory/#years) provides 34 full calendar PNGs from 1993 to 2026. Select a year, enlarge the image, or use **Scroll all PNGs** for a vertical gallery. [Download every year](data/years/schumann-year-charts.zip) with source credits and methods. [Full timeline](https://occult-kranti.github.io/resonance-lab/observatory/#timeline) supports horizontal scroll, mouse dragging, touch, a position slider and zoom from 30 days to all years. A year can be linked directly, for example [2016](https://occult-kranti.github.io/resonance-lab/observatory/#years/2016). Choose a day to inspect spectra, first-mode summaries and missing records.

The display uses 8,676 accepted polar station-days in 2002–2020. Other periods have different products, including Nagycenk pattern correlations and Hornsund peaks. The [station plots](https://occult-kranti.github.io/resonance-lab/observatory/#recent) include Canadian 180-second measurements, two Hylaty dates and linked source charts for 2021–2026. [Compare adjacent years](https://occult-kranti.github.io/resonance-lab/observatory/#year-compare) using matched dates or download the comparison CSV. The current-year page checks Nagycenk and UK listings every ten minutes. A daily GitHub workflow updates the published annual data and ZIP from available station releases. The March 2026 Tomsk sample is partial. The archive does not collect live station images. [Sources, units and limitations](docs/years.md).

Rebuild with DejaVu Sans and DejaVu Sans Mono installed, after producing the reviewed daily inputs. The following checks are offline and use a local HTTP mount for the browser.

```sh
python scripts/year_charts.py
python -m pytest -q tests/test_year_charts.py
python scripts/smoke-years.py URL
```

## Data products

- [Event exploration](docs/events.md) includes a [daily summary](data/event-summary.csv) for every event and series, [hourly contrasts](data/event-hours.csv), [flare timing](docs/flare-timing.md), [lunar robust checks](docs/moon-timing.md), [lunar calendars](docs/lunar-years.md) and [missing readings at other stations’ flags](docs/missing-at-flags.md). The [independent review](docs/event-review.md) compares the daily explorer with the original tests. See [NOAA report coverage](data/sky-coverage.csv) and the [monitor probe ledger](reports/monitor-inputs.json) for additional sources.
- [Daily statistics](data/days.json) and the [complete comparison table](data/contrasts.csv) describe 25 analysis series. Read [the protocol](docs/protocol.md) before interpreting small p-values.
- [Repeated dates with joined context](data/repeated-context.csv.gz) has one row per series, recurring date and year within that series’ calendar span. [Interval context](data/event-context.csv.gz) links 11,993 analysis runs and 6,862 Spanish native runs by ID. A cell’s date labels may occur anywhere on that date. Native links to polar hours count readable slots intersecting nominal date intervals. Avoid double-counting overlapping modes or rows.
- [Source processing](docs/reconstruction.md) explains image estimates, range verification, censoring and incompatible measurement types. The source ledger includes redirects, failed probes and overlapping metadata entries. Its row count is not a count of independent studies.
- [Research library](https://occult-kranti.github.io/resonance-lab/observatory/#library) contains the 16-paper reading list, 30 reports, formula guide, data dictionary and granular CSV/JSON downloads. See [the preceding project inventory](docs/repositories.md).

## Replication

Use a separate working copy. Python 3.12, Tesseract 5 with English, Chromium and Node 24 were used. Some systems need GCC and Python headers to build pyswisseph. A fresh reconstruction needs several GB of disk space, network access and time. Original downloaded files remain in an external cache, outside the public repository. Mutable feeds and Wayback results may change. Preserve their accompanying ledgers and do not ignore checksum failures.

```sh
python -m venv ../sr-env
. ../sr-env/bin/activate
CC=gcc python -m pip install -r requirements.txt
export OPENBLAS_NUM_THREADS=1 OMP_THREAD_LIMIT=1
# Run inside observatory. Existing released tables suffice for offline analysis.
python -m scripts.sr_analysis
python -m scripts.sr_challenge
python -m scripts.verify_overlap
python -m scripts.sr_rankings
python scripts/joins.py
python -m pytest -q tests scripts/test_archives.py
python scripts/test_culture.py
node scripts/test-globe.mjs
node scripts/test-live.mjs
node scripts/audit-stations.mjs
```

For the event extension, the following steps use the released daily inputs and indexed sources. The sky supplement builder in [its guide](docs/sky-events.md) is optional for offline users. Its online rebuild needs the original space cache, including kernels, annual reports and the daily SWPC files.

```sh
python scripts/lunar_years.py
python -m scripts.hourly_profiles
python -m scripts.missing_at_flags
python -m scripts.event_book
node scripts/event-summary.mjs
python -m scripts.event_hours
python scripts/flare_timing.py
python scripts/moon_timing.py
python scripts/catalog.py
python scripts/smoke-events.py URL --network
```

Use the served observatory URL with trailing slash for the browser check. The network option fetches the current station image over verified HTTPS once and tests its display inside Chromium. The script exercises errors and refresh intervals with a controlled test clock. Omit the option for an offline icon fixture.

For raw-to-display reconstruction, use these steps ahead of the offline build.

1. [Native tables](reports/5-physics.md) include primary and alternative Spanish processing. Run `python scripts/granada.py ../raw/director` before `physics_challenge.py`. The catalogue downloads only central-directory ranges. The independent annual archive is optional for verification.
2. Use the following commands for the polar images, additional profiles, waveform check and director’s verification. The review step reads the released contrast table. Rerun it after updating the analysis. Recreate chart offsets from the same sorted ZIP members.

```sh
python scripts/zenodo.py ../raw/director 4276361 7555111 22012064 5919944
python scripts/polar.py ../raw/director/5919944
python scripts/audit-spectra.py ../raw/director/5919944
python scripts/site.py
python scripts/sample.py ../raw/director
python scripts/secondary.py ../raw/director
python scripts/review.py ../raw/director
```

3. Follow [calendar reconstruction](reports/5-culture.md) for culture and flag files, [space-weather reconstruction](reports/5-space.md) for ephemerides and environmental series and [image archive reconstruction](reports/5-archives.md) for private-cache processing. Copy the noncommercial sunspot export from `../raw/space/sunspot-nc.json` to `data/`. Run the offline station pipeline before the calendar challenge and onset diagnostics. Rebuild `python scripts/register.py` and `python scripts/catalog.py` when the ledgers change.
4. Run `python scripts/browser.py URL`, `python scripts/smoke-stats.py URL` and `python scripts/verify-globe-host.py URL` with a served URL ending in `/observatory/`. Check reflow, downloads, chart axes, unsupported dates and calendar/series switching.
5. For the current published host, copy the reviewed observatory directory into the gh-pages worktree. Preserve the root module reference to `./observatory/bridge.js` and the relative route in `data/dashboard-release.json`. Run `python scripts/integrity.py /path/to/pages --update` and then without the flag. The update checks that all existing files outside the overlay match the previous manifest. Do not replace this branch with the simulator build output.

## Rights and credits

Source terms govern reuse. [Station authors and licenses](data/station-sources.json), [Zenodo deposits](data/deposits.json), [Sierra Nevada](data/sierra-source.json), [alternative fits](data/sierra-fit-source.json), [space inputs](reports/2-space-inputs.csv), [calendar sources](docs/calendar-sources.md), [map credit](globe/README.md). Sierra Nevada fitted tables and adapted products credit Jesús Rodríguez-Camacho and Alfonso Salinas Extremera, [78099](https://doi.org/10.30827/digibug.78099) and [78098](https://doi.org/10.30827/digibug.78098), under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Sunspot numbers credit WDC–SILSO, Royal Observatory of Belgium, Brussels, via GFZ under the same noncommercial terms. The archived CC BY-NC-ND file is inventory-only. Tomsk, WERA and HeartMath source media are not republished. Adaptations include time normalization, summaries, quality screens, plotting, controls and joins. No endorsement is implied.

Frontend dependencies are vendored with license notices under vendor. D3 comes from the existing atlas. Other assets are Manrope (Fontsource 5.3.2), IBM Plex Mono (Fontsource 5.3.2), Lucide Static 1.91.0 and Marked 18.4.1. Only local repository-authored Markdown is rendered. The monitor contacts Nagycenk directly only while that view is open. Rights to the displayed chart remain with Széchenyi István Geophysical Observatory. Do not substitute untrusted HTML.
