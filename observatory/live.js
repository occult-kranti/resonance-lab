import {
  $,
  state,
  click,
  btn,
  icon,
  panel,
  render,
  link,
  doc,
  title,
  load,
} from './ui.js'
import { mountGlobe } from './globe.js'
import { cadence, liveWindow, makeViewport, nextCheck } from './live-view.js'

const source = 'https://nckobs.hu/data/sr/'
const image = source + 'SR_dynspec_codemo_latest.png'

const iso = (ms) => new Date(ms).toISOString().replace('T', ' ').slice(0, 19)
const duration = (ms) => {
  const sec = Math.max(0, Math.ceil(ms / 1000))
  return Math.floor(sec / 60) + 'm ' + String(sec % 60).padStart(2, '0') + 's'
}

export async function live() {
  const points = (await load('stations.json')).filter((x) => x.id === 'NCK')
  // Coordinates printed directly on this instrument's current plot.
  const station = { ...points[0], lat: 47 + 38 / 60, lon: 16 + 43 / 60 }
  render(
    title(
      'Live monitor',
      'Nagycenk, Hungary · Station-hosted daily Schumann resonance chart' +
        '<span class="obs-shortcuts"><a href="#years">' +
        icon('calendar-range') +
        ' Yearly charts</a><a href="#timeline">' +
        icon('chart-no-axes-combined') +
        ' Full timeline</a><a href="#recent">Station plots since 2021</a><a href="#year-compare">Compare years</a></span>',
      '<div class="live-actions">' +
        btn(
          'fetch-now',
          icon('refresh-ccw') + ' Check now',
          'Check station for its latest chart',
          'primary',
        ) +
        btn('toggle-auto', 'Pause', 'Pause automatic station checks') +
        '</div>',
    ) +
      '<div class="grid monitor">' +
      panel(
        'Schumann resonance',
        `<div class="row chart-actions">
    <div class="group" role="group" aria-label="Chart time window">
      <button id="fit" title="Fit today’s elapsed reporting window across the chart">Fit today</button>
      <button id="follow" title="Follow the last 2 hours 24 minutes, or less just after midnight">Follow 10×</button>
      <button id="original" title="Full original image from the station">Full day</button>
    </div>
    ${btn('wide-live', icon('maximize-2'), 'Expand chart to full width')}
    </div>
    <p id="feed-status" class="sub" role="status">Contacting the observatory…</p>
    <div id="live-chart"><span>Waiting for the station chart…</span></div>
    <div class="row chart-adjust" hidden>
      <label for="feed-lag">If the chart is delayed</label>
      <select id="feed-lag" aria-label="Shift window end earlier for station delay">
      <option value="0">Auto</option>
      ${[1, 2, 3, 4, 5, 6, 9, 12, 18, 36].map((i) => '<option value="' + i + '">−' + i * 10 + ' min</option>').join('')}
      </select>
    </div>
    <p class="sub">© Széchenyi István Geophysical Observatory · <a href="${source}" rel="noreferrer" target="_blank">Station page ${icon('external-link')}</a></p>`,
        '<span id="feed-health" class="gold">Checking</span>',
      ) +
      `<div class="monitor-info">` +
      panel(
        'Station location',
        `
    <div id="live-map"></div>
    <div class="row sub"><span>${icon('map-pin')} NCK · 47°38′ N, 16°43′ E</span><span>NASA Earth Observatory</span></div>
    <div class="foot"><div class="sub">Current UTC time</div><time id="now-utc"></time><div class="utc-progress"><i></i></div></div>
    <div class="live-rows"><span>Chart loaded (UTC)</span><time id="last-fetch">—</time><span>Since loading</span><time id="fetch-age">—</time><span>Next check</span><time id="next-fetch">—</time></div>
    <p class="note">The clock updates every second. The station chart refreshes here every 10 minutes. Its last reading can lag behind the clock.</p>`,
        link('stations', 'All sites'),
      ) +
      panel(
        'Reading the chart',
        `<p><strong>Fit today</strong> fills the width from midnight to the estimated reporting time. <strong>Follow 10×</strong> tracks the latest 2 hours 24 minutes, or less early in the day. <strong>Full day</strong> shows the station original, including future time.</p><p>The lower plots show relative amplitude and mode frequencies. Zoom enlarges existing columns. Blank intervals may indicate a delay or missing chart data.</p>
    <div class="foot row">${link('events', 'Compare historical events')}${doc('docs/live', 'Feed notes')}</div>`,
      ) +
      panel(
        'Additional station',
        `<p>Tomsk publishes its rolling chart on the operator’s site.</p><p><a href="https://sos70.ru/?page_id=1331" rel="noreferrer" target="_blank">Open Tomsk ${icon('external-link')}</a></p>`,
      ) +
      '</div></div>',
  )
  const map = mountGlobe($('#live-map'), {
    stations: [station],
    selected: 'NCK',
    onSelect: () => map.select('NCK'),
    mode: 0,
  })
  let mode = 'fit',
    current,
    requestedAt,
    previous,
    disposeView = () => {}
  const modes = ['fit', 'follow', 'original']
  const adjust = $('.chart-adjust')
  const showChart = () => {
    for (const name of modes) {
      $('#' + name).classList.toggle('active', name === mode)
      $('#' + name).setAttribute('aria-pressed', String(name === mode))
    }
    if (!current) return
    disposeView()
    disposeView = () => {}
    const target = $('#live-chart')
    const known = current.naturalWidth === 600 && current.naturalHeight === 900
    const hasWindow = known && !!liveWindow(requestedAt, 'fit')
    const holding = known && !hasWindow && mode !== 'original' && !!previous
    const range = known
      ? liveWindow(
          holding ? previous.time : requestedAt,
          mode,
          holding ? 0 : +$('#feed-lag').value,
        )
      : null
    adjust.hidden = mode === 'original' || !hasWindow
    if (range) {
      disposeView = makeViewport(
        target,
        holding ? previous.image : current,
        range,
      )
    } else {
      const a = document.createElement('a')
      a.href = source
      a.target = '_blank'
      a.rel = 'noopener noreferrer'
      a.setAttribute(
        'aria-label',
        'Open Nagycenk’s original station page in a new tab',
      )
      a.append(current)
      target.replaceChildren(a)
    }
    if (!failed)
      $('#feed-status').textContent = holding
        ? 'Previous UTC day · Waiting for today’s first complete interval'
        : range
          ? 'Follows station updates · Last observation time unverified'
          : mode === 'original'
            ? 'Original station image · Observation age unverified'
            : !known
              ? 'Station layout changed · Showing the original chart'
              : !hasWindow
                ? 'Waiting for the first UTC interval · Showing the original chart'
                : 'Delay exceeds today’s elapsed time · Showing the original chart'
  }
  for (const name of modes)
    click(name, () => {
      mode = name
      showChart()
    })
  $('#feed-lag').onchange = showChart
  click('wide-live', () => {
    const wide = $('.monitor').classList.toggle('wide-chart')
    const button = $('#wide-live')
    button.setAttribute('aria-pressed', String(wide))
    button.title = wide ? 'Restore chart width' : 'Expand chart to full width'
    button.setAttribute('aria-label', button.title)
  })
  showChart()
  let closed = false,
    loading = false,
    paused = false,
    last = null,
    next = 0,
    timeout,
    failed = false,
    active
  const clock = () => {
    if (closed || document.hidden) return
    const now = Date.now()
    $('#now-utc').textContent = iso(now)
    $('.utc-progress i').style.width = (now % 86400000) / 864000 + '%'
    $('#fetch-age').textContent = last ? duration(now - last) : '—'
    $('#next-fetch').textContent = paused
      ? 'Paused'
      : loading
        ? 'Checking…'
        : duration(next - now)
    if (!loading && !paused && now >= next) refresh()
    if (last && now - last > cadence * 2 && !loading && !failed) {
      $('#feed-health').textContent = 'Stale load'
      $('#feed-health').className = 'gold'
    }
  }
  function refresh() {
    if (closed || loading) return
    loading = true
    $('#feed-health').textContent = 'Checking'
    $('#fetch-now').disabled = true
    const started = Date.now()
    const remote = new Image()
    active = remote
    remote.alt =
      'Nagycenk UTC spectrograms, vertical electric amplitudes and mode frequencies from the station'
    remote.referrerPolicy = 'no-referrer'
    const finish = (ok) => {
      if (closed || remote !== active) return
      clearTimeout(timeout)
      remote.onerror = remote.onload = null
      active = null
      const now = Date.now()
      loading = false
      failed = !ok
      next = nextCheck(started)
      $('#fetch-now').disabled = false
      $('#feed-health').textContent = ok
        ? 'Chart loaded'
        : last
          ? 'Stale chart'
          : 'Unavailable'
      $('#feed-health').className = ok ? 'teal' : 'gold'
      if (ok) {
        // If an open monitor crosses midnight, keep the most recent usable
        // viewport until a complete interval is expected on the new chart.
        if (liveWindow(started, 'fit')) previous = null
        else if (
          current &&
          current.naturalWidth === 600 &&
          current.naturalHeight === 900 &&
          started - requestedAt < 2 * cadence &&
          liveWindow(requestedAt, 'fit')
        )
          previous = { image: current, time: requestedAt }
        else if (previous && started - previous.time > 3 * cadence)
          previous = null
        current = remote
        requestedAt = started
        last = now
        $('#last-fetch').textContent = iso(last)
        showChart()
      } else {
        if (!last)
          $('#live-chart').innerHTML =
            `<a href="${source}" target="_blank" rel="noreferrer">Open the original station page ↗</a>`
        $('#feed-status').textContent =
          'Station image request failed. ' +
          (last ? 'Showing the previous load. ' : 'No chart available. ') +
          'This does not establish station downtime.'
      }
      clock()
    }
    remote.onload = () =>
      finish(remote.naturalWidth > 0 && remote.naturalHeight > 0)
    remote.onerror = () => finish(false)
    timeout = setTimeout(() => finish(false), 25000)
    remote.src = image + '?' + Math.floor(Date.now() / 1000)
  }
  click('fetch-now', refresh)
  click('toggle-auto', () => {
    paused = !paused
    const btn = $('#toggle-auto')
    btn.textContent = paused ? 'Resume' : 'Pause'
    btn.setAttribute(
      'aria-label',
      (paused ? 'Resume' : 'Pause') + ' automatic station checks',
    )
    clock()
  })
  const timer = setInterval(clock, 1000)
  document.addEventListener('visibilitychange', clock)
  state.clean = () => {
    closed = true
    if (active) {
      active.onerror = active.onload = null
      active.removeAttribute('src')
    }
    clearTimeout(timeout)
    clearInterval(timer)
    document.removeEventListener('visibilitychange', clock)
    disposeView()
    map.destroy()
  }
  clock()
}
