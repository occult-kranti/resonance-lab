# Round 5 · Integrated globe review

Tested the locally served observatory at the GitHub Pages base path `/resonance-lab/observatory/`. The native module loads its local NASA texture across navigation. Geometry and SHA-256 checks, including 21,508 visible-point round trips, passed. The [asset credit and model notes](../globe/README.md) describe the projection and the stationary signed harmonic.

## Reproduction

Serve the full website root over HTTP. Use Node 24, Python Playwright and Chromium. Pass the observatory URL with the port used by the server.

```sh
node scripts/test-globe.mjs
node scripts/audit-stations.mjs
python scripts/smoke-globe.py
python scripts/verify-globe-host.py http://127.0.0.1:4191/resonance-lab/observatory/
```

## Browser observations

All three globe routes passed the host checks in five emulated profiles. Each profile used reduced motion.

| CSS viewport | Device scale | Exercise |
| --- | ---: | --- |
| 390 × 844 | 2 | Touch selection of SOUSY in Overview, then nearby Hornsund in Station network |
| 320 × 256 | 4 | Narrow reflow equivalent to a 1280 × 1024 window at 400% zoom |
| 720 × 450 | 2 | Reflow equivalent to a 1440 × 900 window at 200% |
| 1440 × 900 | 1 | Desktop layout |
| 320 × 256 | 4 | Forced colors and keyboard focus |

The page width remained within the viewport. Dense tables can scroll inside their own panels. Tab from the model selector focused the globe with a visible two-pixel outline. The marker test opened the Tomsk record through the directory. Degree 3 and 10 yielded 25.94 and 78.55 Hz in the lossless model. A zero frequency triggered input validation. A 15 Hz peak with a 2 Hz width gave Q = 7.50.

Globe gestures now permit vertical page scrolling and pinch zoom. The physics view describes the ideal field's alternating latitude bands to assistive software and omits shortcuts for station markers. After the host redraw fix, a separate regression check passed in all five profiles. Page Down changed the selected station and retained globe focus. Choosing Sierra Nevada from the station selector returned focus to that selector. Both interactions preserved degree 4, its rendered field and the explanatory legend.

These are Chromium checks with emulated viewports and touch. Physical mobile browsers, assistive software and remote publication require separate verification.
