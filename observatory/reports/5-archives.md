# Round 5 · Archive release and reproducibility

## Final acquisition outcomes

The [source register](../data/archive-discovery.json) has 112 keyed responses, with 109 HTTP 200 results, two 404s and one 429 at last attempt per key. A 200 response can contain a redirect destination, empty array or stale chart. [Source methods](../data/archive-methods.json) specify accepted uses, metadata uncertainty, clock conventions and redistribution restrictions. Restricted raw files and screenshots remain in the separate acquisition cache. The public release contains derived summaries, checksums, indices, references and scripts.

The [WERA index](../data/wera-index.csv) separately accounts for **all 415 linked calendar graphics**. They total 41,338,352 bytes with 415 distinct SHA-256 digests. Every linked file returned HTTP 200 and passed the fixed-layout screen. Counts below refer to directory calendar cells. Multiple directories cover the same dates.

| Directory | Indexed and screened | Calendar cells | Numeric labels | Blank | Unresolved |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ela7 | 221 | 6,725 | 6,273 | 437 | 15 |
| Ela10 | 153 | 4,661 | 4,516 | 138 | 7 |
| Ela11 | 41 | 1,249 | 1,234 | 15 | 0 |
| Total | 415 | 12,635 | 12,023 | 590 | 22 |

Of the recognized numbers, 11,311 equal 288, 476 are lower and 236 higher. A fifth held-out check on [January 2026](https://www.oa.uj.edu.pl/elf/index/data/dat_Ela11/2026-01.png) found 31 of 31 cell labels matched. Cumulative agreement is 153 of 153 including 47 blank cells. Confidence is high for direct file presence and moderate for unreviewed recognized labels. The convenience sample contains many identical values. It cannot guarantee perfect classification elsewhere. The final calendar says EL12A although served under Ela11, another reason to avoid receiver-level downtime inferences. No status can be assigned to days missing from the index. The [Tomsk index](../data/tomsk-index.csv) likewise describes capture opportunities. Three historical sonograms were successfully replayed as distinct images, with further sampling rate-limited.

## Feed register and context

[Thirty absent-row intervals](../data/gci-gaps.csv) are ordered by duration, then UTC start. Every interval is half-open and bounded by present rows. Evidence keys map to annual responses. Each shorter query in the CSV also appears in the source register with a checksum. An annual boundary correction now references both 2025 and 2026 for 1 January 2026. The documented 5,688 hours are missing from the six-field export. Its physical channel validity, local station time zones and frequency modes are unverified, so local times remain empty. No station outage is established.

The context columns count flagged UTC date labels inside each interval using [space](../data/space-flags.csv) and [culture](../data/culture-flags.csv) inputs. The number in parentheses counts days for that label, while unknown cells count unsupported date–flag combinations. Calendar definitions retain the project’s regional and convention limits. Comparable mode 1 frequency slots come from [daily station records](../data/days.json). Five feed gaps intersected those records. Numerators and denominators count valid and expected slots on the intersecting dates only. Remaining gaps had no comparable records in this table. Long intervals mechanically intersect more events. These counts do not test associations.

[Results for Tomsk and Hylaty](3-archives.md) and [control tests](4-archives.md) remain descriptive. Raw source data, public examples, ancillary exports and hypothetical simulations have distinct roles.

## Reproduction and testing

Tested on Python 3.12.14 with NumPy 2.3.5, SciPy 1.17.0, requests 2.34.2, opencv-python-headless 5.1.0.95, Tesseract 5.5.0 and pytest 9.2.0. Run from the observatory root. The released context files in data/ must be present.

```sh
# For a new private cache only. Consult source terms and archive rate limits.
python scripts/archive_fetch.py ../raw/archives --source-refresh --gci
python scripts/archive_fetch.py ../raw/archives --replay 3
python scripts/wera_calendar.py ../raw/archives
python scripts/archive_challenge.py ../raw/archives --probe --out ../archive-audit

# Offline replay with the same cached bytes and metadata.
export OMP_THREAD_LIMIT=1
python scripts/archive_validate.py ../raw/archives --out ../archive-audit
python scripts/archive_analysis.py ../raw/archives --out ../archive-audit
python scripts/archive_challenge.py ../raw/archives --out ../archive-audit
python -m pytest -q scripts/test_archives.py
```

**Fifteen tests passed** including evidence keys at year boundaries, duration conversions, short-query confirmation and PNG ledger accounting. Rebuilding from the same private cache in a second output directory reproduced all eight generated CSV and JSON files byte-for-byte. Fresh source requests can change dates, images, charts and HTTP status. Compare hashes before treating a later acquisition as the same dataset.
