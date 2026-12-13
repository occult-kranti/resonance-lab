import {
  $,
  state as s,
  icon,
  btn,
  link,
  doc,
  panel,
  title,
  n,
  pct,
  choose,
  field,
  key,
  metrics,
  table,
  day,
  offset,
  render,
  change,
  click,
  load,
  loads,
  tip,
  plot,
  save,
  download,
} from './ui.js'
import { mountGlobe } from './globe.js'
const gold = '#ffbf74'
const hh = (i) => String(i).padStart(2, '0') + ':00'
function globe(stations, large = false) {
  const el = $('#globe')
  const focus = (id) => {
    s.station = id
    location.hash = '#stations'
    if (s.page === 'stations')
      s.draw().then(() => $('#globe canvas')?.focus({ preventScroll: true }))
  }
  const g = mountGlobe(el, {
    stations,
    selected: s.station,
    onSelect: focus,
    mode: large ? s.stationDegree || 0 : 0,
  })
  s.clean = () => g.destroy()
  change('locate', (id) => {
    s.station = id
    if (large) s.draw().then(() => $('#locate')?.focus({ preventScroll: true }))
    else g.select(id)
  })
  if (large) {
    $('#degree').value = s.stationDegree || 0
    $('#wave').hidden = !s.stationDegree
    change('degree', (v) => {
      s.stationDegree = +v
      g.setMode(+v)
      $('#wave').hidden = v === '0'
    })
  }
}
const locator = (stations) =>
  choose(
    'locate',
    'Focus a station',
    stations.map((x) => [x.id, x.name]),
    s.station,
  )
