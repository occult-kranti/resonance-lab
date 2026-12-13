import { months as showMonths } from './monthly.js'
import {
  $,
  $$,
  state,
  btn,
  choose,
  doc,
  esc,
  icon,
  link,
  loads,
  n,
  panel,
  render,
  save,
  tip,
  title,
} from './ui.js'
import { watchYear } from './annual-live.js'
import { compareAdjacent } from './year-pairs.js'

const fortWindow = '00:00–00:03 UTC'
const acknowledgement =
  'The authors thank I.R. Mann, D.K. Milling and the rest of the CARISMA team for data. CARISMA is operated by the University of Alberta, funded by the Canadian Space Agency.'
const archiveCredit =
  'Archive listings from BGS ©NERC 2026, SGO University of Oulu and ISEE Nagoya.'
const labels = {
  fh: 'Fort Churchill · H',
  fd: 'Fort Churchill · D',
  vn: 'Vernadsky · north–south',
  ve: 'Vernadsky · east–west',
  vf: 'Vernadsky · mode 1',
  sn: 'SOUSY · north–south',
  se: 'SOUSY · east–west',
  sf: 'SOUSY · mode 1',
  sp: 'Sierra Nevada · mode 1',
  nf: 'Nagycenk · vertical electric',
  nc: 'Nagycenk · pattern correlation',
  np: 'Nagycenk · monthly profile',
  hr: 'Hornsund · daily peak',
  tm: 'Tomsk · archived captures',
  gc: 'GCI · public rows',
  ext: 'Station archives · listings',
}
const monthNames = [
  'Jan',
  'Feb',
  'Mar',
  'Apr',
  'May',
  'Jun',
  'Jul',
  'Aug',
  'Sep',
  'Oct',
  'Nov',
  'Dec',
]
const months = monthNames.map((name, i) => ({
  name,
  start: (Date.UTC(2001, i, 1) - Date.UTC(2001, 0, 1)) / 86400000,
}))
const calendar = Array.from({ length: 365 }, (_, i) =>
  new Date(Date.UTC(2001, 0, i + 1)).toISOString().slice(5, 10),
)
const stamp = (i) =>
  calendar[i].slice(3) + ' ' + monthNames[Number(calendar[i].slice(0, 2)) - 1]
const missing = '—'
const decimal = (unit) => ({ Hz: 5, r: 4, dB: 2, pT: 4, pp: 2 })[unit]
const nonleapIndex = (i, row) => i + Number(row.days === 366 && i >= 59)
const allRows = (p) => [...p.signals, ...p.derived, ...p.coverage]

function exportRows(pairs, through) {
  const rows = pairs.flatMap((p) =>
    allRows(p).map((r) => {
      const coverage = r.unit === 'pp'
      return {
        year: p.year,
        next: p.next,
        archive_through: through,
        calendar_days: p.days,
        family: r.kind,
        key: r.key,
        series: r.label,
        unit: coverage ? '%' : r.unit,
        paired_month_days: r.n,
        left_paired: r.pairedLeft,
        right_paired: r.pairedRight,
        change: r.delta,
        change_unit: r.unit,
        change_method: coverage
          ? 'percentage point change on shared statuses'
          : 'median of daily right minus left',
        left_available: r.left.available,
        right_available: r.right.available,
        left_missing: r.left.missing,
        right_missing: r.right.missing,
        left_flagged: r.left.flagged,
        right_flagged: r.right.flagged,
        left_present: r.left.present,
        right_present: r.right.present,
        left_supported: r.left.supported,
        right_supported: r.right.supported,
        left_only: r.onlyLeft,
        right_only: r.onlyRight,
        neither: r.neither,
        both_present: coverage ? r.bothPresent : r.n,
        source:
          'https://occult-kranti.github.io/resonance-lab/observatory/docs/years.md',
      }
    }),
  )
  save('year-pairs-' + pairs[0].year + '-' + pairs.at(-1).next, rows)
}

