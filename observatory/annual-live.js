import { load, refreshArchive, day, icon } from './ui.js'
import { cadence, liveWindow, timeLabel } from './live-view.js'

const bgs = 'https://gifs-api.bgs.ac.uk/plots/induction-coil-spectrograms/'
const nck = 'https://nckobs.hu/data/sr/'
const iso = (t) => new Date(t).toISOString().slice(0, 10)
const stamp = () => new Date().toISOString().slice(11, 16) + ' UTC'
export function bgsURL(date, channel = 'North') {
  return bgs + channel + '?date=' + date
}

// Add evidence only. An unavailable or truncated API response never erases
// the last archived plot inventory, and a listing never becomes a reading.
export function mergeListings(previous, dates, year, today) {
  const start = Date.UTC(year, 0, 1)
  if (!Array.isArray(dates)) throw Error('Invalid BGS listing')
  const updates = dates
    .filter(
      (d) =>
        typeof d === 'string' &&
        /^\d{4}-\d\d-\d\d$/.test(d) &&
        d.startsWith(year + '-') &&
        d <= today &&
        Number.isFinite(Date.parse(d)) &&
        iso(d) === d,
    )
    .map((d) => (Date.parse(d) - start) / 86400000)
  if (!updates.length) throw Error('No dated listing')
  const latest = Math.max(...updates)
  const listed = new Set(updates)
  const current = previous.map((v, i) =>
    listed.has(i) ? 1 : i <= latest && v == null ? 0 : v,
  )
  return { current, last: iso(start + latest * 86400000) }
}

function recurring(task, immediate = true) {
  let checked = 0,
    controller,
    stopped = false
  async function tick() {
    if (
      stopped ||
      document.hidden ||
      navigator.onLine === false ||
      controller ||
      Date.now() - checked < cadence - 1000
    )
      return
    checked = Date.now()
    controller = new AbortController()
    const alarm = setTimeout(() => controller?.abort(), 30000)
    try {
      await task(controller.signal)
    } finally {
      clearTimeout(alarm)
      controller = null
    }
  }
  const wake = () => tick()
  const stop = () => {
    stopped = true
    controller?.abort()
    clearInterval(timer)
    document.removeEventListener('visibilitychange', wake)
    window.removeEventListener('online', wake)
  }
  const timer = setInterval(tick, 15000)
  document.addEventListener('visibilitychange', wake)
  window.addEventListener('online', wake)
  if (immediate) tick()
  return stop
}

// Replace the annual products together, only after a newer build validates.
export function watchYear(onChange) {
  return recurring(async (signal) => {
    try {
      const old = await load('years/index.json')
      const r = await fetch('data/years/index.json', {
        cache: 'no-cache',
        signal,
      })
      if (!r.ok) return
      const current = await r.json()
      if (
        !current.through ||
        current.through < old.through ||
        current.years.length < old.years.length ||
        (current.years.at(-1).sha256 === old.years.at(-1).sha256 &&
          current.valuesSHA256 === old.valuesSHA256 &&
          old.through === current.through)
      )
        return
      const newer = await fetch('data/years/values.json', {
        cache: 'no-cache',
        signal,
      })
      if (!newer.ok) return
      const data = await newer.arrayBuffer()
      if (current.valuesSHA256 && globalThis.crypto?.subtle) {
        const digest = new Uint8Array(
          await crypto.subtle.digest('SHA-256', data),
        )
        if (
          Array.from(digest, (b) => b.toString(16).padStart(2, '0')).join(
            '',
          ) !== current.valuesSHA256
        )
          return
      }
      const vals = JSON.parse(new TextDecoder().decode(data))
      if (
        signal.aborted ||
        !current.years.every(
          (row) =>
            vals[row.year] &&
            Object.values(vals[row.year]).every(
              (line) => line.length === row.days,
            ),
        )
      )
        return
      current.revalidated = true
      refreshArchive(current, vals)
      onChange()
    } catch {
      /* Retain the last complete release if offline or publishing. */
    }
  })
}

export function annualPanel() {
  return `<section class="panel year-now" hidden>
    <div class="row"><h2>Nagycenk <span class="sub">Hungary · North–south magnetic field</span></h2><a class="link" href="#live">Open live monitor ${icon('arrow-up-right')}</a></div>
    <div class="annual-nck"><span class="sub">Waiting for the station…</span></div>
    <div class="year-now-axis"></div>
    <div class="row sub"><span class="annual-state" role="status"></span><a href="${nck}" rel="noreferrer" target="_blank">© Széchenyi István Geophysical Observatory ↗</a></div>
    <p class="sub year-feed">Checks every 10 minutes while visible. The chart date and frequency scale come from the station. The live image stays separate from the downloadable Canadian samples.</p>
    <div class="annual-bgs sub" role="status"></div>
  </section>`
}

