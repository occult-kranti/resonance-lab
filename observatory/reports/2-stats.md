# Round 2 · Reconstruction, validity and time support

I implemented [single-series detection and gap accounting](../scripts/sr_detector.py) and [date controls and year-block inference](../scripts/sr_matching.py) against the unchanged [protocol](../docs/protocol.md). From the observatory directory run the following command.

```sh
python -m pytest -q tests/test_detector.py tests/test_matching.py
```

**23 checks passed** on Python 3.12, pandas 2.2.3 and NumPy 2.3.5. The hosted environment reported a pytest plug-in deprecation warning from AnyIO. The supplied eleven original tests were unavailable, so this suite tests the stated requirements independently. Checks include a slow median calculation on irregular synthetic records across all three windows, a daylight-saving transition, strict threshold and zero MAD, entirely missing days, calendar pairing and multiple testing. Synthetic observations never enter station products.

## Findings before analysis

- Nagycenk has 528 successive half-hour marks in February 2023. Each of six variables has three empty cells. The first frequency yields [18:30, 19:30) and [21:30, 22:00) UTC on 19 February. Preserve native gaps even if a valid observation in the other half-hour allows an hourly median. The entire archive is too short for 20 comparison days.
- Hornsund has 365 consecutive dates and one missing daily peak, 14 August 2024. The 11–19 UT peak is a daily summary. Its absence tells us nothing about the duration of any underlying signal interruption. Use the date as a reporting slot only.
- The preliminary polar extraction contained exactly 24 hour slots on all 6,654 available station-component-days. Acquisition continued after this check. Analyze the final file separately. An hour without an accepted trace is a missing reconstruction and could result from occlusion. Contiguous undocumented days outside retrieved charts stay outside denominators. The [Vernadsky station overview](https://en.wikipedia.org/wiki/Vernadsky_Research_Base) gives UTC−03. This secondary reference supports a fixed illustrative offset, with no confirmation from station logs. Calculate all metrics in UTC.
- Rerun on the complete input, count every matched contrast and report unsupported tests. Separate half-hour native descriptive availability from hourly detector eligibility. Check phase aliasing and cross-station overlap in the challenge round. Do not treat summary dates, partial chart days or absent archives as physical blackouts.
