import { months } from './monthly.js'
import {
  $,
  $$,
  state,
  load,
  loads,
  panel,
  title,
  esc,
  day,
  choose,
  icon,
  btn,
  render,
  doc,
  tip,
  offset,
  link,
} from './ui.js'
import { watchYear, bgsURL } from './annual-live.js'

const poland = ['2022-01-15', '2023-09-01']
const base = 'https://stdb2.isee.nagoya-u.ac.jp/magne/induction/'
const catPath = 'data/recent/'
const utc = (t) => new Date(t).toISOString().slice(0, 10)
const ext = (url, label) =>
  `<a href="${esc(url)}" target="_blank" rel="noreferrer">${esc(label)} ${icon('external-link')}</a>`
const yOf = (d) => +d.slice(0, 4)
const clock = (s) =>
  [Math.floor(s / 3600), Math.floor(s / 60) % 60, s % 60]
    .map((v) => String(v).padStart(2, '0'))
    .join(':')
const coilCredit =
  'The authors thank I.R. Mann, D.K. Milling and the rest of the CARISMA team for data. CARISMA is operated by the University of Alberta, funded by the Canadian Space Agency.'

function sourceLinks(date, inventory, sgo, isee, bgs) {
  const y = yOf(date)
  const i = (Date.parse(date) - Date.UTC(y, 0, 1)) / 86400000
  const stamp = date.replaceAll('-', '')
  const status = (key, links) =>
    inventory[key]?.[i] === 1
      ? links
      : '<span class="sub">' +
        (inventory[key]?.[i] === 0 ? 'No listing' : 'Outside index') +
        '</span>'
  const nordic = (id) =>
    sgo.pattern
      .replaceAll('{id}', id)
      .replace('{yyyy}', y)
      .replace('{yyyymm}', stamp.slice(0, 6))
      .replace('{yyyymmdd}', stamp)
  const network = isee[y]
  const path = 'FM' + stamp.slice(2) + '_'
  const station = (k) => base + k + '/' + y + '/' + path + k + '_spect.html'
  const more = Object.entries(network?.station.sites || {})
    .filter(([id, dates]) => id !== 'ATH' && dates.includes(date))
    .map(([id]) => ext(station(id), id))
  const wide = network?.network.sites.PWING.includes(date)
    ? ext(
        base + 'all_html/' + y + '/' + path + 'PWING_all_spect_log_V.html',
        'Network overview',
      )
    : ''
  const original = bgs.samples.find((s) => s.url === bgsURL(date))
  const blank = original?.verification.includes('uniform')
  const rows = [
    [
      'Eskdalemuir',
      'UK · 0–50 Hz',
      status(
        'esk',
        ext(bgsURL(date), 'North') + ' ' + ext(bgsURL(date, 'East')),
      ) + (blank ? '<span class="gold">North plot verified blank</span>' : ''),
    ],
    [
      'Kilpisjärvi',
      'Finland · 0–18 Hz',
      status('kil', ext(nordic('kil'), 'Total power')),
    ],
    [
      'Abisko',
      'Sweden · 0–18 Hz',
      status('abi', ext(nordic('abi'), 'Total power')),
    ],
    [
      'Athabasca',
      'Canada · up to 32 Hz',
      status('ath', ext(station('ATH'), 'Station page')),
    ],
  ]
  return `<div class="station-urls">${rows.map(([name, place, links]) => `<div><div><b>${name}</b><small>${place}</small></div><div>${links}</div></div>`).join('')}</div>
    <p class="sub">These links open the provider’s daily chart. A listing can lead to a blank, incomplete or unavailable plot.</p>
    ${more.length || wide ? `<details><summary>ISEE · ${more.length} other station plots</summary><div class="other-stations">${more.join(' ')} ${wide}</div><p class="sub">Frequency limits differ by instrument. Check each axis before identifying a resonance band.</p></details>` : ''}`
}

