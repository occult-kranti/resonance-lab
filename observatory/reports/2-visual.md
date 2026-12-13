# Round 2 · Globe geometry and assets

The host serves a prebuilt snapshot. A native ES module loads the unchanged [NASA Earth Observatory image](../globe/README.md) from a same-origin URL relative to the module. The browser projects this image onto a three-dimensional sphere, draws the visible graticule at 15° spacing and suppresses back-facing markers. The image is neither a signal estimate nor a day-night reconstruction. The outer guide ring is schematic. The optional signed zonal harmonic is an ideal model.

The [geometry test](../scripts/test-globe.mjs) passed the source SHA-256 check, sphere axes, hemisphere and off-disc checks. All 21,508 tested visible points round-tripped within 10⁻⁷ degrees, including views centered at a pole and near the date line. The [Playwright smoke test](../scripts/smoke-globe.py) passed headless Chromium with synthetic near and antipodal markers, invalid location rejection, click selection, changing degree, programmatic focus, Home, drag, viewport resize and cleanup. I inspected 430 × 320 renders of the geography and fourth-degree field.

Next checks should verify real station locations and distinguish archival access from station activity. At thumbnail size neighboring stations can overlap. Preserve a text selector outside the canvas. A static harmonic should never be read as a contemporary excitation map.