function table(pair, rows) {
  const cells = rows.map((r) => {
    const coverage = r.unit === 'pp'
    const value = (v, s) => {
      const support = coverage
        ? s.present + ' / ' + s.available + ' known'
        : s.available + (s.available === 1 ? ' day' : ' days')
      const note = s.supported
        ? support +
          (s.flagged ? ' · ' + s.flagged + ' flagged' : '') +
          (s.missing
            ? '<br>' + s.missing + (coverage ? ' unknown' : ' missing')
            : '')
        : 'No series'
      return `<b>${v == null ? missing : n(v, decimal(r.unit)) + (coverage ? '%' : '')}</b><small>${note}</small>`
    }
    const change =
      r.delta == null
        ? missing
        : (r.delta > 0 ? '+' : '') + n(r.delta, decimal(r.unit)) + ' ' + r.unit
    return `<tr><th scope="row">${esc(r.label)}<small>${coverage ? 'Availability on paired days' : r.unit}</small></th><td data-label="${pair.year}">${value(r.pairedLeft, r.left)}</td><td data-label="${pair.next}">${value(r.pairedRight, r.right)}</td><td data-label="Paired days">${r.n}</td><td data-label="Change" class="${r.n ? 'teal' : 'muted'}">${change}</td></tr>`
  })
  return `<table class="pair-table"><thead><tr><th>Series</th><th>${pair.year}</th><th>${pair.next}</th><th>Paired days</th><th>Change</th></tr></thead><tbody>${cells.join('')}</tbody></table>`
}

function findings(pair) {
  const signals = [...pair.signals, ...pair.derived]
  const notes = [
    'Only dates recorded in both years enter the medians. Change is the median of the later reading minus the earlier one on each matched date. Small print gives the count before pairing. A few isolated samples cannot establish a year-long trend.',
    pair.signals.some((r) => r.unit === 'dB') &&
      'Fort Churchill shows mean 7–9 Hz spectral density in dB relative to 1 pT²/Hz for ' +
        fortWindow +
        ' only.',
    pair.derived.length &&
      'Nagycenk r measures pattern correlation. Low-quality dates are excluded from the paired estimates.',
    signals.length &&
      !signals.some((r) => r.n) &&
      'There are no shared dates for these series. No signal change can be estimated.',
  ].filter(Boolean)
  return (
    panel(
      'Matched readings',
      signals.length
        ? table(pair, signals) + '<p>' + notes.join(' ') + '</p>'
        : '<p>No comparable daily measurement or derived series is available for these years.</p>',
      '<span class="sub">Same month and day</span>',
      'pair-stat',
    ) +
    (pair.coverage.length
      ? panel(
          'Archive coverage',
          table(pair, pair.coverage) +
            '<p>Percentages use dates with known status in both years. Counts show days with a record over days with known status. An unexamined day has unknown status and never counts as an absent record. Changes are in percentage points (pp). A missing image or feed row does not establish station downtime.</p>',
          doc('docs/years', 'Sources and method'),
          'pair-stat',
        )
      : '')
  )
}

function tracksFor(db, years) {
  let y = 0
  const out = []
  for (const [key, [name, unit, height]] of Object.entries(db.tracks)) {
    if (years.some((r) => r.tracks.includes(key)))
      out.push({ key, name: labels[key] || name, unit, y, height })
    y += height + 3
  }
  const recent = ['fh', 'fd']
  return {
    tracks: [
      ...out.filter((t) => recent.includes(t.key)),
      ...out.filter((t) => !recent.includes(t.key)),
    ],
    total: y,
  }
}

function inspect(id, row, record, day) {
  if (!row.tracks.includes(id)) return 'Outside series'
  const i = nonleapIndex(day, row),
    val = (k) => record[k]?.[i]
  const fmt = (k, d = 3) => n(val(k), d)
  const band = id[1] === 'n' || id[1] === 'e'
  if (band && (id[0] === 'v' || id[0] === 's')) {
    const station = id[0] === 'v' ? 'VER' : 'SOU'
    return row.spectra[station]?.[i] === '1'
      ? 'Plot available'
      : 'No verified plot'
  }
  if (['vf', 'sf', 'sp'].includes(id)) {
    const site = { vf: 'VER', sf: 'SOU', sp: 'SN' }[id]
    return 'NS ' + fmt(site + 'NS') + ' · EW ' + fmt(site + 'EW') + ' Hz'
  }
  if (id === 'fh' || id === 'fd') {
    const key = id === 'fh' ? 'fchuH' : 'fchuD'
    return val(key) == null
      ? 'No band reading'
      : '7–9 Hz · ' + fmt(key, 2) + ' dB'
  }
  if (id === 'ext')
    return ['esk', 'kil', 'abi', 'ath']
      .map(
        (k) =>
          k.toUpperCase() +
          ' ' +
          (val(k) == null ? missing : val(k) > 0 ? 'yes' : 'no'),
      )
      .join(' · ')
  if (id === 'nc')
    return (
      'Jan ' +
      fmt('jan1') +
      ' · Jul ' +
      fmt('jul1') +
      (val('flag1') === 1 ? ' · flagged' : '')
    )
  if (id === 'np') return 'Monthly profile only'
  if (id === 'tm')
    return (
      'Captures ' +
      fmt('captures', 0) +
      (val('sample') != null ? ' · ' + fmt('sample') + ' Hz' : '')
    )
  if (id === 'gc') return 'Feed rows ' + fmt('feed', 0)
  if (id === 'hr') return fmt('HRNEW') + ' pT'
  if (id === 'nf') return fmt('NCKEz') + ' Hz'
  return 'See annual sheet'
}

