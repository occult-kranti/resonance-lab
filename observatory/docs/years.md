# Yearly charts and the full timeline

The [annual archive](https://occult-kranti.github.io/resonance-lab/observatory/#years) places every calendar day from 1993 to the last indexed year on the same time axis. Each PNG covers January through December, including leap days. Each release is a dated snapshot. The current year also displays a [live Nagycenk trace](https://occult-kranti.github.io/resonance-lab/observatory/#live) from the station. The raw sources have different sampling schedules.

## Reading the tracks

- The top two magnetic spectra for each polar station are north–south (NS) then east–west (EW). Vernadsky in Antarctica has a 0–48 hertz scale. SOUSY in Svalbard has a disputed upper frequency limit, so its vertical scale is relative plot height. The low end of the color scale can dominate an entire SOUSY day.
- The first-mode frequency traces use daily medians of readable hourly plot estimates at the polar sites and accepted hourly fits at Sierra Nevada. Turquoise marks NS and amber marks EW. No line crosses a day with no usable value in that channel. A daily point can include partial coverage. Traces and spectra have separate quality checks.
- Nagycenk vertical electric frequency is available for six days in March 1996 (median by labeled date, sample timing unknown) and eleven days in February 2023 (median of valid half-hourly values). The 1994–2014 profile heatmap displays 24 UT hours in each monthly composite. Its color scale spans 7.7 to 8.1 Hz. Do not infer individual daily observations from it.
- At Nagycenk, the separate 1993–2016 tracks give Pearson correlation r of the mode 1 daily frequency pattern with January and July templates. Blue ticks are source quality flags. Positive values show a closer match in shape, negative values an inverse relationship. This is a derived shape statistic. It has no frequency or amplitude units. Date labels have no verified UTC offset.
- The Hornsund track gives a daily east–west mode 1 peak in picoteslas (pT) from the 11–19 UT study window. The data span August 2024 to July 2025 and include one missing daily peak. The authors flag possible later exclusions.
- Tomsk bars count Internet Archive index entries for the sonogram URL per UTC capture date. A capture can be stale, duplicated or unreadable. The separate 28 March 2026 summary comes from 415 samples in a partial example in an unspecified time zone.
- HeartMath GCI shows exported row coverage between the first and last verified timestamps, 30 December 2018 through 10 December 2026 UTC. Green means 24 rows and amber means zero. Six power fields have unresolved station mapping, so no power values are plotted. Neither a capture count nor an export gap establishes the presence or absence of a physical signal.

## Station plots from 2021 onward

The [station plot explorer](https://occult-kranti.github.io/resonance-lab/observatory/#recent) has two paths. Choose a recording for an interactive plot computed here from native records, with a calibrated or instrument-relative scale as indicated. Choose any other calendar date to check the original station listings. Check the printed date and axes on each external chart. The frequency range can contain lightning noise, power lines and instrument artifacts along with possible Schumann bands. A bright region cannot identify a cause.

### Measured samples

- [Fort Churchill](https://occult-kranti.github.io/resonance-lab/observatory/docs/FCHU.md), Canada. The regular sample is the first three minutes starting at midnight UTC on the first day of each month. Some other dates were acquired during source checks. Only the first-of-month dates enter the monthly close-ups. The calendar and the comparison table also include other verified samples, with no interpolation. Each zoomed panel shows 17 overlapping 20-second windows, with invalid windows masked. One sample is 1/480 of one day. The H and D induction coils are separate. No monthly, daily or annual exposure can be inferred from one panel.
- The time-averaged columns use median Welch power spectral density for each 0.25 Hz band from 0 to 30 Hz. Blue to cream spans −25 to 0 dB relative to 1 pT²/Hz. A decibel (dB) here is ten times the base-ten logarithm of a power ratio. A picotesla (pT) is 10⁻¹² tesla. Color limits affect display only. A hatch marks no usable sample. [Acquisition register](https://occult-kranti.github.io/resonance-lab/observatory/data/recent/fchu-index.json) records original and processed hashes for accepted files. [Unsuccessful acquisitions](https://occult-kranti.github.io/resonance-lab/observatory/data/recent/unavailable.json) are recorded separately. The first-of-month attempt for 1 October 2022 received HTTP 403. Public access to that file was unsuccessful. A request failure cannot measure an instrument outage. Days outside the sample set have unknown status.
- [Hylaty](https://occult-kranti.github.io/resonance-lab/observatory/docs/hylaty.md), Poland. The 15 January 2022 reconstruction takes the first 20 seconds every ten minutes, about 48 minutes in total. September 1, 2023 uses all 288 consecutive five-minute records. In both plots 144 columns span a calendar day and 80 rows span 0–40 Hz in half-hertz bands. Each has a fixed 4–23 dB display range relative to 1 instrument count²/Hz. The station time convention and 18-bit format are inferred. Never compare count power with calibrated magnetic field power. See the [manifest](https://occult-kranti.github.io/resonance-lab/observatory/data/recent/hylaty-sources.json).
- [Hylaty 2022](https://doi.org/10.57903/UJ/NSRSLE) by Jerzy Kubisz and [Hylaty 2023](https://doi.org/10.57903/UJ/LOGPP8) by Jerzy Kubisz and Janusz Młynarczyk are CC0 1.0. Independent checks of 1,920 spectral cells matched the published rounding precision. The [CARISMA data requirements](https://www.carisma.ca/datause) encourage public value-added products with credit. The authors thank I.R. Mann, D.K. Milling and the rest of the CARISMA team for data. CARISMA is operated by the University of Alberta, funded by the Canadian Space Agency. [Mann et al. (2008)](https://doi.org/10.1007/s11214-008-9457-6).
- These samples are a new, sparse product. They do not expand the eligibility windows of the earlier event studies or provide full-day anomaly counts.

### Dated original plots

The four inventory rows on the annual graph are blue where the provider lists a plot. A dark cell marks no entry within the indexed interval. Hatching covers dates outside the retrieved index. All counts here refer to the initial release checked on 13 December 2026 and cover 1 January 2021 through 12 December 2026. These providers retain their images. Follow the source links for viewing and check terms with the owner before publication.

| Observatory | Dates listed | What the link opens |
|---|---:|---|
| [Eskdalemuir, UK](https://geomag.bgs.ac.uk/research/inductioncoils.html) | 1,397 | North and East plots from the British Geological Survey (BGS), time in UT vertically, frequency from 0 to 50 Hz horizontally. Equipment changed in August 2024. |
| [Kilpisjärvi, Finland](https://www.sgo.fi/Data/Pulsation/pulArchive.php) | 2,172 | 0–18 Hz total power plot, 00–24 UT. |
| [Abisko, Sweden](https://www.sgo.fi/Data/Pulsation/pulArchive.php) | 2,172 | 0–18 Hz total power plot, 00–24 UT. |
| [Athabasca, Canada](https://stdb2.isee.nagoya-u.ac.jp/magne/induction/index.html) | 2,037 | ISEE at Nagoya University, induction-coil observations, up to 32 Hz. |

An [Eskdalemuir example on 1 June 2023](https://gifs-api.bgs.ac.uk/plots/induction-coil-spectrograms/North?date=2023-06-01) was listed and returned an image, yet its plot area was uniformly blue when checked. A [Canadian sample](https://occult-kranti.github.io/resonance-lab/observatory/#recent/2023-06-01) exists for the opening three minutes of that date. This says nothing about why the British plot was blank.

We acknowledge the use of induction coil data from Eskdalemuir Observatory, supplied by the British Geological Survey. ©NERC 2026. [BGS checks](https://occult-kranti.github.io/resonance-lab/observatory/data/recent/bgs-proof.json) include the two-channel index, successful examples and absent responses. [SGO documentation](https://occult-kranti.github.io/resonance-lab/observatory/docs/sgo-sources.md) and the [directory ledger](https://occult-kranti.github.io/resonance-lab/observatory/data/recent/sgo-index.json) describe 144 monthly directories and 12 inspected plots. See the [SGO licence](https://www.sgo.fi/Data/licence.php).

The [ISEE station calendars](https://occult-kranti.github.io/resonance-lab/observatory/data/recent/isee-index.json) include 21,350 dated station entries, including Athabasca. The network overview is separate. Other instruments may have different passbands. [Six Athabasca checks](https://occult-kranti.github.io/resonance-lab/observatory/data/recent/ath-samples.json) identify original image hashes. The [Tomsk reference register](https://occult-kranti.github.io/resonance-lab/observatory/data/recent/tomsk-confirmed.json) records printed dates for dated mirrors, public posts and mutable operator links. A post date can differ from the printed date. Some images are cropped or incomplete. No continuous Tomsk archive is inferred.

## Comparing successive years

[Compare years](https://occult-kranti.github.io/resonance-lab/observatory/#year-compare) pairs the same month and day across consecutive years and omits February 29 from both sides for matching. The later year stops at the last published date. Original year PNGs retain every calendar day. The two adjacent rows share a month axis. The separate first-of-month panels each magnify only three minutes of data. Explore either channel or export both calendar strips, a sheet of sample close-ups or the CSV of all pairs.

For each signal, use only finite values for the same site, channel and measure on both dates. Compute the two medians and the median of later minus earlier readings on that matched subset. For Fort Churchill, first average the eight quarter-hertz power density bins from 7 up to 9 Hz in linear units and convert back to dB. This is band power density, independent of first-mode fitted frequency. Exclude flagged Nagycenk pattern dates. Do not use monthly composites as daily readings. No matched values means no change estimate. For archive availability the denominator is dates with known status on both sides and change is reported in percentage points. An unrequested sample remains unknown. Sparse and dependent data, receiver changes, seasonal effects and shifting coverage preclude treating these descriptive changes as a significance test or an annual trend.

### Initial Fort Churchill results

For the monthly sample through 12 December 2026, 71 of the 72 target dates returned recordings. The paired differences below use the first three minutes of matching first-of-month dates. Other acquisitions did not have a corresponding month-day in an adjacent year. Every number is a descriptive median change in the 7–9 Hz band. The original spectrum and a different implementation of the linear-power calculation were checked independently. There is no independent station replication of these differences.

| Years | Paired dates | H change (dB) | D change (dB) |
|---|---:|---:|---:|
| 2021 → 2022 | 11 | +0.674 | −0.261 |
| 2022 → 2023 | 11 | +0.516 | +1.286 |
| 2023 → 2024 | 12 | −0.152 | +0.831 |
| 2024 → 2025 | 12 | −0.497 | −0.469 |
| 2025 → 2026 | 12 | +0.106 | −0.593 |

The two coils changed in opposite directions in three comparisons. This variation could reflect source direction, local conditions or instrument response. The three-minute windows cover too little of each year to support a claim about the annual resonance level. No significance test was run on these descriptive contrasts.

## Updating the archive

The archive checks each new set of daily values against its SHA-256 hash in browsers with Web Crypto. The current-year page requests a station-hosted Nagycenk image and a BGS listing on entry and about every ten minutes while visible and online. It fits the north–south trace to the elapsed reporting window. Check the printed date because processing may lag. A failed request retains the last loaded image. A newly listed UK date can update the UK row of the current single-year PNG immediately in the browser. No station-hosted image is copied into the downloadable archive. The browser also checks for new published versions of the annual graphs.

The [daily update job](https://github.com/occult-kranti/resonance-lab/actions/workflows/schumann-annual.yml) is scheduled for 08:27 UTC. It checks BGS, SGO and ISEE and looks for new Fort Churchill records for the last four completed dates. One validated 180-second sample can be added for each new day. Publication dates can lag and individual services can be offline. The job rebuilds affected charts, comparisons' source data and the ZIP, checks the products and verifies the Pages manifest. GitHub scheduling and the upstream stations determine when a new file appears.

From the observatory directory, run `python scripts/refresh_year.py /path/to/private-cache` to perform an incremental data update, or `python scripts/year_charts.py` to reproduce every annual chart offline. Source-specific directions appear in the linked methods. The public data use SHA-256 checksums. No full native station files or third-party chart images are included.

## Processing and bounds

Each UTC polar day uses the same accepted dates and preserved offsets as the daily spectrogram explorer, after spectrum exclusions. Every displayed three-hour column in the PNG holds 60 vertical cells. For each cell, average the nonzero palette indices of the 18 underlying ten-minute image bins and round to the nearest index. Zero indicates no recognized color and is kept when all inputs are zero. The source charts have different logarithmic scales. A color is an ordinal display value. Do not convert it to physical field amplitude or compare it quantitatively across dates. The frequency trace can survive even if an image is excluded.

Hatching indicates an unavailable or excluded product. A gap does not establish a station outage. Unknowns outside the study windows, including future dates in 2026, stay outside the observations. Public capture counts and date labels are separate from signal data. The continuous timeline uses smaller, color-reduced previews of the same tracks. Use the full PNG or a daily chart for detail.

## Sources and adaptations

These plots adapt station products by filtering, time alignment, averaging, recoloring and plotting. Original publications and permissions remain with the named authors. Source terms apply to each component. No endorsement is implied.

- Koloskov, Nickolaenko, Yampolsky and Budanov, Vernadsky and SOUSY, [Zenodo 5919944](https://doi.org/10.5281/zenodo.5919944), CC BY 4.0.
- Sátori, Bozóki and Prácser, Nagycenk frequencies, [Zenodo 13220677](https://doi.org/10.5281/zenodo.13220677), CC BY 4.0.
- Tacza, Bozóki, Sátori and Bór, Nagycenk daily correlations, [Zenodo 19386232](https://doi.org/10.5281/zenodo.19386232), CC BY 4.0.
- Németh et al., Hornsund, [Zenodo 20330408](https://doi.org/10.5281/zenodo.20330408), CC BY 4.0.
- Jesús Rodríguez-Camacho and Alfonso Salinas Extremera, Sierra Nevada, [Digibug 78099](https://doi.org/10.30827/digibug.78099), CC BY-NC 4.0. The Spanish tracks in 2013–2018 are for noncommercial use.
- [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) and [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) licenses. Follow the authors' attribution and reuse terms.
- [Tomsk capture inventory](https://occult-kranti.github.io/resonance-lab/observatory/data/tomsk-index.csv), [operator example](https://sos70.ru/?page_id=1079) and [GCI missing intervals](https://occult-kranti.github.io/resonance-lab/observatory/data/gci-gaps.csv). The annual sheets include metadata counts and a summary only. The source media and feed values are excluded.

For full file provenance see the [source register](https://occult-kranti.github.io/resonance-lab/observatory/data/source-register.csv). Use the [annual index](https://occult-kranti.github.io/resonance-lab/observatory/data/years/index.json) for PNG SHA-256 hashes. Each mask has one character per calendar day, with 1 marking an accepted polar spectrogram. Build offline with Python, NumPy, Pillow and the DejaVu Sans and Mono fonts using `python scripts/year_charts.py` from the observatory directory.