function sixYears(index, records, source, proof, tomsk, sgo, selected) {
  return `<div class="scroll" tabindex="0"><table class="archive-years"><thead><tr><th>Year</th><th>Native samples</th><th>Eskdalemuir</th><th>Kilpisjärvi</th><th>Abisko</th><th>Athabasca</th><th>Tomsk example</th><th>Next year</th></tr></thead><tbody>${index
    .map(({ year: y }, j) => {
      const rec = records[y]
      const sample = proof.samples.find(
        (x) =>
          x.url.includes('date=' + y + '-') &&
          x.verification.includes('labeled date'),
      )
      const tom = tomsk.examples.find((x) => x.year === y)
      const count = (k) => rec[k]?.filter((x) => x === 1).length || 0
      const listed = (k, url) => (url ? ext(url, count(k) + ' days') : count(k))
      const north = (id) =>
        listed(id, sgo.stations[id].samples.find((r) => yOf(r.date) === y)?.url)
      const ath = source.find((x) => yOf(x.date) === y)
      return `<tr ${y === selected ? 'aria-current="true"' : ''}><th scope="row"><a href="#years/${y}">${y}</a></th><td><a href="#recent/${y}">${count('fchu')} CA${y === 2022 || y === 2023 ? ' + 1 PL' : ''}</a></td><td>${listed('esk', sample?.url)}</td><td>${north('kil')}</td><td>${north('abi')}</td><td>${listed('ath', ath?.source)}</td><td>${tom ? ext(tom.url, tom.mutable ? 'Rolling plot' : tom.printedDates[0].slice(5) + ' – ' + tom.printedDates.at(-1).slice(5)) : '—'}</td><td>${index[j + 1] ? link('year-compare/' + y, 'vs ' + (y + 1)) : '—'}</td></tr>`
    })
    .join('')}</tbody></table></div>
    <p class="sub">Native samples are dated Canadian (CA) and Polish (PL) recordings. Other counts are days listed by the provider. Follow a count to a checked example. Tomsk dates are printed on the chart, in station time. The rolling link changes.</p>`
}

