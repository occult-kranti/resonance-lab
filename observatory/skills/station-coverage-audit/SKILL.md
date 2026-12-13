---
name: station-coverage-audit
description: Audit station and chart coverage, event ledgers, cross-station matches and UI values after adding observation records to the Schumann observatory.
---

# Station coverage audit

Use from the observatory root with the study's Python environment. Preserve the original analysis protocol and dated results. Record any changed masks or hypotheses in a new dated note before running comparisons.

## Establish the denominator

1. Verify the source hash, license, sample labels, units, cadence and clock. Separate native timestamped rows, hourly chart proxies, fitted estimates and daily maxima. A daily peak is one summary. Missing plot files cannot establish station interruption.
2. For a new series, require representative rows across both edges, a complete example day and a day containing an exclusion if available. Compare known missing values before and after resampling. Do not bridge undocumented time. Use UTC half-open intervals with local offsets for display and explicit edge flags. Identify midpoint labels and clock uncertainty.
3. Compare the native mask with the reporting grid. Sierra Nevada requires ≥3/6 known ten-minute values per reported hour. Leave a missing hourly status even when one native reading survives. Multiple modes can share one mask. Summing those durations will overstate losses.
4. Carry forward processing caveats, tentative event labels and provisional source flags. Review station-specific warnings before extending or pooling a record. Compare changed versions and keep original publications available.

## Rebuild and verify

After normalizing all inputs, run the following commands. Avoid transmitting raw data unless the source terms permit it.

```sh
python -m scripts.sr_analysis
python -m scripts.sr_challenge
python -m scripts.verify_overlap
python -m scripts.sr_rankings
python -m pytest -q tests/test_detector.py tests/test_matching.py tests/test_sr_analysis.py tests/test_sr_exports.py tests/test_sr_challenge.py tests/test_sr_rankings.py
```

- Confirm unique IDs. For each series the sum of gap seconds must equal missing slots times native reporting cadence. Keep excluded archive dates separate. Compare flag counts and robust scores with the independent standard-library audit. Add newly supported station codes to both implementations.
- Audit ranks using two denominators. Joint absence uses common acquired slots. Same-direction flags use jointly scored slots. Compare same band, mode, channel, sign and UTC overlap within the declared tolerance. Report asynchronous control counts and avoid a shared-cause claim.
- Keep unknown calendar exposures out of controls. Validate all estimated contrasts before correcting as one family. When outcomes are rare or skewed, challenge the sign assumption with rotations. Document how alternative controls change exposure balance and which findings fail.
- Run `python scripts/smoke-stats.py BASE_URL` against the served observatory. Compare chart, details, controls and CSV for the same selection. Check blank cells, rate units and short records. On an intentional input change, reconcile any changed fixed count or sentinel date with source evidence before revising a test.
- Record counts, failures and uncertainty in the release report. If denominators drift, preserve previous verified exports and explain the mismatch before using new rankings.