function heatmap(a, polar) {
  const canvas = $('.heat canvas'),
    ctx = canvas.getContext('2d')
  const im = ctx.createImageData(144, 60)
  const colors = d3
    .scaleLinear()
    .domain([0, 1, 3, 6, 9, 13, 17, 22, 30, 46, 64])
    .range([
      '#091020',
      '#101935',
      '#172972',
      '#174ba0',
      '#127dba',
      '#16c5c0',
      '#68e9bc',
      '#f2e97c',
      '#ff9239',
      '#ffefe1',
      '#fff',
    ])
  a.forEach((v, i) => {
    const { r, g, b } = d3.rgb(colors(v))
    im.data.set([r, g, b, 255], 4 * i)
  })
  ctx.putImageData(im, 0, 0)
  const y = polar ? 100 : 48
  const ticks = (polar ? [0, 25, 50, 75, 100] : [0, 8, 16, 24, 32, 40, 48])
    .map(
      (i) =>
        `<span class="tick y" style="bottom:${(i / y) * 100}%">${i}${polar ? '%' : ''}</span>`,
    )
    .join('')
  canvas.insertAdjacentHTML(
    'afterend',
    ticks +
      [0, 4, 8, 12, 16, 20, 24]
        .map(
          (i) =>
            `<span class="tick x" style="left:${(i / 24) * 100}%;transform:translateX(${i === 0 ? 0 : i === 24 ? -100 : -50}%)">${hh(i)}</span>`,
        )
        .join(''),
  )
  canvas.onpointermove = (e) => {
    const col = Math.min(
        143,
        Math.floor((e.offsetX / canvas.clientWidth) * 144),
      ),
      r = Math.min(59, Math.floor((e.offsetY / canvas.clientHeight) * 60))
    const value = a[r * 144 + col]
    tip(
      e,
      hh(Math.floor(col / 6)).slice(0, 3) +
        (col % 6) +
        '0 UTC  ·  ' +
        n(((59.5 - r) * y) / 60, 1) +
        (polar ? '% plot height' : ' Hz') +
        '\n' +
        (value ? 'Palette index  ' + value + ' / 64' : 'Off scale'),
    )
  }
  canvas.onpointerleave = () => tip()
}
export async function overview(id) {
  const [stations, days, lookup, exclude] = await loads(
    'stations.json',
    'dates.json',
    'spectra/index.json',
    'spectrum-exclusions.json',
  )
  const site = s.probe
  const allowed = days[site].filter((d) => !exclude[site].includes(d))
  const d = s.date,
    y = d.slice(0, 4),
    archive = site === 'VER' ? 'Ver_' + y : 'Sou_' + y
  const ok = allowed.includes(d),
    idx = lookup[archive]?.indexOf(d)
  const [data, bin] = ok
    ? await loads(
        'spectra/' + site + y + '.json',
        'spectra/' + archive + '.bin.gz',
      )
    : [null, null]
  const vs = data?.[d],
    ns = vs?.slice(24),
    ew = vs?.slice(0, 24)
  const prev = allowed.filter((k) => k < d).at(-1),
    next = allowed.find((k) => k > d)
  const pick = `<div class="row"><div class="group">${btn('prev', icon('chevron-left'), 'Previous available plot')}<input aria-label="Observation date UTC" id="date" type="date" min="${allowed[0]}" max="${allowed.at(-1)}" value="${d}">${btn('next', icon('chevron-right'), 'Next available plot')}</div>${btn('export', icon('download') + '<span class="desktop">Export</span>', 'Export hourly frequency CSV')}</div>`
  const controls = `<div class="tools">${choose(
    'probe',
    'Polar archive',
    [
      ['VER', 'Vernadsky · Antarctica'],
      ['SOU', 'SOUSY · Svalbard'],
    ],
    site,
  )}${choose(
    'ch',
    'Magnetic channel',
    [
      ['NS', 'North–south'],
      ['EW', 'East–west'],
    ],
    s.channel,
  )}<span class="push key desktop">${icon('clock')} UTC</span></div>`
  const heat = panel(
    'Magnetic spectrogram',
    controls +
      (site === 'SOU'
        ? '<p>More than 95% of these pixels sit at the bottom of the chart scale. Dark areas can still contain a signal.</p>'
        : '') +
      (ok
        ? `<div class="heat" style="${id === 'spectrum' ? 'min-height:clamp(245px,39vh,500px)' : ''}"><canvas width="144" height="60" role="img" aria-label="Relative ${site} spectrogram on ${d}, high palette values in yellow"></canvas></div><div class="row sub"><span>${site === 'VER' ? 'Frequency (Hz)' : 'Relative height · axis disputed'}</span><div class="key">Low <span class="ramp"></span> High · relative</div></div>`
        : '<p class="note">No verified full-day plot for this date. Use the arrows to reach an available chart.</p>') +
      `<p class="expert foot">Relative palette index from the published logarithmic image. Each block averages chart colors over roughly 10 minutes. The source scale varies. Never infer field strength from brightness.${site === 'SOU' ? ' The SOUSY README gives 30 Hz but plot labels extend to 40 Hz.' : ''}</p>`,
    id === 'overview' ? link('spectrum', 'Expand') : doc('docs/reconstruction'),
    'spectral',
  )
  const network = panel(
    'Station network',
    `<div id="globe"></div><div class="base row">${locator(stations)}<span class="sub">${stations.length} sites</span></div>`,
    link('stations', 'Map'),
    'space',
  )
  render(
    title(
      id === 'overview' ? 'Schumann Resonance' : 'Spectrogram archive',
      'Historical observations · ' +
        day(d) +
        ' UTC' +
        (id === 'overview'
          ? '<span class="obs-shortcuts"><a href="#live">' +
            icon('radio') +
            ' Live monitor</a><a href="#events">' +
            icon('calendar-search') +
            ' Event explorer</a><a href="#years">' +
            icon('calendar-range') +
            ' Yearly charts</a><a href="#recent">Station plots since 2021</a></span>'
          : '<span class="obs-shortcuts"><a href="#years/' +
            y +
            '">' +
            icon('calendar-range') +
            ' Yearly charts</a><a href="#timeline/' +
            y +
            '">' +
            icon('chart-no-axes-combined') +
            ' Full timeline</a><a href="#recent">Station plots since 2021</a><a href="#year-compare">Compare years</a></span>'),
      pick,
    ) +
      (id === 'overview'
        ? '<div class="grid">' + heat + network + '</div>'
        : heat) +
      (ok
        ? panel(
            'First-mode frequency',
            `<div class="row"><div class="split"><span class="big">${n(d3.median(s.channel === 'NS' ? ns : ew))} <small>Hz</small></span><span class="sub">${s.channel} daily median · chart estimate</span></div><div class="legend">${key('North–south')}${key('East–west', gold)}</div></div><div id="freq"></div><div class="foot row"><small>Hourly medians from plotted traces · ${ns.filter((x) => x != null).length + ew.filter((x) => x != null).length}/48 channel hours readable</small>${doc('docs/reconstruction', 'How to read this')}</div>`,
            link('signals', 'Explore signals'),
          )
        : '') +
      `<div class="row sub"><span>Charts adapted from <a href="https://doi.org/10.5281/zenodo.5919944">Koloskov et al. · CC BY 4.0</a> &nbsp; / &nbsp; Earth texture by NASA Earth Observatory</span>${link('library', 'Data provenance')}</div>`,
  )
  if (id === 'overview') globe(stations)
  if (ok) {
    if (bin.length !== lookup[archive].length * 17280)
      throw Error('Unexpected chart size')
    const pos = idx * 17280 + (s.channel === 'EW' ? 8640 : 0)
    heatmap(bin.slice(pos, pos + 8640), site === 'SOU')
    plot(
      'freq',
      ns.map((_, i) => hh(i)),
      [
        ['NS (Hz)', ns],
        ['EW (Hz)', ew, gold],
      ],
      { height: 180 },
    )
  }
  function go(d) {
    if (d) {
      s.date = d
      s.context = d
      s.draw()
    }
  }
  $('#prev').disabled = !prev
  $('#next').disabled = !next
  $('#export').disabled = !ok
  click('prev', () => go(prev))
  click('next', () => go(next))
  change('date', go)
  change('probe', (v) => {
    s.probe = v
    go(
      days[v].includes(d) && !exclude[v].includes(d)
        ? d
        : days[v].filter((k) => !exclude[v].includes(k)).at(-1),
    )
  })
  change('ch', (v) => {
    s.channel = v
    s.draw()
  })
  click('export', () =>
    save(
      site + '-' + d,
      ns.map((v, i) => ({
        station: site,
        date: d,
        hour_utc: i,
        NS_hz: v,
        EW_hz: ew[i],
        method: 'digitized chart median',
        source: 'Koloskov et al. 10.5281/zenodo.5919944 CC BY 4.0',
      })),
    ),
  )
}
export async function stations() {
  const a = await load('stations.json'),
    p = a.find((x) => x.id === s.station) || a[0]
  const list = a.map((t) => [
    btn('loc' + t.id, t.name, 'Go to ' + t.name),
    t.country,
    t.channel,
    t.coverage,
    t.status,
  ])
  render(
    title(
      'Station network',
      'Drag the globe or select a site. Markers describe archive locations.',
      locator(a),
    ) +
      '<div class="grid">' +
      panel(
        'Earth–ionosphere cavity',
        `<div id="globe" style="height:clamp(280px,45vh,570px)"></div><p id="wave" hidden>Ideal zonal spherical harmonic. Mint and gold indicate opposite signs of the normalized field. The outer shell is schematic.</p><p class="sub">NASA Earth Observatory · Arrow keys rotate, Home resets.</p>`,
        choose('degree', 'Cavity model', [
          [0, 'Geography'],
          ...[1, 2, 3, 4, 5, 6].map((i) => [i, 'Model · mode ' + i]),
        ]),
        'space',
      ) +
      panel(
        p.name,
        `<div class="over">${p.country}</div><p class="mono">${p.lat}°, ${p.lon}°</p><h3 class="foot">${p.coverage}</h3><p>${p.channel}</p><p>${p.note}</p><div class="row foot"><a href="${p.source}">Source ${icon('arrow-up-right')}</a>${link('physics', 'Cavity model')}</div>`,
        p.id,
      ) +
      '</div>' +
      panel(
        'Site directory',
        table(
          [
            'Station',
            'Location',
            'Measurement',
            'Archive window',
            'Source type',
          ],
          list,
        ),
        doc('reports/3-visual', 'Location audit'),
      ),
  )
  globe(a, true)
  a.forEach((t) =>
    click('loc' + t.id, () => {
      s.station = t.id
      s.draw().then(() => $('#locate')?.focus({ preventScroll: true }))
      window.scrollTo(0, 0)
    }),
  )
}
export async function signals() {
  const sets = [
    ['NCK', 'Nagycenk · half-hourly'],
    ['SN', 'Sierra Nevada · hourly'],
    ['HRN', 'Hornsund · daily peak'],
    ['TOM', 'Tomsk · A/F/Q sample'],
    ['SNE', 'Sierra Nevada · spectrum'],
    ['HYL', 'Hylaty · spectrum'],
    ['MONTH', 'Nagycenk · monthly profiles'],
  ]
  const id = s.signal || 'NCK',
    m = s.mode || '1',
    dir = s.dir || 'NS'
  const picker = choose('signal', 'Product', sets, id),
    mode = choose(
      'mode',
      'Mode',
      [1, 2, 3].map((k) => [k, 'Mode ' + k]),
      m,
    )
  const tools = [picker],
    graphs = []
  const add = (t, x, l, config = {}) => {
    const tag = 'chart' + graphs.length
    graphs.push([tag, x, l, config])
    return panel(
      t,
      `<div id="${tag}"></div>`,
      l.length > 1
        ? '<div class="legend">' +
            l.map(([name, , color]) => key(name, color)).join('') +
            '</div>'
        : '',
    )
  }
  let body = '',
    about = '',
    extra = ''
  const col = (a, k) => a.map((r) => (r[k] === '' ? null : +r[k]))
  if (id === 'SN' || id === 'NCK' || id === 'HRN') {
    const file = { SN: 'sierra-hourly.csv', NCK: 'nck.csv', HRN: 'hrn.csv' }[id]
    let a = await load(file)
    if (id === 'HRN') {
      const x = a.map((r) => r.date)
      body =
        add('Peak intensity · pT', x, [['East–west', col(a, 'SR_max')]]) +
        add('Lightning flashes · peak count', x, [
          ['MTG', col(a, 'MTG_max_flash'), gold],
        ])
      about =
        'Each daily peak selects a 12-minute bin from 11–19 UT. Only 40 of 357 paired peaks occur in the same bin.'
    } else {
      tools.push(mode)
      if (id === 'SN') {
        const months = [...new Set(a.map((t) => t.timestamp.slice(0, 7)))]
        tools.push(
          choose('ym', 'UTC month', months, s.ym || months[0]),
          choose('orientation', 'Channel', ['NS', 'EW'], dir),
        )
        a = a.filter((r) => r.timestamp.startsWith(s.ym || months[0]))
      }
      const x = a.map((r) => r.timestamp.slice(5, 16).replace('T', ' ')),
        prefix = id === 'SN' ? dir + '_' : ''
      const f = col(a, prefix + 'f' + m),
        amp = col(a, prefix + (id === 'SN' ? 'p' : 'a') + m)
      body =
        add('Peak frequency · Hz', x, [['Frequency', f]]) +
        add(
          id === 'SN'
            ? 'Peak amplitude density · pT/√Hz'
            : 'Amplitude · source units',
          x,
          [['Amplitude', amp, gold]],
        )
      if (id === 'SN')
        body += add('Integrated power · pT²', x, [
          ['6.35–23.75 Hz', col(a, prefix + 'psi'), '#83bffa'],
        ])
      about =
        id === 'SN'
          ? 'Rodríguez-Camacho & Salinas Extremera · CC BY-NC 4.0. Hourly medians require three of six ten-minute fits. Labels are rounded interval centers. Quality deteriorates after February 2017. Blank cells include processing masks.'
          : 'Vertical electric field · 10–20 February 2023 UTC. Source amplitude units unspecified.'
      body =
        metrics([
          [
            'Readable slots',
            f.filter((v) => v != null).length + ' / ' + f.length,
          ],
          ['Median frequency', n(d3.median(f)) + ' Hz'],
          ['Median amplitude', n(d3.median(amp))],
        ]) + body
    }
    extra =
      download(file) +
      ' ' +
      doc('reports/' + (id === 'NCK' ? '2' : '3') + '-physics')
  } else if (id === 'TOM') {
    const { tomsk: t } = await load('archive-summary.json')
    about =
      '28 March 2026 · 415 three-minute samples, 00:00–20:42 source clock. Time zone unverified. The example ends early.'
    body =
      panel(
        'Tomsk · four fitted modes',
        table(
          ['Mode', 'Median Hz', 'Min Hz', 'Max Hz', 'Amplitude¹', 'Median Q'],
          t.modes.map((r) => [
            r.mode,
            n(r.fHz.median),
            n(r.fHz.min),
            n(r.fHz.max),
            n(r.amplitude.median),
            n(r.quality.median),
          ]),
        ) + '<p>¹ Median in the published scale. Q is dimensionless.</p>',
      ) +
      add(
        'Median frequency · Hz',
        t.modes.map((r) => 'F' + r.mode),
        [['Frequency', t.modes.map((r) => r.fHz.median)]],
        { bars: true },
      )
    extra =
      doc('reports/3-archives') +
      ' <a href="https://sos70.ru/?page_id=1079">Original table</a>'
  } else if (id === 'SNE') {
    const a = (await load('welch.csv')).filter(
        (x) => +x.hz >= 1 && +x.hz <= 55,
      ),
      x = a.map((r) => n(r.hz, 2))
    about =
      'One paired segment · 1 January 2015, 00:28:16.929 UTC. Welch estimates from ADC counts. The narrow line near 50 Hz is consistent with mains interference.'
    body =
      add('Power spectral density · dB re 1 count²/Hz', x, [
        ['NS', col(a, 'NS').map((v) => 10 * Math.log10(v))],
        ['EW', col(a, 'EW').map((v) => 10 * Math.log10(v)), gold],
      ]) +
      add(
        'Magnitude-squared coherence · frequency in Hz',
        x,
        [['Coherence', col(a, 'coherence')]],
        { low: 0, high: 1 },
      )
    extra = download('welch.csv') + ' ' + doc('docs/reconstruction')
  } else if (id === 'HYL') {
    const { hylaty: h } = await load('archive-summary.json')
    about =
      'Hylaty · 10 July 2014, 14:00–14:05 UT. Independent receivers at one station. Instrument counts are uncalibrated.'
    body = add(
      'Band means · counts²/Hz',
      h.binCentersHz.map((v) => v + ' Hz'),
      h.channels.map((x, i) => [
        x.device + ' ' + x.axis,
        x.bandMean,
        ['#66e2bf', gold, '#83bffa', '#bd93ff'][i],
      ]),
    )
    extra = doc('reports/3-archives')
  } else {
    const a = await load('nck-monthly.csv')
    const months = [...new Set(a.map((r) => r.month))]
    tools.push(choose('month', 'Month', months, s.month), mode)
    const rows = a.filter((r) => r.month === (s.month || months[0]))
    body = add(
      'Mean frequency by UT hour · Hz',
      rows.map((r) => r.ut),
      [['F' + m, col(rows, 'f' + m)]],
    )
    about =
      'Monthly hour profiles average many days. F1 spans 1994–2014, F2 1994–2009 and F3 2000–2009.'
    extra = download('nck-monthly.csv')
  }
  render(
    title('Signal explorer', about) +
      '<div class="tools">' +
      tools.join('') +
      '</div>' +
      body +
      '<div class="row">' +
      extra +
      '</div>',
  )
  for (const [control, k] of Object.entries({
    signal: 'signal',
    mode: 'mode',
    ym: 'ym',
    orientation: 'dir',
    month: 'month',
  }))
    if ($('#' + control))
      change(control, (v) => {
        s[k] = v
        s.draw()
      })
  graphs.forEach((args) => plot(...args))
}
export async function compare() {
  const [profiles, days, overlap] = await loads(
    'profiles.json',
    'days.json',
    'overlap.csv',
  )
  const year = +(s.compareYear || 2015),
    channel = s.compareChannel || 'NS'
  const x = d3
    .utcDays(new Date(Date.UTC(year, 0)), new Date(Date.UTC(year + 1, 0)))
    .map((d) => d.toISOString().slice(0, 10))
  const lines = ['VER', 'SOU', 'SN'].map((st, i) => {
    const a = days.find(
      (r) =>
        r.station === st &&
        r.channel === channel &&
        r.mode === 1 &&
        r.metric === 'frequency',
    )
    const vals = new Map(a?.dates.filter((r) => r[12]).map((r) => [r[0], r[7]]))
    return [
      st,
      x.map((d) => vals.get(d) ?? null),
      ['#66e2bf', gold, '#83bffa'][i],
    ]
  })
  const cols = Object.keys(profiles).filter(
    (k) => profiles[k].units === '[pT^2/Hz]',
  )
  const c = s.profile || '04/2014',
    keys = Object.keys(profiles.ALB_HNS.values).slice(1)
  const pair = [s.first || 'ALB_HNS', s.second || 'BOU_HNS']
  render(
    title(
      'Compare stations',
      'Match calendar dates and components before comparing the first mode.',
    ) +
      panel(
        'Eligible daily medians · Hz',
        `<div class="row"><div class="legend">${lines.map(([st, a, color]) => key(st + ' · ' + a.filter((v) => v != null).length + ' days', color)).join('')}</div>${choose('channel', 'Channel', ['NS', 'EW'], channel)}</div><div id="cross"></div><p>VER and SOU are chart estimates. SN uses instrument fits. A blank day fails coverage or falls outside the available records.</p>`,
        choose('year', 'Year', d3.range(2013, 2021), year),
      ) +
      panel(
        'First-mode overlap · all years',
        table(
          [
            'Station pair',
            'Channel',
            'Shared slots',
            'Scored',
            'Same sign',
            'Opposite',
            'Both missing',
          ],
          overlap
            .filter((x) => x.lag === '0')
            .map((x) => [
              x.first + ' × ' + x.second,
              x.channel,
              x.acquired,
              x.scored,
              x.same,
              x.opposite,
              x.simultaneous_missing,
            ]),
        ) +
          '<p>Each row counts hours with support in both products. Simultaneous flags can also arise by chance. A shared missing slot does not establish common downtime.</p>',
        download('simultaneous.csv'),
      ) +
      panel(
        'Monthly magnetic profiles · pT²/Hz',
        `<div class="tools">${choose('first', 'Mint line', cols, pair[0])}${choose('second', 'Amber line', cols, pair[1])}</div><div id="prof"></div><p>Average by UT hour. September 2015 to March 2016 is blank in Hornsund NS, while EW is populated. Source processing and calibration differ across sites.</p>`,
        choose('period', 'Month', keys, c),
      ) +
      '<div class="row">' +
      doc('reports/3-visual', 'Profile sources') +
      doc('reports/4-stats', 'Replication checks') +
      '</div>',
  )
  plot('cross', x, lines)
  plot(
    'prof',
    profiles.ALB_HNS.values.Hour.map((t) => n(t, 2) + ' h'),
    pair.map((k, i) => [k, profiles[k].values[c], i ? gold : undefined]),
  )
  for (const [id, k] of Object.entries({
    year: 'compareYear',
    channel: 'compareChannel',
    period: 'profile',
    first: 'first',
    second: 'second',
  }))
    change(id, (v) => {
      s[k] = v
      s.draw()
    })
}
