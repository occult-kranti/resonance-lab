# Flare timing challenge

The initial station screen found +0.01651258 Hz for Vernadsky east–west during the hour containing a reported M- or X-class peak. This post-hoc challenge asks how much of that difference is specific to the peak hour. It uses the same archive and cannot provide independent physical replication.

## Analysis choices

Recorded before calculating the profiles, after the initial [event-hour screen](event-hours.md). For each station and horizontal component separately, use first-mode frequency. Step 1 independently reconstructs the published peak-only contrast from the source tables, keeping its original control-eligibility rules. The profile then requires a complete sequence of 13 hourly readings around the peak. The main diagnostic is the target-minus-controls difference during hour zero minus that same event's six preceding hourly differences averaged. Also report the hour-zero versus −1 change, the average of six following slots relative to six preceding slots and a split by peak minute (00–29 versus 30–59) as timing checks. These post-selection checks are descriptive.

1. Floor UTC peak timestamps to their containing hour. Collapse multiple reports in the same hour only for the hourly analysis. Do not substitute the start or civil date for a missing maximum. Keep distinct centers even when full windows overlap.
2. Match each center to pairs of identical UTC clock hours 7, 14, 21 and 28 days before and after it. Exclude a pair if either center date has any listed M/X candidate. Require all 13 readings on the event and on both members of each retained control pair. Require catalog coverage across each control span and the preceding start-date files. Exclude days with unresolved maxima from this coverage rule. Exclude reported peaks inside control windows even across midnight. Keep the same controls at all lags. At least one complete pair is necessary.
3. Repeat after excluding any other M/X peak at most 12 hours before or after the actual peak minute. Require catalog coverage throughout that interval and the corresponding control intervals. Apply the same separation to control anchors at the matched minute. Exact duplicates and same-minute reports count as neighbors in this strict selection if they remain separate in the supplement.
4. Weight control hours equally within each event, then event hours equally. Report pointwise 95% calendar-year block bootstrap intervals using 9,999 draws with seed 7301 where at least 10 distinct target years and 20 matches are present. Hold out one year at a time to check sensitivity. There are no new significance tests. Retrospective selection and multiple comparisons preclude a prospective interpretation.

The first pass found positive peak-hour differences in all six series. Those estimates span different target years. An additional retrospective check below requires every target and control window to have all six channels available simultaneously. It uses the same selection rules with a joint availability mask. This extra comparison cannot establish channel or station independence.

The slot preceding a peak is not always unexposed. In the Vernadsky span, 361 of 1,435 catalog peaks have a start time in an earlier hour. For a final timing diagnostic, restrict the isolated sample to candidates whose reported start and maximum occupy the same UTC hour. Retain the original list of peaks for exclusions and matching. This check was chosen after seeing the previous-slot residuals.

## Results

**Vernadsky’s east–west trace is already higher than controls before the flare peak.** The remaining rise in the peak hour survives removal of nearby peaks. All six channels show positive mean differences at the peak after subtracting their own pre-peak contrasts, but the records are short, processed and selected retrospectively.

The [156-row profile](../data/flare-timing.csv) gives frequencies in Hz. This table uses millihertz (mHz), with 1 mHz = 0.001 Hz. Pre is the mean target-minus-controls difference over −6…−1. Peak is that difference at 0. Net subtracts Pre from Peak. Post subtracts Pre from the mean over +1…+6. Counts refer to distinct UTC hours, except Pairs and Years. Complete means 13 readable target hours. Matched also requires a qualifying pair.

| Station and component | Selection | Events | Complete | Matched | Pairs | Years | Pre | Peak | Net | Post |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| VER EW | All |1,408|1,323|1,143|2,413|16|+7.29|+16.30|+9.01|+2.90|
| VER EW | Isolated |458|426|364|763|16|+2.07|+12.47|+10.40|+2.93|
| VER NS | All |1,408|1,225|1,031|2,087|16|+11.80|+20.66|+8.87|+1.40|
| VER NS | Isolated |458|408|339|680|16|+7.01|+19.37|+12.36|+1.40|
| SOU EW | All |459|410|334|697|6|+15.94|+22.41|+6.46|−0.02|
| SOU EW | Isolated |146|122|102|190|6|+17.16|+24.33|+7.17|−0.06|
| SOU NS | All |459|395|312|624|6|+14.20|+21.42|+7.22|+1.03|
| SOU NS | Isolated |146|117|96|172|6|+5.05|+16.15|+11.10|+3.13|
| SN EW | All |490|434|353|713|5|+31.33|+54.39|+23.07|−1.78|
| SN EW | Isolated |163|146|122|232|5|+23.83|+45.26|+21.43|−7.27|
| SN NS | All |490|463|396|887|5|+29.69|+50.63|+20.94|−5.22|
| SN NS | Isolated |163|158|138|301|5|+8.05|+42.21|+34.16|+7.08|