// A single 365-day axis. Copy January–February and March–December as separate
// rectangles so neither year's original pixels drift to a different date.
function paint(el, img, row, track, ppd, days) {
  const ctx = el.getContext('2d')
  for (const [i, stop] of [
    [0, Math.min(days, 59)],
    [59, days],
  ]) {
    if (stop <= i) continue
    const w = (stop - i) * ppd
    ctx.drawImage(
      img,
      nonleapIndex(i, row) * ppd,
      track.y,
      w,
      track.height,
      i * ppd,
      0,
      w,
      track.height,
    )
  }
}

function chartHTML(track, years, ppd) {
  const bands = years
    .map((yr, j) => {
      const open = yr.tracks.includes(track.key)
      const label = track.name + ' · ' + yr.year
      return `<div class="pair-band"><span>${yr.year}</span>
        <div class="pair-line">${open ? `<canvas data-side="${j}" aria-label="${esc(label)}" width="${365 * ppd}" height="${track.height}"></canvas>` : '<span>No record</span>'}</div></div>`
    })
    .join('')
  const legend =
    {
      fh: '−25 to 0 dB re 1 pT²/Hz',
      fd: '−25 to 0 dB re 1 pT²/Hz',
      gc: 'Green 24 · amber 0',
      ext: 'Blue means listed',
      nc: '<span class="teal">Jan</span> · <span class="gold">Jul</span>',
      np: '7.7–8.1 Hz',
    }[track.key] ||
    (['sf', 'vf', 'sp'].includes(track.key)
      ? '<span class="teal">NS</span> · <span class="gold">EW</span>'
      : '')
  return `<section class="pair-track" data-key="${esc(track.key)}">
    <div class="row"><h3>${esc(track.name)}</h3><small>${legend ? legend + ' · ' : ''}${esc(track.unit)}</small></div>
    <div class="pair-rows" role="slider" tabindex="0" aria-label="Inspect ${esc(track.name)}" aria-valuemin="1" aria-valuemax="365" aria-valuenow="1" style="--band:${Math.max(25, track.height)}px">${bands}</div></section>`
}

function bindInspection(el, track, years, values, days) {
  const ruler = el.querySelector('.pair-line')
  let pos = 0
  function show(i, event) {
    pos = Math.max(0, Math.min(i, 364))
    const label = [
      stamp(pos) + ' · ' + track.name,
      ...years.map(
        (row) =>
          row.year +
          '   ' +
          (pos >= days
            ? 'Outside comparison'
            : inspect(track.key, row, values[row.year] || {}, pos)),
      ),
    ]
    el.setAttribute('aria-valuenow', pos + 1)
    el.setAttribute('aria-valuetext', label.join(' · '))
    const box = ruler.getBoundingClientRect()
    el.style.setProperty('--cursor', (100 * (pos + 0.5)) / 365 + '%')
    el.classList.add('inspect')
    tip(
      event || {
        clientX: box.x + ((pos + 0.5) / 365) * box.width,
        clientY: box.y,
      },
      label.join('\n'),
    )
  }
  const point = (e) => {
    const box = ruler.getBoundingClientRect()
    if (e.clientX < box.left || e.clientX > box.right) return hide()
    show(Math.floor(((e.clientX - box.left) / box.width) * 365), e)
  }
  function hide() {
    tip()
    el.classList.remove('inspect')
  }
  el.onpointermove = point
  el.onpointerdown = point
  el.onpointerleave = el.onblur = el.onpointercancel = hide
  el.onkeydown = (e) => {
    const dest = {
      Home: 0,
      End: 364,
      ArrowLeft: pos - 1,
      ArrowRight: pos + 1,
      PageUp: pos - 30,
      PageDown: pos + 30,
    }
    if (e.key === 'Escape') hide()
    if (Object.hasOwn(dest, e.key)) {
      e.preventDefault()
      show(dest[e.key])
    }
  }
}

