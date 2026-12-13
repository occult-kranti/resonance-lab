# Globe asset and use

**Credit NASA Earth Observatory**, Blue Marble Next Generation, Reto Stöckli (NASA Goddard Space Flight Center). The [official product page](https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/) requests this credit for republication. The included [August 2004 imagery with topography and bathymetry](https://assets.science.nasa.gov/dynamicimage/assets/science/esd/eo/images/bmng/bmng-topography-bathymetry/august/world.topo.bathy.200408.3x5400x2700.jpg?w=5400&h=2700&fit=clip) was retrieved unchanged on 13 December 2026 UTC. The 5400 × 2700 JPEG is 905,357 bytes. SHA-256 is `594d132b6110756214ac1927abca0048a8b88f03677e9e3ed1fe4097474ba89f`. It provides illustrative geography only. The display applies a cool palette and fixed shading independent of date and station.

Serve the root over HTTP. Import the native module and mount into a sized container. Supply validated locations in degrees with north and east positive. Provide a separate keyboard-accessible station selector, especially for stations that overlap on the projected globe.

```js
import { mountGlobe } from './globe.js'
const globe = mountGlobe(container, { stations, selected, onSelect, mode: 0 })
globe.select(id)
globe.setMode(2)
// Dispose when replacing the view.
globe.destroy()
```

The callback receives the clicked station ID. Drag or use arrow keys to rotate. Home restores the Europe-centered view. Page Up and Page Down select a station. Tap an overlapping marker again to select its neighbor without shifting the locations. The visible hemisphere uses an orthographic projection. The outer guide ring is enlarged for visibility. Its radius carries no altitude information.

Mode 0 shows geography. A positive integer degree n shows an ideal zonal harmonic, with the axis chosen along Earth's rotation axis for convenience. At latitude φ the scalar is Pₙ(sin φ), a Legendre polynomial normalized to one at the north pole. Mint and amber denote opposite signs at one phase of the standing wave. The color blend uses square-root compression for legibility. Actual fields include multiple orientations, time dependence, propagation losses and source-dependent amplitudes. Marker colors indicate selection independently of the overlay.

Run `node scripts/test-globe.mjs` (Node 24) and `python scripts/smoke-globe.py` (Playwright and Chromium) from the observatory directory.
