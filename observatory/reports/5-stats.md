# Round 5 · Recoverability rankings and release checks

These ranks describe the **fraction of documented slots with recoverable data**. They are provisional, conditional on the acquired archives and this processing version. An absent file, a hidden chart trace and a processed quality exclusion have different implications for station operation. No hardware reliability estimate follows from this table.

## First-mode frequency, hourly grid

| Rank | Record | Valid / acquired hours | Coverage | Missing hours | Runs | Edge-censored runs | Longest, hours | Highest missing share by UTC hour |
|---:|---|---:|---:|---:|---:|---:|---:|---|
| 1 | SOUSY EW | 55,805 / 55,896 | 99.84% | 91 | 16 | 3 | 17 | 23:00 |
| 2 | Vernadsky EW | 153,668 / 154,152 | 99.69% | 484 | 83 | 15 | 37 | 00:00 |
| 3 | SOUSY NS | 55,612 / 55,896 | 99.49% | 284 | 190 | 1 | 17 | 17:00 |
| 4 | Vernadsky NS | 152,926 / 154,152 | 99.20% | 1,226 | 659 | 25 | 32 | 21:00 |
| 5 | Sierra Nevada NS | 44,601 / 47,856 | 93.20% | 3,255 | 226 | 0 | 758 | 09:00 |
| 6 | Sierra Nevada EW | 43,517 / 47,856 | 90.93% | 4,339 | 618 | 0 | 758 | 15:00 |

Vernadsky NS had eight gap starts on both 15 January and 25 February 2010. Overlapping traces can fragment a digitized line. Sierra Nevada NS and EW share a long gap in early 2017. The native ten-minute gap lasts 758 hours and 40 minutes versus 758 hours under the hourly ≥3/6 rule. Later data have a documented quality caution. Always retain the two denominators separately.

Nagycenk's 525/528 half-hour readings per measured series and Hornsund's 364/365 daily peak summaries have different support and are excluded from this hourly ranking. A missing peak day cannot verify a 24-hour interruption. Browse [all 25 series](../data/reliability.csv), [monthly, annual and UTC-hour summaries](../data/availability.csv) and [interior archive exclusions](../data/chart-coverage.csv).

The [GFZ status field](2-space.md) has code 2 throughout the overlapping 2002–2020 polar study span and 2013–2018 Sierra Nevada interval. The 2026 context extension through 12 December contains 181 code 2 dates, 123 with only Kp final and 42 with preliminary values. Those provisional dates do not enter the polar frequency tests.

## Simultaneity at zero shift

| Station pair and component | Both missing / both acquired | Missing per 10,000 | Same-sign flags / both scored | Flags per 10,000 |
|---|---:|---:|---:|---:|
| VER–SN NS | 19 / 47,208 | 4.02 | 4 / 43,632 | 0.92 |
| SOU–SN NS | 8 / 37,344 | 2.14 | 6 / 33,975 | 1.77 |
| VER–SN EW | 3 / 47,208 | 0.64 | 0 / 42,632 | 0 |
| VER–SOU NS | 3 / 55,008 | 0.55 | 1 / 54,480 | 0.18 |
| SOU–SN EW | 0 / 37,344 | 0 | 7 / 33,125 | 2.11 |
| VER–SOU EW | 0 / 55,008 | 0 | 0 / 54,819 | 0 |

These are pair-component-hours across partially overlapping date spans. The ranks do not adjust for station-specific flag rates or serial dependence. [Ranked pairs](../data/overlap-ranked.csv), [time stamps](../data/simultaneous.csv) and [shifted controls](../data/overlap.csv) support rechecking. No event in this comparison establishes a global disappearance.

## Independent product checks

Headless Chromium on the locally served observatory at 1,380 and 390 pixels verified every one of the 228 default date cells against the Vernadsky NS export, including blanks. The 12 December 2020 detail included its eligible weekly controls. The calendar-only matrix reproduced 56 new or full moon dates among the 780 repeated dates in 1961–2025 and all eight listed 12 December coincidences. The Kp and eclipse contrast panels matched response estimates, matched-day counts and Holm corrections. The Sierra Nevada EW mode 1 gap and anomaly panels showed the correct longest event IDs and local end times. Pagination and CSV exports preserved all 618 gap IDs and 638 anomaly IDs. No page error or horizontal page overflow occurred in the four tested views.

I flagged two presentation issues during integration. On retest, switching the Sierra Nevada NS matrix on 12 December 2015 correctly switched weekly differences from +0.08691 Hz to +0.08717 pT/√Hz and +0.31499 pT². The separate first-mode fit Q rounded correctly to 4.522. The hypothesis view now cautions readers about the [eclipse rotation diagnostic](4-stats.md). The [audit guide](../skills/station-coverage-audit/SKILL.md) contains the rebuild steps and cautions for future releases.