### Does the effect occur in the peak hour?

- The original peak-only calculation reproduced +0.01651258 Hz from 1,205 matched VER EW hours and 2,591 pairs. Of 1,408 possible hours, 1,344 had a readable value. The complete-window comparison retains 1,143 hours. Its +9.01 mHz net contrast has a pointwise 95% interval of +7.65 to +10.37 mHz. The isolated estimate is +10.40 [+7.91, +12.72] mHz. The full-sample peak excess before subtracting the prior mean ranges from +15.35 to +17.29 mHz when omitting one target year.
- In isolated VER EW windows, the rise from −1 to 0 is +9.08 [+6.99, +10.90] mHz. Post is smaller at +2.93 [+0.26, +5.36] mHz. For maxima in minutes 00–29 (168 matches), the net contrasts at 0 and +1 are +12.00 and +2.80 mHz. In minutes 30–59 (196 matches), these are +9.03 and +8.87 mHz. More signal appears in the following bin for late peaks. This is consistent with hourly averaging and limits the precision of any estimated delay.
- Among 258 isolated VER EW matches whose reported start lies in the peak hour, contrasts relative to Pre at −1, 0 and +1 were +0.35, +7.61 and +4.63 mHz. Corresponding values for 242 VER NS matches were −0.83, +7.84 and +3.18 mHz. The timing is compatible with a short-lived association. A larger unmeasured driver or a change in the spectral fit could produce a similar pattern.

### Same events across all six channels

The shared archive dates extend from 17 September 2013 through 15 August 2018. Of 457 peak hours, 321 have complete target windows in every channel. Matching on all six channels yields 198 hours and 293 pairs. Of 144 isolated hours, 96 have complete joint target windows and 64 retain 91 pairs. These comparisons span only five target years.

| Net contrast, mHz | VER EW | VER NS | SOU EW | SOU NS | SN EW | SN NS |
|---|---:|---:|---:|---:|---:|---:|
| All common matches |+7.52|+9.28|+7.09|+7.12|+22.73|+22.73|
| Isolated common matches |+6.95|+14.78|+6.87|+9.53|+17.29|+25.70|

A positive mean in each channel does not imply a positive response at every event. The six channels share event dates and some share instruments and processing. No claim of six independent replications follows.

## Data checks and limitations

- VER denotes Akademik Vernadsky and SOU the SOUSY facility. The [polar deposit](https://doi.org/10.5281/zenodo.5919944) contains images of first-mode magnetic peak fits, with east–west (EW) and north–south (NS) traces. We use polar.csv's digitized hourly values. The two 6 September 2017 frequency charts show 00–24 UT, a 7.5–8.2 Hz axis and matching NS/EW legends. Treat UT as UTC at hourly resolution. Individual plotted points may be smoothed. A peak-minute association cannot be reconstructed from these images. The archive spans begin on 6 March 2002 and 17 September 2013 respectively, both ending on 31 December 2020.
- SN denotes Sierra Nevada. The [Rodríguez-Camacho and Salinas Extremera archive](https://doi.org/10.30827/digibug.78099), CC BY-NC 4.0, supplies fitted frequencies. The observed span is 1 March 2013 to 15 August 2018. The input sierra-hourly.csv uses hourly medians of at least three of six nominal ten-minute UTC labels. An independent aggregation of the ten-minute data reproduces the two released columns within 0.0000001 Hz. Labels correspond to rounded midpoint times. A published quality caution affects the later recording period.
- The [NOAA M/X supplement](sky-events.md) separates report dates and peak times. Fifteen maxima in the VER span crossed midnight relative to their reports. Even isolated peak windows can include weaker flares, ongoing activity from earlier days or unreported peaks. Hourly clocks cannot distinguish onset, radiative response, local lightning, filtering and other contemporaneous effects. Daylight, solar-cycle activity, repeated comparisons, geography, coverage selection and shared time trends remain alternative explanations. Never infer amplitude or a station outage from a positive frequency contrast.
- Uncertainty is descriptive. Overlapping windows and multi-year solar variability limit independence. A stronger replication would use a future event list, a fixed timing contrast, unsmoothed calibrated spectra and simultaneous ionospheric and lightning observations.

## Reproduction

Run `python -m scripts.flare_timing` using NumPy and pandas from the observatory environment. This writes the lag table and prints the peak-only, timing and common-window diagnostics. Run `python -m pytest -q tests/test_flare_timing.py` for ten checks covering the UTC boundary, strict isolation, pair exclusions, bootstrap support, original six estimates and serialized release. The replay produced an identical CSV. In the file, effect = target − control, vsPre subtracts the pre-peak contrast and the lower/upper and vsPreLower/vsPreUpper columns are pointwise bounds. Empty limits denote inadequate support.