// Numeric input only. All time/frequency coordinates use bin edges. Empty
// cells remain hatched, including bad windows between two valid ones.
function spectrumCanvas(record, channel, canvas, out) {
  const polish = record.station === 'Hylaty'
  const values = record[channel + (polish ? '' : 'map')]
  const rows = values.length,
    columns = values[0].length
  const step = polish ? 0.5 : 0.25,
    sec = polish ? 600 : 10
  const lo = polish ? 4 : -25,
    hi = polish ? 23 : 0
  const unit = polish ? 'count²/Hz' : 'pT²/Hz'
  const palette = d3
    .scaleLinear()
    .domain(
      [1, 3, 6, 9, 13, 17, 22, 30, 40].map(
        (t) => lo + ((t - 1) * (hi - lo)) / 39,
      ),
    )
    .range([
      '#101935',
      '#172972',
      '#174ba0',
      '#127dba',
      '#16c5c0',
      '#68e9bc',
      '#f2e97c',
      '#ff9239',
      '#ffefe1',
    ])
    .clamp(true)
  const size = canvas.clientWidth < 550 ? 848 : 1600
  const W = (canvas.width = size),
    H = (canvas.height = size < 900 ? 665 : 736)
  const left = 80,
    top = 97,
    w = W - left - 34,
    h = H - top - 158
  const ctx = canvas.getContext('2d')
  const write = (
    s,
    x,
    y,
    align = 'left',
    font = 24,
    color = '#b6c8da',
    width = W - 38,
  ) => {
    ctx.textAlign = align
    ctx.fillStyle = color
    ctx.font = font + 'px monospace'
    ctx.fillText(s, x, y, width)
  }
  ctx.fillStyle = '#0a1421'
  ctx.fillRect(0, 0, W, H)
  write(
    (polish ? 'Hylaty · Poland' : 'Fort Churchill · Canada') +
      '  /  ' +
      channel,
    22,
    38,
    'left',
    31,
    '#f1f5f9',
  )
  write(record.date, W - 22, 38, 'right', 26, '#66e2bf')
  write(
    polish
      ? record.date === poland[0]
        ? '20 s sampled every 10 min · assumed UT'
        : '10 min averages · assumed UT'
      : '20 s windows · 10 s steps · UTC',
    22,
    77,
  )
  for (let col = 0; col < columns; col++)
    for (let row = 0; row < rows; row++) {
      const v = values[row][col]
      const x = Math.round((w * col) / columns),
        y = Math.round((h * (rows - 1 - row)) / rows)
      ctx.fillStyle =
        v == null ? ((col + row) % 2 ? '#354358' : '#1e2e41') : palette(v)
      ctx.fillRect(
        left + x,
        top + y,
        Math.round((w * (col + 1)) / columns) - x,
        Math.round((h * (rows - row)) / rows) - y,
      )
    }
  for (let f = 0; f <= rows * step; f += 5)
    write(
      f === rows * step ? f + 'Hz' : f,
      left - 10,
      top + (1 - f / (rows * step)) * h + 8,
      'right',
      22,
    )
  const ticks = polish ? [0, 4, 8, 12, 16, 20, 24] : [0, 4, 8, 12, 16]
  for (const i of ticks) {
    const x = polish ? i / 24 : (i + 0.5) / 17
    const label = polish
      ? String(i).padStart(2, '0') + ':00'
      : clock(10 + i * 10).slice(3)
    write(
      label,
      left + x * w,
      top + h + 33,
      i === 0 ? 'left' : i === ticks.at(-1) ? 'right' : 'center',
      23,
    )
  }
  for (let i = 0; i < 240; i++) {
    ctx.fillStyle = palette(lo + (i / 239) * (hi - lo))
    ctx.fillRect(left + i, top + h + 53, 1, 17)
  }
  write(
    lo + ' to ' + hi + ' dB re 1 ' + unit,
    left + 260,
    top + h + 71,
    'left',
    24,
  )
  if (polish) {
    write(record.metadata.authors + ' · CC0 1.0', 22, H - 42, 'left', 18)
    write(
      record.metadata.doi + ' · Uncalibrated counts',
      22,
      H - 15,
      'left',
      18,
    )
  } else {
    write(coilCredit.split(' CARISMA is')[0], 20, H - 45, 'left', 17)
    write(
      'CARISMA is' +
        coilCredit.split(' CARISMA is')[1] +
        '  doi:10.1007/s11214-008-9457-6',
      20,
      H - 17,
      'left',
      17,
    )
  }
  let col = 0,
    row = Math.floor(7.83 / step)
  function read() {
    const value = values[row][col],
      t = col * sec
    out.textContent =
      clock(t) +
      '–' +
      clock(t + (polish && record.date !== poland[0] ? 600 : 20)) +
      ' · ' +
      (row * step).toFixed(2) +
      '–' +
      ((row + 1) * step).toFixed(2) +
      ' Hz · ' +
      (value == null ? 'No data' : value.toFixed(2) + ' dB re 1 ' + unit)
    canvas.setAttribute('aria-valuetext', out.textContent)
    canvas.setAttribute('aria-valuenow', col)
  }
  canvas.setAttribute('aria-valuemax', columns - 1)
  canvas.onpointermove = (e) => {
    const rect = canvas.getBoundingClientRect()
    const x = (((e.clientX - rect.left) / rect.width) * W - left) / w,
      y = (((e.clientY - rect.top) / rect.height) * H - top) / h
    if (x < 0 || x >= 1 || y < 0 || y >= 1) return tip()
    col = Math.floor(x * columns)
    row = rows - 1 - Math.floor(y * rows)
    read()
    if (e.pointerType === 'mouse') tip(e, out.textContent)
  }
  canvas.onpointerleave = () => tip()
  canvas.onkeydown = (e) => {
    const movement = {
      ArrowLeft: [-1, 0],
      ArrowRight: [1, 0],
      ArrowUp: [0, 1],
      ArrowDown: [0, -1],
    }[e.key]
    if (!movement) return
    e.preventDefault()
    col = Math.min(columns - 1, Math.max(0, col + movement[0]))
    row = Math.min(rows - 1, Math.max(0, row + movement[1]))
    read()
  }
  read()
}

