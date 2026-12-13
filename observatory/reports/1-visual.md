# Round 1 · Visualization and architecture

Checked 13 December 2026 UTC. The host uses React 19, Vite with a relative base and an existing simulator. A self-contained static subdirectory keeps the observation views independent of that simulator's idealized outputs. Use a local ES module, a true orthographic sphere with an interactive camera and a separate station selector. Render on demand to canvas, including machines without WebGL. Expose a keyboard path and equivalent text. Distinguish acquired stations from contextual locations using labels as well as markers. Avoid automatic rotation, implicit real-time indicators and any altitude-accurate claims for the ionosphere shell.

| Resource | Outcome | Reuse |
| --- | --- | --- |
| [Blue Marble Next Generation](https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/) · [August 2004, topography and bathymetry](https://assets.science.nasa.gov/dynamicimage/assets/science/esd/eo/images/bmng/bmng-topography-bathymetry/august/world.topo.bathy.200408.3x5400x2700.jpg?w=5400&h=2700&fit=clip) | HTTP 200, 5400 × 2700 JPEG, 905,357 bytes, SHA-256 `594d132b6110756214ac1927abca0048a8b88f03677e9e3ed1fe4097474ba89f` | Reto Stöckli, NASA Goddard. Source's Credits section requests “NASA Earth Observatory” for republication. Recommended base texture, illustrative geography only. |
| [Natural Earth 1:50m land](https://naturalearth.s3.amazonaws.com/50m_physical/ne_50m_land.zip) | HTTP 200, 457,183 bytes, SHA-256 `0b8e670cf80dce9cbebe2a193bc44ba5602758c22e1fa603980553646d7ff162` | [Terms](https://www.naturalearthdata.com/about/terms-of-use/) expressly public domain, suitable for optional coastline tracings. |
| [Earth at Night](https://science.nasa.gov/earth/earth-observatory/earth-at-night/) | Index accessible. Legacy eoimages.gsfc.nasa.gov Black Marble and Blue Marble URLs tested returned 503. | No downloaded night texture. Avoid substitute invented light locations. |

Next check projection at limb, hemisphere occlusion and marker ordering. Use a dimensionless ideal standing wave with angular degree selected by the reader. Its appearance must be distinguishable from observed data.
