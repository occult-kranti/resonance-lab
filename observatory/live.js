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

const source = 'https://nckobs.hu/data/sr/'
const image = source + 'SR_dynspec_codemo_latest.png'
const interval = 600000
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
      'Nagycenk, Hungary · Station-hosted daily Schumann resonance chart',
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
        'Station spectrogram & modes',
        `<p id="feed-status" class="sub" role="status">Contacting the observatory…</p>
    <a href="${source}" target="_blank" rel="noopener noreferrer" id="live-chart" aria-label="Open Nagycenk’s original station page in a new tab"><span>Waiting for the station chart…</span></a>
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
    <p class="note">The clock updates every second. We check the station every 10 minutes. Read the date and the last plotted UTC point on the image for observation time. The station can lag behind.</p>`,
        link('stations', 'All sites'),
      ) +
      panel(
        'Reading the chart',
        `<p>The top three panels show frequency bands in two horizontal magnetic channels and the vertical electric field. The lower panels track relative amplitudes and the first three mode frequencies, each with its own scale.</p><p>Blank space ahead of the trace is normal as the UTC day unfolds. Gaps can also reflect processing or connectivity.</p>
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
    if (last && now - last > interval * 2 && !loading && !failed) {
      $('#feed-health').textContent = 'Stale load'
      $('#feed-health').className = 'gold'
    }
  }
  function refresh() {
    if (closed || loading) return
    loading = true
    $('#feed-health').textContent = 'Checking'
    $('#fetch-now').disabled = true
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
      next = now + interval
      $('#fetch-now').disabled = false
      $('#feed-health').textContent = ok
        ? 'Chart loaded'
        : last
          ? 'Stale chart'
          : 'Unavailable'
      $('#feed-health').className = ok ? 'teal' : 'gold'
      if (ok) {
        $('#live-chart').replaceChildren(remote)
        last = now
        $('#last-fetch').textContent = iso(last)
        $('#feed-status').textContent =
          'Original station image · Observation age unverified'
      } else {
        if (!last)
          $('#live-chart').innerHTML = 'Open the original station page ↗'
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
    map.destroy()
  }
  clock()
}
