# Round 4 · Independent polar archive challenge

I inspected the original [Zenodo 5919944](https://zenodo.org/records/5919944) ZIP files and compared their printed axes, headers, palettes and matching frequency charts. Run `python scripts/audit-spectra.py /path/to/5919944` with Pillow and all 27 archives. This check reads original PNG labels independently of the reduced raster generator. The [exclusions](../data/spectrum-exclusions.json) apply to daily **spectrograms** only. Keep original indices when reading the packed file.

## Time support

The daily references SOUSY 3 July 2020 and Vernadsky 7 July 2019 show 00–24 UT, 144 ten-minute segments and matching time ticks. The script fingerprints time header, segment count, frequency labels and bottom time labels. Sudden changes to these fields require inspection even if an image is 600 × 449 pixels.

| Station | Daily templates | Nonstandard | Nonstandard with accepted frequency chart |
| --- | ---: | ---: | ---: |
| SOU | 2,253 | 145 | 76 |
| VER | 6,427 | 25 | 0 |

- **SOU 21 June 2019** shows a 24-hour header but only 85 segments and ticks through 14 h. Its separate frequency image uses a full 24 h grid with hours after about 14 h blank. A 24-hour stretch of the raster would misalign both products. SOU 15 January 2018 ends near 12 h. VER 7 April 2002 shows 140 segments and ends at 23:27:53 UT.
- The printed SOU daily axis includes 40 Hz, as in VER, despite the README giving 0–30 Hz. The 144 alternative SOU images with changed frequency labels include examples with 0–30 Hz and partial days. Preserve relative height for uncertain axes. This amends the earlier SOU description. Verified VER as southern latitude against [the national station description](https://uac.gov.ua/en/vernadsky-station-en/).
- The daily color bars differ. In the 2,253 SOU spectra paired with usable trace dates, both channels have more than 95% of pixels in the lowest palette category in every panel. Median fractions are 99.06% NS and 98.99% EW. In 6,423 paired VER spectra, 88 NS panels and 3 EW panels exceed 95%, with overall medians 41.95% and 10.21%. Compute per panel from `lowNS` or `lowEW` divided by 179 × 520 in `data/polar-images.csv`, restricted to status image and trace dates after exclusions. The 3 July 2020 SOU frequency plot still shows two clear traces. Treat dark pixels as display evidence only.

## Interaction and station changes

The globe preserves true projected locations, cycles overlapping markers on repeated taps and provides Page Up and Page Down selection. `python scripts/smoke-globe.py` passed at 360 CSS pixels with emulated touch, both Svalbard markers and all eleven real station IDs. Scope is the standalone globe module. The updated [Sierra Nevada record](../data/sierra-source.json) replaces the regional location with Poqueira coordinates and adds ten-minute observations for March 2013 through 15 August 2018. The station ID is SN.
