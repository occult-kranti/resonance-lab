// The public plot is a 600 × 900 raster with 432 columns per UTC day.
// Bounds govern only the viewport. They do not identify valid observations.
export const cadence = 10 * 60_000
const delay = 6 * 60_000
const day = 24 * 60 * 60_000
const width = 432

export const nextCheck = (ms) =>
  (Math.floor((ms - delay) / cadence) + 1) * cadence + delay

export function liveWindow(ms, mode, offset = 0) {
  if (mode === 'original') return null
  // Never assign yesterday's last columns to a new UTC date.
  const slots = Math.floor(((ms % day) - delay) / cadence) - offset
  if (slots < 1) return null
  const end = slots * 10
  const start = mode === 'follow' ? Math.max(0, end - 144) : 0
  // The first source column is an axis stroke. Keep it off the expanded plot.
  const x = Math.max(101, 100 + (start * width) / 1440)
  return { start, end, x, wide: 100 + slots * 3 - x }
}
export const timeLabel = (minutes) => {
  const t = Math.round(minutes)
  return (
    String(Math.floor(t / 60)).padStart(2, '0') +
    ':' +
    String(t % 60).padStart(2, '0')
  )
}

const fields = [
  ['North–south magnetic field', 'H<sub>NS</sub>', 26, 145],
  ['East–west magnetic field', 'H<sub>EW</sub>', 187, 145],
  ['Vertical electric field', 'E<sub>z</sub>', 347, 145],
]
function paint(surface, source, sx, sy, sw, sh, destWidth = sw) {
  surface.width = destWidth
  surface.height = sh
  const ctx = surface.getContext('2d')
  // Draw the remote source for display only. Never read or export its pixels.
  ctx.imageSmoothingEnabled = false
  ctx.drawImage(source, sx, sy, sw, sh, 0, 0, destWidth, sh)
}
function timeAxis(range) {
  return (
    '<div class="live-ticks" aria-hidden="true">' +
    [0, 0.25, 0.5, 0.75, 1]
      .map(
        (p) =>
          '<span style="left:' +
          p * 100 +
          '%">' +
          timeLabel(range.start + p * (range.end - range.start)) +
          '</span>',
      )
      .join('') +
    '</div>'
  )
}

function fieldRow([title, code], index, axis) {
  return `<div class="field-row">
   <div class="row"><h3>${title}</h3><span class="sub">${code} · Hz</span></div>
   <div class="field-body"><div class="field-scale" aria-hidden="true">${[40, 30, 20, 10, 0].map((v) => '<span style="top:' + 100 * (1 - v / 45) + '%">' + v + '</span>').join('')}</div>
   <div class="field-data"><canvas data-field="${index}" aria-label="${title}, 0 to 45 hertz" role="img"></canvas>${axis}</div></div></div>`
}

export function makeViewport(el, image, range) {
  const axis = timeAxis(range)
  el.innerHTML = `<div class="row fitted-header">
  <div><div class="fit-clock">${timeLabel(range.start)} – ${timeLabel(range.end)} <span>UTC</span></div><span class="sub">Estimated viewing window</span></div>
  <div class="plot-date"><span class="sub">Station date</span><canvas aria-label="Date printed on the original chart" role="img"></canvas></div>
 </div>
 <div class="fields">${fields.map((f, i) => fieldRow(f, i, axis)).join('')}</div>
 <div class="row mode-title"><h3>Electric field modes</h3><span class="sub">Station scales</span></div>
 <div class="native-mode"><canvas role="img" aria-label="Relative amplitudes, then frequency of modes one, two and three"></canvas>
 <div class="mode-axis">${axis}</div></div>
 <div class="sub mode-legend"><span>Mode 1 · black</span><span>Mode 2 · blue</span><span>Mode 3 · red</span></div>`
  paint(el.querySelector('.plot-date canvas'), image, 244, 0, 145, 23)
  fields.forEach(([, , y, height], i) => {
    const c = el.querySelector('canvas[data-field="' + i + '"]')
    paint(c, image, range.x, y, range.wide, height, Math.round(range.wide))
  })
  const modes = el.querySelector('.native-mode canvas')
  // Preserve the station's changing vertical scales and aspect of the labels.
  const draw = () => {
    const size = Math.round(modes.getBoundingClientRect().width)
    if (size <= 0) return
    const w = Math.max(394, size)
    const ticks = el.querySelector('.mode-axis')
    ticks.style.marginLeft = (101 * size) / w + 'px'
    ticks.style.marginRight = (67 * size) / w + 'px'
    if (modes.width === w && modes.height === 320) return
    modes.width = w
    modes.height = 320
    const ctx = modes.getContext('2d')
    ctx.imageSmoothingEnabled = false
    ctx.drawImage(image, 0, 500, 101, 320, 0, 0, 101, 320)
    ctx.drawImage(image, range.x, 500, range.wide, 320, 101, 0, w - 168, 320)
    ctx.drawImage(image, 533, 500, 67, 320, w - 67, 0, 67, 320)
  }
  draw()
  const ro = new ResizeObserver(draw)
  ro.observe(modes)
  return () => ro.disconnect()
}