async function strip(row, db, total, signal) {
  const res = await fetch('data/years/strip-' + row.year + '.png', {
    cache: 'no-cache',
    signal,
  })
  if (!res.ok) throw Error('Image unavailable for ' + row.year)
  const img = await createImageBitmap(await res.blob())
  if (img.width !== row.days * db.ppd || img.height !== total) {
    img.close()
    throw Error('Unexpected strip dimensions for ' + row.year)
  }
  return img
}

// Standalone image generated from the two published strips, never from a live
// third-party image. Include attribution and bounds with every download.
function pairPNG(tracks, pair) {
  const width = 2920,
    offset = 164,
    sheet = document.createElement('canvas')
  const has = (key) => tracks.some((t) => t.key === key)
  const notes = [
    'Same dates through ' +
      (pair.days ? stamp(pair.days - 1) : 'no shared dates') +
      '   /   29 February excluded   /   Hatching indicates no usable record or a date outside the comparison.',
    'Source color scales vary. Compare only like measurements. Archive listings and captures do not establish physical signals or downtime.',
    has('fh') &&
      'Fort Churchill · CARISMA induction coils, H and D, ' +
        fortWindow +
        ' per date. Adapted power spectra.  https://data.carisma.ca/',
    has('fh') &&
      'Fort Churchill scale −25 to 0 dB relative to 1 pT²/Hz. Each column samples only the first three minutes of a day.',
    has('fh') && acknowledgement,
    (has('vf') || has('sf') || has('sp')) &&
      'First-mode traces show daily medians. Turquoise marks north–south and amber marks east–west.',
    has('nc') &&
      'Nagycenk pattern traces compare each day with January (turquoise) and July (amber).',
    has('fh') && 'Mann et al. 2008 · doi:10.1007/s11214-008-9457-6',
    (has('vn') || has('sn')) &&
      'Koloskov, Nickolaenko, Yampolsky & Budanov · doi:10.5281/zenodo.5919944 · CC BY 4.0 · Polar chart estimates. SOUSY uses relative height.',
    has('sp') &&
      'Rodríguez-Camacho & Salinas Extremera · doi:10.30827/digibug.78099 · CC BY-NC 4.0 · Noncommercial use only.',
    has('nc') &&
      'Tacza, Bozóki, Sátori & Bór · doi:10.5281/zenodo.19386232 · CC BY 4.0 · January and July template r. Blue marks quality flags.',
    (has('nf') || has('np')) &&
      'Sátori, Bozóki & Prácser · doi:10.5281/zenodo.13220677 · CC BY 4.0 · Nagycenk profile colors span 7.7 to 8.1 Hz.',
    has('hr') &&
      'Németh et al. · doi:10.5281/zenodo.20330408 · CC BY 4.0 · Daily peak from the 11–19 UT window.',
    has('tm') &&
      'Internet Archive · Tomsk sonogram capture inventory. March 2026 sample from Tomsk State University, time zone unresolved.',
    has('gc') &&
      'HeartMath GCI public export · Turquoise indicates 24 rows. Amber indicates none.',
    has('ext') &&
      'Archive listing status · Eskdalemuir, Kilpisjärvi, Abisko and Athabasca.',
    has('ext') && archiveCredit,
    'Adapted summaries and plots · Source notes and permissions at occult-kranti.github.io/resonance-lab/observatory/docs/years.md',
  ].filter(Boolean)
  const size = (t) => 90 + 4 * Math.max(t.height, 25)
  sheet.width = width + offset + 80
  sheet.height =
    230 + notes.length * 39 + tracks.reduce((a, t) => a + size(t), 0)
  const c = sheet.getContext('2d')
  c.fillStyle = '#0e1926'
  c.fillRect(0, 0, sheet.width, sheet.height)
  function print(s, x, y, font = 31, color = '#b6c8da', align = 'left') {
    c.font = font + 'px sans-serif'
    c.fillStyle = color
    c.textAlign = align
    c.fillText(s, x, y, width)
  }
  print(
    'Schumann resonance   /   ' + pair.year + ' – ' + pair.next,
    offset,
    76,
    54,
    '#66e2bf',
  )
  print('RESONANCE OBSERVATORY', width + offset, 73, 35, '#eef5fc', 'right')
  for (const { start, name } of months) print(name, offset + start * 8, 149)
  let y = 170
  for (const t of tracks) {
    print(t.name, offset, y + 35, 36, '#eef5fc')
    print(t.unit, offset + width, y + 35, 32, '#b6c8da', 'right')
    for (let j = 0; j < 2; j++) {
      const h = Math.max(t.height, 25) * 2
      const top = y + 52 + j * (h + 6)
      print(
        String(pair.year + j),
        offset - 20,
        top + h / 2 + 11,
        34,
        j ? '#ffc174' : '#66e2bf',
        'right',
      )
      c.save()
      c.beginPath()
      c.rect(offset, top, width, h)
      c.clip()
      c.fillStyle = '#192738'
      c.fillRect(offset, top, width, h)
      c.strokeStyle = '#2c4053'
      c.lineWidth = 3
      c.beginPath()
      for (let i = -h; i < width; i += 18) {
        c.moveTo(offset + i, top + h)
        c.lineTo(offset + i + h, top)
      }
      c.stroke()
      const line = $(
        '.pair-track[data-key="' + t.key + '"] canvas[data-side="' + j + '"]',
      )
      if (line) c.drawImage(line, offset, top, width, h)
      c.restore()
    }
    y += size(t)
  }
  notes.forEach((s, i) => print(s, offset, y + 33 + i * 39, 29))
  sheet.toBlob((blob) => {
    if (!blob) return
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = `schumann-${pair.year}-${pair.next}.png`
    a.click()
    setTimeout(() => URL.revokeObjectURL(a.href), 2000)
  })
}

