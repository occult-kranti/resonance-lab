# Schumann Resonance Research Observatory

[Open the observatory](https://occult-kranti.github.io/resonance-lab/observatory/) · [Findings](docs/findings.md) · [Source register](data/source-register.csv) · [Round reports](docs/decisions.md) · [Physics](docs/physics.md) · [Exports](docs/statistical-exports.md)

This static, noncommercial research snapshot uses independent navigation and local assets. All interactive analyses use bundled data. No server credentials, external scripts or live readings are needed. From the directory above this one, run `python -m http.server 4191` and open `/observatory/`. The navigation to the parent workbench and Study Atlas requires the full gh-pages site. The main branch keeps the educational simulator separate.

## Data products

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
node scripts/audit-stations.mjs
```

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

Frontend dependencies are vendored with license notices under vendor. D3 comes from the existing atlas. Other assets are Manrope (Fontsource 5.3.2), IBM Plex Mono (Fontsource 5.3.2), Lucide Static 1.91.0 and Marked 18.4.1. Only local repository-authored Markdown is rendered. Do not substitute untrusted HTML.