function stationChart(root, signal) {
  const image = new Image()
  const status = root.querySelector('.annual-state')
  const target = root.querySelector('.annual-nck')
  const axis = root.querySelector('.year-now-axis')
  return new Promise((resolve) => {
    const fail = () => {
      if (root.isConnected && !root.hidden) {
        if (!target.querySelector('canvas,img'))
          target.textContent = 'Station chart unavailable.'
        status.textContent =
          'Check failed at ' +
          stamp() +
          '. ' +
          (target.querySelector('canvas,img')
            ? 'Last loaded image retained.'
            : 'Retrying automatically.')
      }
      image.onload = image.onerror = null
      resolve()
    }
    signal.addEventListener('abort', fail, { once: true })
    image.onerror = fail
    image.onload = () => {
      if (signal.aborted || !root.isConnected || root.hidden) return resolve()
      const window = liveWindow(Date.now(), 'fit')
      if (
        !window ||
        image.naturalWidth !== 600 ||
        image.naturalHeight !== 900
      ) {
        image.alt = 'Original Nagycenk station chart. Check date on plot.'
        target.replaceChildren(image)
        axis.replaceChildren()
      } else {
        // Display only. Cross-origin pixels are never read, exported or rehosted.
        const plot = document.createElement('canvas')
        const w = Math.max(460, Math.min(1200, target.clientWidth))
        plot.width = w
        plot.height = 171
        plot.role = 'img'
        plot.setAttribute(
          'aria-label',
          'Nagycenk, north–south magnetic field, station scale and date. Fitted to today’s elapsed reporting window.',
        )
        const ctx = plot.getContext('2d')
        ctx.imageSmoothingEnabled = false
        ctx.fillStyle = '#fff'
        ctx.fillRect(0, 0, w, 171)
        ctx.drawImage(image, 210, 0, 215, 26, (w - 215) / 2, 0, 215, 26)
        ctx.drawImage(image, 0, 26, 101, 145, 0, 26, 101, 145)
        ctx.drawImage(
          image,
          window.x,
          26,
          window.wide,
          145,
          101,
          26,
          w - 168,
          145,
        )
        ctx.drawImage(image, 533, 26, 67, 145, w - 67, 26, 67, 145)
        target.replaceChildren(plot)
        axis.style.marginLeft = (101 / w) * 100 + '%'
        axis.style.marginRight = (67 / w) * 100 + '%'
        axis.innerHTML = (w < 540 ? [0, 0.5, 1] : [0, 0.25, 0.5, 0.75, 1])
          .map((frac) => '<span>' + timeLabel(frac * window.end) + '</span>')
          .join('')
      }
      status.textContent = 'Image loaded ' + stamp() + ' · Reading time may lag'
      resolve()
    }
    image.referrerPolicy = 'no-referrer'
    image.src =
      nck + 'SR_dynspec_codemo_latest.png?' + Math.floor(Date.now() / 1000)
  })
}

// Patch just the UK listing row on a local copy, never the station signal.
export async function updatedImage(url, row, index, listed, tile = false) {
  const image = new Image()
  image.src = url
  await image.decode()
  const canvas = document.createElement('canvas')
  canvas.width = image.naturalWidth
  canvas.height = image.naturalHeight
  const ctx = canvas.getContext('2d')
  ctx.drawImage(image, 0, 0)
  let y = row.listingTop
  if (tile) {
    y = 0
    for (const [id, [, , height]] of Object.entries(index.tracks)) {
      if (id === 'ext') break
      y += height + 3
    }
  }
  for (let i = 0; i < listed.length; i++) {
    if (listed[i] == null) continue
    ctx.fillStyle = listed[i] ? '#85beff' : '#0a1421'
    ctx.fillRect(
      (tile ? 0 : index.left) + i * index.ppd,
      y,
      index.ppd,
      tile ? 10 : 35,
    )
  }
  return new Promise((resolve, reject) =>
    canvas.toBlob(
      (blob) =>
        blob
          ? resolve(URL.createObjectURL(blob))
          : reject(Error('PNG creation failed')),
      'image/png',
    ),
  )
}

export function followCurrent(panel, year, original, onListing) {
  panel.hidden = false
  let current = original.slice()
  const line = panel.querySelector('.annual-bgs')
  const station = recurring((signal) => stationChart(panel, signal))
  const directory = recurring(async (signal) => {
    try {
      const r = await fetch(bgs + 'North?return_availability_only=true', {
        signal,
        cache: 'no-cache',
        referrerPolicy: 'no-referrer',
      })
      if (!r.ok) throw Error('No response')
      const { current: next, last } = mergeListings(
        current,
        (await r.json()).availability['CH1-North'],
        year,
        iso(Date.now()),
      )
      if (signal.aborted) return
      if (next.some((x, i) => x !== current[i])) await onListing(next)
      if (signal.aborted) return
      current = next
      line.innerHTML =
        'Eskdalemuir · <a href="' +
        bgsURL(last) +
        '" target="_blank" rel="noreferrer">Latest listed UK plot · ' +
        day(last) +
        ' ↗</a> · Checked ' +
        stamp() +
        '. Listings can include blank plots.'
    } catch {
      if (panel.isConnected)
        line.textContent =
          'UK inventory check unavailable. Showing the last saved listings.'
    }
  })
  return () => {
    panel.hidden = true
    station()
    directory()
  }
}
