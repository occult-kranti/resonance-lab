# Fitting the live chart to the screen

The station publishes a full UTC day on one sheet. Early in the day most of that sheet is future time. The [Live monitor](https://occult-kranti.github.io/resonance-lab/observatory/#live) magnifies the portion expected to have been plotted. The station's printed date remains visible. Check that date against the clock before interpreting a chart.

- **Fit today** stretches the elapsed reporting window across the available plot width. Each successful load can expand the window.
- **Follow 10×** keeps the latest 2 hours 24 minutes in view. This is one tenth of a full UTC day. Earlier in the day it fits the shorter interval since midnight.
- **Full day** shows the complete original chart with the station's time labels, blank future hours, legends and copyright. Use this to check a boundary or a source delay.
- **Expand** widens the chart on larger screens. Use the delay selector to end the fitted window earlier if the station is behind schedule. The offset stays in effect as the chart updates.

The three spectrograms show north–south and east–west magnetic fields and the vertical electric field against frequency. The lower panels show relative amplitudes and mode frequencies. Each frequency scale belongs to the trace in its own color. The vertical limits can change. The display preserves the source’s vertical mode scales. A magnified raster can show blocky lines, grid marks and clipping. More screen space gives no additional time resolution. No signal is estimated between points, and blank intervals inside the selected time range stay blank.

## What updates and when

The clock and countdown update each second. The browser requests the [current station PNG](https://nckobs.hu/data/sr/SR_dynspec_codemo_latest.png) upon opening this view, then ten minutes apart near minutes 06, 16, 26, 36, 46 and 56 UTC. This schedule is based on observed publication times. It is not guaranteed by the provider. The interval can be shorter immediately after opening or a manual check. The browser stops checks when the tab is hidden or the view is closed. A due check runs when the page becomes visible. Pause suspends automatic checks. Check now requests a fresh URL.

The viewing window is **an estimate**, independent of signal quality. The image host provides no browser-readable station timestamp or pixel access across origins. We observed three additional plot columns per ten-minute interval on 13 December 2026. The rightmost colored column advanced from 120 to 123 to 126 (zero-based) on checks at 01:16, 01:33 and 01:39 UTC. For the 600 × 900 layout, the horizontal axis spans approximately 432 columns from x = 100. We omit the first axis stroke. The estimated end rounds the UTC request time minus six minutes down to a ten-minute boundary. Tick labels round to minutes. Chart colors, grid positions and axes are displayed directly from the image. No full-resolution station samples can be recovered by zooming.

A successful request can return an old or unchanged image. The load time measures transfer, not observation age. If the source falls behind, a fitted view may include blank space. If a download fails or takes more than 25 seconds, the previous view remains with a stale warning. Two missed checks flag an old load. If the image dimensions change, the original chart is shown. Around midnight an open monitor may retain the preceding fitted view with a previous-day label while awaiting the first complete interval. A fresh visit in that period shows the original chart. An empty plot does not establish physical loss of resonance.

## Source and rights

© [Széchenyi István Geophysical Observatory, Nagycenk, Hungary](https://nckobs.hu/data/sr/). The browser displays the station-hosted image via HTTPS without a referrer. This sends the viewer's network address to the station. The site does not store, republish or convert the live image into measured values. The historical February 2023 research series is separate. The map marks the station's printed coordinates on a static [NASA Earth Observatory texture](../globe/README.md). The [Tomsk operator](https://sos70.ru/?page_id=1331) restricts reuse and is linked directly.
