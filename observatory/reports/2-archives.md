# Round 2 · Historical reconstruction and validation

**Evidence linked at file level** in [the register](../data/archive-discovery.json), [measurement metadata](../data/archive-methods.json), [image and acquisition checks](../data/archive-checks.json) and [the daily capture index](../data/tomsk-index.csv). Caches remain outside the public site. An archive timestamp describes retrieval by the archive. It may differ from the timestamp printed in a chart.

## Accepted material and exclusions

* **Tomsk, Russia.** The [published AFQ example](https://sos70.ru/images/20260328.afq) passed checksum, schema, positivity, finite value, frequency ordering and exact three-minute spacing checks. There are 415 time labels and 4,980 parameter fields. [Instrument documentation](https://sos70.ru/?page_id=43) describes spectral estimates every three minutes, 480 per day. The final 65 slots lie outside the example. No internal gap. The published file header has no UTC offset. The [2023 archive](https://web.archive.org/web/20231215181704id_/http://sosrff.tsu.ru/?page_id=7) says UTC+7 for charts. Applying this to the 2026 table would need verification.
* **Tomsk image checks.** 1,858 index entries span four chart types, sampled at most once per UTC capture day per type. Two replay downloads from discovery plus two successful batch downloads gave three distinct historical JPEGs, alongside the current SOS70 and stale TSU sonograms. The first batch stopped on HTTP 429. A slower pass after a pause recovered the 2013 frame and stopped on another 429. No further replay attempted. The 2012 capture was byte-identical across calls. A December 2023 archive replay actually shows 18–20 June 2023, with a near-black panel. Manual inspection of the middle date contradicted the OCR value 13 June. Axis checks excluded this chart from timestamp extraction. No confirmed station downtime from any image.
* **Hylaty, Poland.** [Two concurrent five-minute files](https://www.oa.uj.edu.pl/elf/index/data1.htm) cover 10 July 2014 [14:00, 14:05) UT. The counter and two raw magnetic channels have 52,787 and 266,335 valid rows. The latter file contains two additional blank lines, correcting the early line-count estimate. Both counters are continuous. [Format](https://www.oa.uj.edu.pl/elf/index/data3.htm) supports deriving sample rates from the counts over 300 seconds. [Coordinates](https://www.oa.uj.edu.pl/elf/index/stations1.htm) are approximate. Further availability metadata located via [Ela7](https://www.oa.uj.edu.pl/elf/index/data/dat_Ela7/index.html), [Ela10](https://www.oa.uj.edu.pl/elf/index/data/dat_Ela10/index.html) and [Ela11](https://www.oa.uj.edu.pl/elf/index/data/dat_Ela11/index.html) comprises 221, 153 and 41 indexed monthly charts. File counts cannot determine subdaily timing or whether the archived files contain a detectable resonance.
* **HeartMath GCI.** 19 annual queries from 2008 through 2026. Years through 2017 responded with [[0]], which establishes no coverage. Seven exact rows were repeated across year boundaries. 63,984 unique hourly timestamps from 2018-12-30 through 2026-12-10. Across the observed span, 30 absent-row intervals total 5,688 hours. Their boundaries are half-open UTC ranges in archive-checks.json. Cause unresolved. Returned zeroes remain ambiguous. No verified site-to-column mapping, measurement scale, latitude, longitude or individual mode attribution. Do not pool this feed with mode-specific observations.

## Image quality pipeline

The Tomsk signature is a 1,540 × 460 raster with an axis frame and a 1,440 × 400 data area. OpenCV verifies four bounds before using the profile. Tesseract reads the three day labels, hour ticks and the 0–40 Hz axis. A successful geometry check allows relative time conversion at 20 columns per hour and frequency at ten pixels per hertz. The spectral plot frequency increases downward. Internal strips exclude the watermark and logo. A column is black if the 98th percentile of per-pixel maximum channel values is below 13 on a 0–255 scale. A white flag requires more than half the selected pixels above 235 in all channels. The algorithm also checks uniformity and color channel clipping. Two adjacent pixels are required to emit a flag. These display thresholds require fresh validation on new chart types. They do not identify physical clipping or measure amplitude.

Dates must be consecutive, frequency ticks must match, and tick string similarity must reach 90%. Any clock transition under the hypothetical Asia/Tomsk wall clock triggers manual review. Relative flags, source hashes, axis metadata, duplicate references and overlapping candidate times are retained. A trailing black area can represent the unfilled portion of the chart. A near-black frame may indicate missing data, empty rendering or an export issue. The color bar only supports ordinal interpretation.

## Reproduction

Install Tesseract with English language support plus Python packages NumPy, SciPy, opencv-python-headless, requests and pytest. Use an empty private cache for a fresh run. Live pages and archives can change. Save the original register to compare hashes across runs. Run the replay step only when the archive permits requests.

```sh
python scripts/archive_fetch.py ../raw/archives --source-refresh --gci
python scripts/archive_fetch.py ../raw/archives --replay 3
python scripts/archive_validate.py ../raw/archives --out ../archive-audit
python scripts/wera_calendar.py ../raw/archives
python -m pytest -q scripts/test_archives.py
```

Six synthetic checks passed. A fixture initially classified pure white as generic uniform color. Whiteout now takes precedence over uniformity. Reprocessing the stale TSU frame converted split white runs into a single candidate.

Next, quantify AFQ summaries, compare the co-located magnetic spectra and test whether monthly availability charts permit defensible aggregate reconstruction.
