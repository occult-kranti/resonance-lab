## Nordic search-coil archive

The University of Oulu's [Sodankylä Geophysical Observatory](https://www.sgo.fi/Data/Pulsation/pulArchive.php) lists 4,344 daily total-power spectrograms from 1 January 2021 through 12 December 2026 across two stations. [Instrument documentation](https://www.sgo.fi/Data/Pulsation/pulDescr.php) identifies two horizontal magnetic components (X and Y) sampled at 250 Hz. Both station plots cover 0–18 Hz and 00–24 Universal Time (UT). The 250 Hz rate describes the digitizer. Archive plots represent one day each.

| Station | Coordinates | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 through 12 Dec |
|---|---|---:|---:|---:|---:|---:|---:|
| Kilpisjärvi, Finland | 69.05° N, 20.79° E |365|365|365|366|365|346|
| Abisko, Sweden | 68.40° N, 18.90° E |365|365|365|366|365|346|

These counts describe files in 144 monthly directory listings retrieved on 13 December 2026. They cannot establish sensor uptime, absence of interruptions within a day, independent anomalous events, or complete coverage of resonance modes. One JPEG per station per year was retrieved and its station and date header checked. The sampled dates were 2 July in 2021–25 and 12 December in 2026. The index records source URLs, sizes, SHA-256 hashes, retrieval times and status for the listings and samples. Each indexed date resolves via the URL template in the index, with the date written as YYYYMMDD and the station identifier in lowercase.

The plotted frequency range includes the approximate first and second Schumann resonance bands near 8 and 14 Hz. Search coils also detect other natural and technological signals. A narrow feature around 16.7 Hz calls for an interference check. The displayed color scale alone does not establish calibrated amplitude, frequency changes, or resonance disappearance.

[SGO's licence](https://www.sgo.fi/Data/licence.php) requires agreement on publication with the observer and applies the same terms to derived products. This index links to the original daily plots. Neither images nor extracted data are distributed. Keep all local responses outside the public site.

Rebuild with Python 3.11 or later and requests. Supply a private cache directory outside the site and an existing output directory. Add `--refresh` to recheck the archive. A cached run reproduced the original JSON byte for byte.

```sh
python scripts/sgo_index.py ../raw/nordic --out data/sgo-index.json
```

### Additional sources checked

* Nagoya University's [Húsafell, Iceland, induction magnetometer](https://ergsc.isee.nagoya-u.ac.jp/data/ergsc/ground/geomag/isee/induction/hus/) returned valid hourly Common Data Format files for 00 UT on 1 January 2021 and 1 November 2026. The usage terms embedded in the files direct researchers to contact the investigator before publication or presentation and to use exact sensitivity curves above about 1 Hz. These samples were excluded from the public graphics.
* The [2021 Eskdalemuir data record](https://doi.org/10.5285/e1790874-0d26-421f-89cf-8bd0256ecd97) describes an Open Government Licence with a specific attribution. The [British Geological Survey data access service](https://webapps.bgs.ac.uk/services/ngdc/accessions/index.html#item172403) returned a maintenance page with HTTP 500 when checked. This is an access issue and tells us nothing about station uptime.
* [SOUSY, Svalbard, Norway](https://doi.org/10.5281/zenodo.5919944) has a CC BY 4.0 research archive of spectra covering 2013–2020, outside the requested extension.
