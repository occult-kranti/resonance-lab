# Round 4 · What survived the controls?

**Retain a directional geomagnetic association as a hypothesis. Downgrade the apparent lunar-eclipse effect.** At three stations, first-mode north–south peak frequencies were higher on geomagnetically active days under weekly matching. The apparent association weakens when controls have similar lunar phases, and the east–west channels differ. A shift in the plotted peak at a station cannot establish a global change in the Earth–ionosphere cavity.

The [challenge plan](../docs/statistical-challenge.md) followed the initial screen. These diagnostics revisit selected findings on overlapping data and supply no fresh confirmatory sample. The original 984-test family and its [round 3 estimates](3-stats.md) remain unchanged.

## Exact calculation and an asymmetric null

I enumerated all 2¹⁹ = 524,288 assignments of signs to the 19 calendar-year sums. Each target retains equal weight. The exact test removes simulation error conditional on independent, sign-symmetric annual contrasts. To stress that assumption I also moved each year's entire event schedule by an independent random nonzero number of days, wrapping within that year. Each of 4,999 rotations retained the original dates of the measurements, recomputed eligibility, and repeated matching. Rotation preserves event clustering except at the annual cut while disrupting season and astronomical phase. Tail fractions include one additional draw for the observed statistic. They serve as diagnostics with limited resolution.

| Vernadsky NS outcome | Matched days | Exact extremes | Exact two-sided tail | Exact × 984 | Rotation extremes | Rotation fraction |
|---|---:|---:|---:|---:|---:|---:|
| Kp ≥ 5, Hz, weekly | 523 | 8 | 0.00001526 | 0.0150 | 0 | 0.0002 |
| Kp ≥ 5, Hz, nonweekly | 529 | 6 | 0.00001144 | 0.0113 | 0 | 0.0002 |
| Lunar eclipse, unreadable share, weekly | 43 | 16 | 0.00003052 | 0.0300 | 856 | 0.1714 |

All 43 lunar-eclipse targets had zero unreadable hours. Only the control average could contribute missingness. Twenty-two differences were nonzero, all negative. That makes the annual sign assumption precarious. Under rotations, the middle 95% of estimates spanned −1.14 to +1.81 percentage points, including the observed −0.89. **There is no persuasive evidence here that eclipses affect observation gaps.** The exact × 984 values are conservative Bonferroni references. They cannot rescue a miscalibrated null. See [all counts](../data/challenge.csv).

## Timing, phase matching and station quality

The original weekly comparison at Vernadsky was +0.00924 Hz in NS with 17 of 19 positive annual sums. Phase matching yielded +0.00571 Hz (488 matched dates, nominal 95% interval +0.00319 to +0.00799, Holm 0.541). The SOUSY NS point estimate dropped from +0.01039 to +0.00418 Hz and Sierra Nevada NS from +0.01658 to +0.00135 Hz. Phase matching changes the sample and puts many controls near a lunar month from the target. Solar rotational recurrence near 27 days may also change control exposures. The attenuation cannot identify a lunar explanation.

For the lag check, retain only complete days with 24 scored hours on both targets and controls. Positive offsets mean the frequency day follows the Kp event day. The table reports matched differences in hertz with target counts in parentheses.

| NS series | −3 days | Same day | +1 day | +3 days |
|---|---:|---:|---:|---:|
| Vernadsky | −0.00018 (456) | +0.00836 (457) | +0.01296 (446) | +0.01270 (446) |
| SOUSY | −0.00163 (140) | +0.01007 (144) | +0.01361 (145) | +0.01696 (149) |
| Sierra Nevada | +0.00121 (153) | +0.01951 (158) | +0.03366 (161) | +0.03825 (158) |

Vernadsky same-day NS estimates were +0.00879 Hz through 2011 (249 days) and +0.00780 from 2012 (208 days). The complete-day EW estimates were −0.00209, +0.01184 and −0.01619 Hz respectively at VER, SOU and SN. The [full lag table](../data/kp-lags.csv) includes ±7-day controls and both components. Event clusters, lag-dependent eligibility and matched controls shared between dates preclude interpreting the peak lag as a physical delay.

The [Granada thesis introduction](https://digibug.ugr.es/handle/10481/80703?show=full) cautions about a technical fault and reduced quality after February 2017. This prompted an additional descriptive split outside the initial challenge plan. Through February 2017 Sierra Nevada NS was +0.01556 Hz on 126 complete matched days. From March 2017 it was +0.03509 on just 32. Prefer the earlier segment for follow-up. A separate correction to the round 3 metadata concerns rounded ten-minute interval centers. The calculation uses the same published UTC labels. Treat edges as nominal, with up to five minutes of rounding.

## Regression with serial dependence

I regressed daily first-mode median frequency on a Kp ≥ 5 day indicator, calendar-year and month indicators, and observed F10.7 solar flux. A second fit adds the fraction of recoverable slots. For a heteroskedasticity and autocorrelation consistent estimate (HAC), the covariance of the least-squares coefficient uses Bartlett weights through 28 calendar days. Missing days contribute zero score to lagged covariance and no observation to the fit. Nominal intervals use 1.96 standard errors. All design matrices have full rank.

| NS series | Fitted days | Active days | Adjusted difference, Hz | Nominal 95% interval | With coverage, Hz |
|---|---:|---:|---:|---:|---:|
| Vernadsky | 6,349 | 555 | +0.01108 | +0.00773 to +0.01444 | +0.01143 |
| SOUSY | 2,319 | 161 | +0.01018 | +0.00620 to +0.01415 | +0.01025 |
| Sierra Nevada | 1,829 | 165 | +0.01826 | +0.00667 to +0.02985 | +0.01779 |

[Both model specifications](../data/kp-regression.csv) include EW. These descriptive intervals omit multiplicity adjustment. Coverage may itself respond to signal conditions. Common processing, storm sequences, solar-cycle structure and lightning geography remain alternative explanations. A prospective check should define storm onsets independently, specify one lag and audit native spectra and local interference.

## Simultaneous flags and missingness

The [pairwise table](../data/overlap.csv) compares stations on the same component of the first mode. At zero shift there were 262,663 jointly scored pair-component-hours, 18 same-sign overlaps (2 high, 16 low), and 5 opposite-sign overlaps. The 18 include 1 VER–SOU, 4 VER–SN and 13 SOU–SN. No same-component flag involved all three stations. Shifting the second station by −7, −1, +1 and +7 days gave 4, 13, 12 and 10 same-sign overlaps respectively in 262,730, 262,654, 262,565 and 262,236 comparisons. These hourly comparisons reuse observations and are dependent. Four shifts cannot establish statistical significance.

There were 33 jointly missing pair-component-hours among 279,120 shared documented slots. Shifted controls gave 56, 58, 33 and 45. Polar readability and Sierra Nevada hourly support have different failure modes. The [hour-by-hour register](../data/simultaneous.csv) includes every shared gap and simultaneous flag. No global blackout follows from these counts.

## Reproduction

```sh
python -m scripts.sr_challenge
python -m scripts.verify_overlap
python -m pytest -q tests/test_sr_challenge.py
```

A second implementation using only the Python standard library, dictionary lookups and direct medians reproduced all 3,863 flagged first-mode frequency slots across the six series, with absolute z-score differences below 10⁻⁷ versus the rounded exports. It verified counts on all 30 paired shift comparisons. Four additional tests passed, including the HAC comparison with Statsmodels on a full synthetic calendar. This is implementation agreement on shared input. Independent instruments, out-of-sample observations and new analyses would be needed for confirmatory work.