export async function recent() {
  const [db, records, sgo, isee, proof, tomsk, ath, fchu] = await loads(
    'years/index.json',
    'years/values.json',
    ...[
      'sgo-index',
      'isee-index',
      'bgs-proof',
      'tomsk-confirmed',
      'ath-samples',
      'fchu-index',
    ].map((k) => 'recent/' + k + '.json'),
  )
  const years = db.years.filter((r) => r.year >= 2021)
  const last = years.at(-1).year
  const request = location.hash.split('/')[1] || ''
  const selected = years.find((r) => r.year === yOf(request))?.year || last
  const valid =
    /^\d{4}-\d\d-\d\d$/.test(request) &&
    Number.isFinite(Date.parse(request)) &&
    utc(request) === request &&
    yOf(request) === selected
  const local = [...new Set([...Object.keys(fchu), ...poland])].sort()
  const available = local.filter((d) => yOf(d) === selected)
  const date = valid
    ? request
    : poland.find((d) => yOf(d) === selected) ||
      available.at(-1) ||
      selected + '-01-01'
  const row = records[selected]
  const polish = poland.includes(date),
    has = !!fchu[date] || polish
  const ch = polish ? ['NS', 'EW'] : ['H', 'D']
  const file = polish ? date + '.json' : fchu[date]?.product
  const label = polish ? 'Hylaty · Poland' : 'Fort Churchill · Canada'
  const chosen = has ? await load('recent/' + file) : null
  const options = years.map((r) => r.year)
  const current = Number.isFinite(Date.parse(date)) && date > utc(Date.now())
  const unavailable =
    row.fchu?.[(Date.parse(date) - Date.UTC(selected, 0, 1)) / 86400000] === 0
  const fchuOnSameDay = polish && fchu[date]
  const further = location.hash.split('/')[2] === 'FCHU'
  const sample =
    fchuOnSameDay && further
      ? await load('recent/' + fchu[date].product)
      : chosen
  const ca = sample?.station === 'FCHU'
  const channels = ca ? ['H', 'D'] : ch
  const tool = has
    ? `<div class="year-actions"><div class="group" id="source-channel">${channels.map((c) => '<button>' + c + '</button>').join('')}</div><button id="source-png">${icon('download')} PNG</button></div>`
    : ''
  const graph = has
    ? `<canvas class="raw-spectrum" tabindex="0" role="slider" aria-label="Spectral bin. Left and right change time. Up and down change frequency." aria-valuemin="0"></canvas><output class="raw-value"></output>
  <p class="sub">${ca ? sample.windows.H + ' of 17 H windows and ' + sample.windows.D + ' of 17 D windows are usable. Each column spans 20 seconds. Time labels give the center in minutes and seconds. Adjacent windows overlap by half.' : (date === poland[0] ? 'Only the first 20 seconds of each ten-minute interval were sampled.' : 'All 288 five-minute records were used. The binary format is inferred.') + ' The station clock is assumed to use UT. Power is in instrument counts.'} The color ramp clips at the printed limits. Point or use arrow keys for values.</p>
  <div class="row foot">${doc(ca ? 'docs/FCHU' : 'docs/hylaty', 'Signal processing')} <a download href="${catPath + (ca ? fchu[date].product : file)}">Spectral data · JSON</a>${ext(ca ? sample.url : sample.metadata.doi, ca ? 'Original hour' : 'Original dataset')}</div>
  ${fchuOnSameDay ? link('recent/' + date + (ca ? '' : '/FCHU'), ca ? 'See Hylaty on this date' : 'See Fort Churchill on this date') : ''}`
    : `<div class="no-reading"><h3>${current ? 'Future date' : unavailable ? 'Fort Churchill file unavailable' : 'No local spectrum for this date'}</h3><p>${current ? 'No readings have been assigned.' : unavailable ? 'The public file request failed. Other stations may still have observations. No outage is inferred.' : 'Open a listed station chart or select a recorded sample. The absence of a sample in this collection cannot establish an interruption.'}</p></div>`
  render(
    title(
      'Station plots',
      '2021–' + last + ' · Magnetic spectra in the Schumann frequency range',
      `<div class="year-actions"><a class="button" href="#years/${selected}">${icon('calendar-range')} ${selected} chart</a><a class="button" href="#year-compare/${Math.min(selected, last - 1)}">${icon('columns-2')} Compare years</a></div>`,
    ) +
      `<section class="panel source-dates"><div class="row"><div class="year-actions">${choose('source-year', 'Plot year', options, selected)}<div class="group">${btn('source-prev', icon('chevron-left'), 'Previous day')}<input aria-label="Station date" type="date" id="source-date" min="2021-01-01" max="${last}-12-31" value="${date}" required>${btn('source-next', icon('chevron-right'), 'Next day')}</div></div>
    ${choose('source-sample', 'Open recorded sample', [['', 'Choose a recorded sample'], ...local.map((d) => [d, d + ' · ' + (poland.includes(d) ? 'Hylaty' : 'Fort Churchill')])], has ? date : '')}</div>
    <div class="sample-ribbon"><span>Recordings</span>${available.map((d) => `<a aria-current="${date === d}" href="#recent/${d}" title="${day(d)} · ${poland.includes(d) ? 'Hylaty' : 'Fort Churchill'}">${day(d).slice(0, 6)}${poland.includes(d) ? ' PL' : ''}</a>`).join('')}</div></section>
    <div class="raw-grid">${panel(has ? (ca ? 'Fort Churchill · Canada' : label) : 'Local recordings', graph, tool, 'raw-view')}
    ${panel('Original charts', sourceLinks(date, row, sgo, isee, proof), '<span class="sub">' + day(date) + '</span>', 'station-panel')}</div>` +
      '<section class="panel" id="all-months"></section>' +
      panel(
        'Sources by year',
        sixYears(years, records, ath, proof, tomsk, sgo, selected),
        doc('docs/years', 'Coverage and rights'),
        'source-summary',
      ) +
      `<div class="sub raw-credits">${coilCredit} ${ext('https://doi.org/10.1007/s11214-008-9457-6', 'Mann et al. (2008)')} · Hylaty data by Jerzy Kubisz and Janusz Młynarczyk. Plot links from BGS ©NERC, SGO at the University of Oulu, ISEE at Nagoya University and Tomsk mirrors. These broadband spectra can include interference and instrument noise.</div>`,
  )
  void months($('#all-months'), years, records)
  state.clean = watchYear(() => state.draw())
  const jump = (d) => {
    if (d) location.hash = '#recent/' + d
  }
  $('#source-year').onchange = (e) => jump(e.target.value)
  $('#source-sample').onchange = (e) => jump(e.target.value)
  $('#source-date').onchange = (e) => {
    if (e.target.reportValidity()) jump(e.target.value)
  }
  for (const [id, step] of [
    ['prev', -1],
    ['next', 1],
  ]) {
    const el = $('#source-' + id),
      target = offset(date, step)
    el.disabled = yOf(target) < 2021 || yOf(target) > last
    el.onclick = () => jump(target)
  }
  if (!has) return
  const canvas = $('.raw-spectrum')
  let channel
  function draw(c) {
    channel = c
    for (const b of $$('#source-channel button')) {
      b.classList.toggle('active', b.textContent === c)
      b.setAttribute('aria-pressed', String(b.textContent === c))
    }
    spectrumCanvas(sample, c, canvas, $('.raw-value'))
  }
  for (const b of $$('#source-channel button'))
    b.onclick = () => draw(b.textContent)
  draw(channels[0])
  $('#source-png').onclick = () => {
    const a = document.createElement('a')
    a.download = sample.station + '-' + date + '-' + channel + '.png'
    a.href = canvas.toDataURL('image/png')
    a.click()
  }
}
