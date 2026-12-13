# Round 4 · Challenges to the archive findings

[All sensitivity results, control parameters and short-query evidence](../data/archive-challenge.json) · [Independent calculations](../scripts/archive_challenge.py)

## Tomsk estimator coupling

**Decision.** Retain a measurement-method hypothesis. A shared peak fit can create a substantial amplitude–quality association even with a stationary physical line. These data do not isolate its contribution.

An alternate parser read the 415 AFQ rows by column label. Centered average ranks, normalized to unit length and multiplied by dot product, reproduced the eight earlier Spearman correlations to rounding. The table shows the raw result, the result after subtracting the median of each source clock hour independently for each variable, and the result from consecutive differences (414 pairs). All eight are shown to preserve the search scope.

| Pair | Raw | Centered by hour | First differences |
| --- | ---: | ---: | ---: |
| A₁ and F₁ | −0.087 | −0.276 | −0.216 |
| A₁ and Q₁ | 0.064 | 0.189 | 0.183 |
| A₂ and F₂ | −0.421 | −0.439 | −0.355 |
| A₂ and Q₂ | 0.469 | 0.519 | 0.499 |
| A₃ and F₃ | −0.339 | −0.066 | −0.043 |
| A₃ and Q₃ | 0.814 | 0.369 | 0.452 |
| A₄ and F₄ | −0.436 | −0.135 | −0.129 |
| A₄ and Q₄ | 0.304 | 0.334 | 0.481 |

For mode 3, the zero-lag amplitude–Q association exceeded the magnitude of all 414 nonzero circular shifts. Their 95th percentile was 0.731. Shifting a nonstationary partial day wraps unrelated edges together. These are descriptive checks without exchangeability or multiplicity-adjusted inference. Mode 3 amplitude versus Q from modes 1, 2 and 4 had hour-centered correlations of 0.025, 0.018 and 0.033. Shared peak estimation, changing noise, local interference and genuine covariance remain plausible.

### Synthetic negative control

[Tomsk’s published algorithm](https://sos70.ru/?page_id=43) estimates amplitude from the square root of maximum spectral density and Q from peak frequency divided by half-power width. Raising the estimated maximum also raises the half-power threshold and can narrow an inferred peak. To test this effect in isolation, hold a Lorentzian power line fixed at 20.8 Hz with full width at half maximum 3 Hz. Multiply its bins by independent gamma noise with mean one and shape 10 or 40. Gaussian smoothing with standard deviation 0.2 Hz on a 0.05 Hz grid stabilizes the crossing search. The two shapes vary noise strength. This stylized simulation omits the station’s overlapping transforms, averaging procedure, transfer function and source mixtures.

Eighty synthetic cohorts of 415 draws per shape used seed 20261213. Entries are the median and central 95% empirical range of synthetic correlations across cohorts.

| Gamma shape | Both estimates from same spectrum | Estimates from independent spectra |
| --- | ---: | ---: |
| 10 | 0.751 [0.712, 0.796] | 0.008 [−0.094, 0.087] |
| 40 | 0.764 [0.717, 0.799] | 0.001 [−0.098, 0.083] |

The observed correlation falls above both simulated central ranges. Neither distribution calibrates a significance test for Tomsk. The control demonstrates a source of bias of comparable order. An independent receiver or split-spectrum fit under a shared atmosphere could test its contribution.

## Hylaty spectral stability

A second implementation used integer text parsing, direct real Fourier transforms and rectangular windows. For each channel, the strongest half-hertz bin from 6 to 10 Hz in the full record remained [7.5, 8.0) Hz. Moving bin edges by 0.25 Hz and excluding partial edge bins moved the winning center from 7.75 to 7.5 Hz. For ten disjoint 30-second sections, the original full-record bin won 6, 1, 6 and 5 sections respectively for Ela7 NS, Ela7 EW, Ela10 NS and Ela10 EW. A median across sections moved the Ela7 EW peak to 6.25 Hz. The other three median estimates retained 7.75 Hz. Same-record agreement is strongest for the full-window frequency band. A precise stationary frequency claim would overstate the evidence.

## Feed gaps and calendar controls

For every internal gap in the HeartMath feed, a new request spanned the previously reported last row before the gap through the first row after it, inclusive. **All 30 queries returned exactly those two rows**. This disfavors truncation from requesting a full year. These are checks of one public export. They cannot establish sensor downtime, concurrent outages at six sites or a geophysical event.

Four WERA calendars outside the digit training set were read visually. The held-out months were Ela10 April 2013 and July 2014, and Ela7 July 2014 and June 2018. All 122 compared cells agreed, including 38 blanks. The checks contain many 288 labels and cannot bound all digit errors. On 26 July 2014 Ela7 displayed 286 and Ela10 displayed 282. No timestamps locate the missing slots and partial-day totals alone cannot prove simultaneous failure. Other charts exceed 288. No daily counts were converted to interruption durations.

Fixed-dimension white or black images can pass a shape check. The revised screen requires header contrast and verifies the vertical grid. Failed rendering, missing files, blank cells and unresolved digits remain separate. The first 314 downloaded charts passed those geometry checks, including 524 blank and 15 unresolved cells. No such cell enters any outage register.

## Verification scope

Thirteen archive tests passed, including uniformly black, uniformly white and corrupt image fixtures and an additional simulation seed. All replicas use the same observed files or the same provider. No independent station replication is claimed.

```sh
python scripts/archive_challenge.py ../raw/archives --probe --out ../archive-audit
python -m pytest -q scripts/test_archives.py
```
