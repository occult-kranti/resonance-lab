# Round 4 · Does the timing support a physical interpretation?

The replicated daily association at Vernadsky is an observation worth following up. The timing check does **not** show a sharp frequency change at the moment the planetary index enters a storm category. The lunar-calendar finding remains weak under a null that preserves the spacing of successive phase dates.

These retrospective checks use the same archives. The [diagnostic choices](../docs/context-challenge.md) were recorded after inspecting the round 3 findings. [All estimates](../data/context-challenge.json) can be regenerated using `python scripts/context_challenge.py`. Seven tests in tests/test_space_context.py passed, including comparisons against station-screen estimates and the original lunar contrasts.

## Frequency and geomagnetic activity at Vernadsky

I reconstructed the daily frequency comparison from the digitized north–south (NS) trace and three-hour GFZ values. A second implementation uses a date-by-hour array with each target day omitted from its comparison sample. It applies the original 20-comparator, nonzero spread, 20-scored-hour and four-time-bin rules. I calculated each day's Kp maximum directly and independently generated weekly pairs. No processed station summary entered the calculation.

From 6 March 2002 through 31 December 2020, there were 594 storm days (Kp ≥5), 556 eligible and 523 matched to 1,385 pairs. The mean paired difference was **+0.009241 Hz**. The earlier station pipeline's 95% interval was +0.00687 to +0.01222 Hz. The median paired difference was +0.00990 Hz and 344/523 differences were positive. This is an independent calculation from the same digitized traces. Recovering the native underlying fits remains important because the effect is about five vertical chart pixels.

| Sensitivity | Matched storm days | Mean difference, Hz |
|---|---:|---:|
| All 24 readings available on targets and retained controls |457|+0.00836|
| December–February |86|+0.01140|
| March–May |138|+0.01047|
| June–August |144|+0.00214|
| September–November |155|+0.01355|
| Maximum Kp 5 to below 6 |352|+0.00910|
| Maximum Kp 6 to below 7 |111|+0.00746|
| Maximum Kp 7 to 9 |60|+0.01336|
| One three-hour slot at Kp ≥5 |240|+0.00861|
| Two such slots |114|+0.00592|
| Three or more |169|+0.01238|
| Prior day below threshold |320|+0.00780|
| Prior day reached threshold |203|+0.01152|

Omitting one target year at a time yields +0.00859 to +0.01007 Hz. A single year or severe event subset therefore seems unlikely to explain the average alone. The seasonal range, lack of monotone response and differing east–west results limit interpretation. These are descriptive subsets with overlapping observations.

![Vernadsky matched frequency contrasts around first high Kp slot](../data/ver-timing.svg)

For every retained event day, take the start of its first Kp ≥5 slot. Compare median frequency in each three-hour slot with the same UTC slot on that day's matched controls. Hold the comparison sample constant from hour −12 through +15 exclusive. The starting time is a coarse category boundary, not a precise geophysical onset.

- Complete 27-hour windows remain for 284 matched days across 18 years. The mean contrast was already +0.01124 Hz in the preceding slot and +0.01057 Hz in the threshold slot. The change was −0.00067 Hz [−0.00336, +0.00204]. Comparing four slots from threshold onward with the preceding four yields +0.00104 Hz [−0.00219, +0.00400].
- For an alternative selection, exclude target days with prior-day storms and exclude control pairs with a storm on a control's neighboring dates. Requiring complete windows leaves 186 days. The change at threshold was +0.00206 Hz [−0.00140, +0.00550]. The four-slot comparison rose to +0.00352 Hz [+0.00105, +0.00608]. Removing controls can restore complete windows, so these selections overlap without strict nesting.

Intervals are pointwise 95% year-block bootstrap intervals, 9,999 draws. These post-selection diagnostics do not support a new significance claim. A gradual driver before the arbitrary threshold, solar or seasonal variation, different lightning source regions, changing propagation, instrument response and extraction artifacts all remain possible. A useful follow-up would use native spectra, simultaneous local magnetic measurements, solar wind arrival clocks and lightning maps on a held-out period.

## Lunar phase-spacing control

Instead of randomizing individual calendar dates, translate the entire new/full sequence by every integer day offset, wrapping once at the study boundary. This preserves spacings apart from a single artificial join. Fourier cross-correlation computes all offsets. Integer weights and direct dot products at six offsets check sign, scaling and tie handling.

| Calendar window | Design | Shifts at least as extreme, two-sided | Fraction | Holm |
|---|---|---:|---:|---:|
| 1961–2025 | weekly |16,902 / 23,741|.712|1|
| 1961–2025 | nonweekly |13,807 / 23,741|.582|1|
| Extended | weekly |5,397 / 34,680|.156|.467|
| Extended | nonweekly |2,113 / 34,680|.061|.244|

Even the smallest rank is unconvincing after the four comparisons. The offsets share almost all their data. They provide a reference distribution, without assuming independent new samples.

## Transport after removing neighboring catalog events

Remove same-catalog neighbors within ±4 days on exposed dates and require zero corresponding events in the entire nine-day control window. Retain complete symmetric pairs. The 18-lag family uses the earlier annual resampling scheme.

- Of 927 remote halo ejection days, 260 were isolated and 144 matched to 280 pairs. At +3 days, storm probability rose by 11.31 percentage points [5.49, 16.94], Holm p=.0448. The +4 day estimate was slightly larger, +11.69 [4.20, 20.66], Holm p=.0735. Choosing a unique transit time is unwarranted.
- Of 637 near-Earth plasma arrival days, 284 were isolated and 208 matched to 405 pairs. The same-day excess was +24.48 points [16.96, 31.97], Holm p=.0018. The earlier −1 day signal attenuated to +1.22 [−2.96, 5.55], Holm p=1.

Reporting gaps can mimic isolation. The severe sample reduction changes the population, especially during active solar periods. Both catalogs retain the expected broad delay ordering. They do not identify a unique mechanism behind the Vernadsky association.
