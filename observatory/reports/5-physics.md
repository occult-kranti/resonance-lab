# Atmospheric physics · publication and checks · 13 December 2026 UTC

The [physics guide](../docs/physics.md) derives the ideal frequencies, waveguide limitations, wavelength, quality factor and fitting conventions. It links measurement examples to the archived numbers. The [16-entry reading list](../data/papers.json) distinguishes inspected methods, abstracts and bibliographic leads. This is a curated list, not a systematic literature review.

## Final correction

The thesis uses inconsistent width terminology. Direct substitution into the three-component amplitude fit resolves it. Treating s as the half-width at half amplitude reproduced the reference center amplitudes with median error below 10⁻⁹ pT/√Hz. Treating it as full width gave median errors above 0.006 pT/√Hz. The exported Q_isolated columns use the derived half-power bandwidth 2s√(√2 − 1). The ratio is for the isolated positive component of a fitted curve. No universal physical lifetime is inferred. The corrected [supplement registry](../data/sierra-fit-source.json) records both error models.

The [separate 3,579,685,616-byte archive](../data/sierra-archive.json) passed MD5, SHA-256 and 96 monthly member checks. The source license is CC BY-NC-ND 3.0. Its fitted records are withheld. The two other Sierra Nevada deposits are CC BY-NC 4.0 and credited in the guide.

## Rebuild from the observatory directory

Use Python 3.12 and a cache outside the public site. Allow about 5 GB of space when including both large supplements. The versions below were used for this run. The central-directory inventory needs the separate Granada script before the sensitivity comparison. The published data already contain that inventory.

```sh
python -m pip install numpy==2.3.5 pandas==2.2.3 scipy==1.17.0 requests==2.34.2 httpx==0.28.1 pytest==9.2.0 tzdata==2026.6
python scripts/station_products.py --cache ../raw/physics
python scripts/physics_study.py
python scripts/sierra.py --cache ../raw/physics
python scripts/sierra_fits.py --cache ../raw/physics
python scripts/sierra_archive.py --cache ../raw/physics
python scripts/granada.py ../raw/director
python scripts/physics_challenge.py
python -m pytest -q tests/test_station_products.py tests/test_sierra.py
```

Thirteen checks passed. The host's AnyIO pytest plug-in produced a deprecation warning. Inputs were checked against published checksums. Rebuilds on a later date will update retrieval metadata. The supplementary archive verification is independent of the signal analysis and can be repeated separately. A separate calendar, statistics and chart pipeline builds the other panels.
