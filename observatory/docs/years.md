# Yearly charts and the full timeline

The [annual archive](https://occult-kranti.github.io/resonance-lab/observatory/#years) places every calendar day from 1993 through 2026 on the same time axis. Each PNG covers January through December, including leap days. It is a snapshot of the dated research products available on 13 December 2026. The [live Nagycenk display](https://occult-kranti.github.io/resonance-lab/observatory/#live) is a separate, station-hosted image. The annual charts do not record that feed or imply each station ran all year.

## Reading the tracks

- The top two magnetic spectra for each polar station are north–south (NS) then east–west (EW). Vernadsky in Antarctica has a 0–48 hertz scale. SOUSY in Svalbard has a disputed upper frequency limit, so its vertical scale is relative plot height. The low end of the color scale can dominate an entire SOUSY day.
- The first-mode frequency traces use daily medians of readable hourly plot estimates at the polar sites and accepted hourly fits at Sierra Nevada. Turquoise marks NS and amber marks EW. No line crosses a day with no usable value in that channel. A daily point can include partial coverage. Traces and spectra have separate quality checks.
- Nagycenk vertical electric frequency is available for six days in March 1996 (median by labeled date, sample timing unknown) and eleven days in February 2023 (median of valid half-hourly values). The 1994–2014 profile heatmap displays 24 UT hours in each monthly composite. Its color scale spans 7.7 to 8.1 Hz. Do not infer individual daily observations from it.
- At Nagycenk, the separate 1993–2016 tracks give Pearson correlation r of the mode 1 daily frequency pattern with January and July templates. Blue ticks are source quality flags. Positive values show a closer match in shape, negative values an inverse relationship. This is a derived shape statistic. It has no frequency or amplitude units. Date labels have no verified UTC offset.
- The Hornsund track gives a daily east–west mode 1 peak in picoteslas (pT) from the 11–19 UT study window. The data span August 2024 to July 2025 and include one missing daily peak. The authors flag possible later exclusions.
- Tomsk bars count Internet Archive index entries for the sonogram URL per UTC capture date. A capture can be stale, duplicated or unreadable. The separate 28 March 2026 summary comes from 415 samples in a partial example in an unspecified time zone.
- HeartMath GCI shows exported row coverage between the first and last verified timestamps, 30 December 2018 through 10 December 2026 UTC. Green means 24 rows and amber means zero. Six power fields have unresolved station mapping, so no power values are plotted. For 2021 and 2022 the available annual display covers archive metadata only. Neither a capture count nor an export gap establishes the presence or absence of a physical signal.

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