export async function yearCompare() {
  const [db, values] = await loads('years/index.json', 'years/values.json')
  const through = db.through || new Date().toISOString().slice(0, 10)
  const pairs = compareAdjacent(db, values, { through })
  if (!pairs.length) throw Error('No adjacent calendar years in the archive.')
  const target = Number(location.hash.split('/')[1])
  const initial = pairs.find((p) => p.year === target) || pairs.at(-1)
  let controller
  const stop = watchYear(() => {
    if (state.page === 'year-compare') state.draw()
  })
  state.clean = () => {
    controller?.abort()
    stop()
    tip()
  }
  const picker = choose(
    'pair-picker',
    'Adjacent years',
    pairs.map((p) => [p.year, p.year + ' → ' + p.next]),
    initial.year,
  )
  const tools = `<div class="pair-actions">
    ${btn('pair-png', icon('download') + ' Pair PNG', 'Download the two-year chart', 'primary')}
    ${btn('pair-csv', icon('download') + ' All pairs CSV', 'Download all comparisons')}
  </div>`
  render(
    title(
      'Compare years',
      pairs.length + ' adjacent pairs · Archive through ' + through,
      tools,
    ) +
      `<section class="panel pair-panel">
      <div class="row">
        <div class="group pair-actions">${btn('pair-prev', icon('chevron-left'), 'Previous pair')}${picker}${btn('pair-next', icon('chevron-right'), 'Next pair')}</div>
        <div class="pair-actions" id="pair-links"></div>
      </div>
      <p class="sub" id="pair-window" role="status"></p>
      <div class="row pair-key">
        <span class="key"><i></i><strong id="pair-left"></strong> upper</span>
        <span class="key"><i style="background:var(--gold)"></i><strong id="pair-right"></strong> lower</span>
        <span class="pair-hatch">No usable record</span>
        <span class="push">${doc('docs/years', 'Read methods')}</span>
      </div>
      <div id="compare-months"></div>
      <p id="pair-loading" class="sub" role="status">Loading annual graphs…</p>
      <div id="pair-graphs"></div>
      <p class="sub" id="pair-notes"></p>
    </section><div id="pair-report"></div>`,
  )
  $('#pair-csv').onclick = () => exportRows(pairs, through)
  const select = $('#pair-picker')
  select.onchange = () => show(pairs[select.selectedIndex])
  $('#pair-prev').onclick = () => show(pairs[select.selectedIndex - 1])
  $('#pair-next').onclick = () => show(pairs[select.selectedIndex + 1])
  function show(p) {
    if (!p) return
    controller?.abort()
    controller = new AbortController()
    const { signal } = controller
    const years = [p.year, p.next].map((y) =>
      db.years.find((r) => r.year === y),
    )
    const { tracks, total } = tracksFor(db, years)
    select.value = p.year
    if (
      location.hash.split('/')[0] === '#year-compare' &&
      (target || p !== initial || location.hash.includes('/'))
    )
      history.replaceState(null, '', '#year-compare/' + p.year)
    $('#pair-prev').disabled = p === pairs[0]
    $('#pair-next').disabled = p === pairs.at(-1)
    $('#pair-left').textContent = p.year
    $('#pair-right').textContent = p.next
    $('#pair-links').innerHTML =
      years.map((y) => link('years/' + y.year, y.year + ' chart')).join('') +
      link('timeline/' + p.year, 'Timeline')
    $('#pair-window').textContent =
      p.days +
      ' shared calendar dates' +
      (p.days < 365 && p.days > 0 ? ' through ' + stamp(p.days - 1) : '') +
      ' · Feb 29 excluded. Point or tap for readings, or focus a track and use the arrow keys.'
    $('#pair-notes').textContent = [
      'The colors inside each graph follow its source scale. Hatching also covers dates after the comparison cutoff.',
      tracks.some((t) => t.key === 'fh') &&
        'Fort Churchill shows CARISMA data for ' + fortWindow + ' per day.',
      tracks.some((t) => t.key === 'vn' || t.key === 'sn') &&
        'Polar spectrum brightness is relative.',
      tracks.some((t) => ['sf', 'vf', 'sp'].includes(t.key)) &&
        'NS and EW mean north–south and east–west.',
      tracks.some((t) => t.key === 'nc') &&
        'Blue ticks indicate low-quality dates.',
      tracks.some((t) => t.key === 'np') &&
        'The Nagycenk profile is a monthly composite.',
      tracks.some((t) => t.key === 'ext') &&
        'Listing rows show Eskdalemuir, Kilpisjärvi, Abisko and Athabasca in order.',
      'Archive listings, captures and feed rows describe public availability.',
      tracks.some((t) => t.key === 'ext') && archiveCredit,
      tracks.some((t) => t.key === 'fh') &&
        acknowledgement + ' Mann et al. 2008, doi:10.1007/s11214-008-9457-6.',
    ]
      .filter(Boolean)
      .join(' ')
    void showMonths($('#compare-months'), years, values, p.days)
    const host = $('#pair-graphs')
    const status = $('#pair-loading'),
      png = $('#pair-png')
    status.hidden = false
    status.textContent = 'Loading annual graphs…'
    png.disabled = true
    host.replaceChildren()
    $('#pair-report').innerHTML = findings(p)
    // Return the shell immediately. The router replaces pending views after 320 ms.
    void drawImages()
    async function drawImages() {
      const images = []
      try {
        await Promise.all(
          years.map(async (row, j) => {
            const img = await strip(row, db, total, signal)
            if (signal.aborted) img.close()
            else images[j] = img
          }),
        )
        if (signal.aborted) return
        host.innerHTML =
          `<div class="pair-months"><div>${months.map((m) => `<span style="left:${(m.start / 365) * 100}%">${m.name}</span>`).join('')}</div></div>` +
          tracks.map((t) => chartHTML(t, years, db.ppd)).join('')
        $$('.pair-track').forEach((el, i) => {
          for (const canvas of el.querySelectorAll('canvas')) {
            const j = Number(canvas.dataset.side)
            paint(canvas, images[j], years[j], tracks[i], db.ppd, p.days)
          }
          bindInspection(
            el.querySelector('.pair-rows'),
            tracks[i],
            years,
            values,
            p.days,
          )
        })
        status.hidden = true
        png.disabled = false
        png.onclick = () => pairPNG(tracks, p)
      } catch (e) {
        if (signal.aborted) return
        controller.abort()
        status.innerHTML =
          'Unable to load the annual strips. The tables below remain available. <button id="retry-pair">Retry</button>'
        $('#retry-pair').onclick = () => show(p)
      } finally {
        images.forEach((img) => img.close())
      }
    }
  }
  show(initial)
}
