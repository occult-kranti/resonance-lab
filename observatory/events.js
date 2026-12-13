import {
  $,
  $$,
  state as s,
  esc,
  btn,
  icon,
  doc,
  link,
  panel,
  title,
  n,
  pct,
  choose,
  field,
  metrics,
  table,
  day,
  seriesId,
  unit,
  render,
  change,
  click,
  load,
  save,
  download,
  plot,
} from './ui.js'
import { drawDayPlot } from './dayplot.js'
import {
  indexSeries,
  exposure,
  compareDays,
  summary,
  movement,
  atHour,
  status,
  names,
  outcomes,
  mean,
} from './event-model.js'

const pref = {
  category: 'Christian',
  label: 'Christmas',
  series: 3,
  basis: 'greg',
  year: 'span',
  lag: 0,
  match: 'weekly',
  focus: null,
  show: 'all',
  page: 0,
  chart: 'value',
}
const stationNames = {
  VER: 'Vernadsky',
  SOU: 'SOUSY',
  NCK: 'Nagycenk',
  HRN: 'Hornsund',
  SN: 'Sierra Nevada',
}
const measure = {
  frequency: 'frequency',
  peak: 'daily peak',
  psi: 'integrated power',
  amplitude: 'amplitude',
  p: 'amplitude density',
}
const label = (e) =>
  [
    stationNames[e.station],
    e.channel,
    e.mode ? 'M' + e.mode : '',
    measure[e.metric],
    '·',
    unit(e),
  ]
    .filter(Boolean)
    .join(' ')
const pad = (i) => String(i).padStart(2, '0')
const hh = (i) => pad(i) + ':00'
const stamp = (t) => (t ? t.slice(11, 19) : '—')
const signed = (x, p = 4) => (x == null ? '—' : (x > 0 ? '+' : '') + n(x, p))
const delta = (value, k) =>
  k === 0
    ? signed(value, 5)
    : value == null
      ? '—'
      : signed(value * 100, 2) + ' pp'
const rate = (value, k) => (k === 0 ? n(value, 5) : pct(value, 2))
const ykey = (book, i, basis) =>
  String(
    basis === 'greg'
      ? book.dates[i].slice(0, 4)
      : book.calendar[i][basis === 'hijri' ? 4 : 0],
  )
const count = (g, k) => (g ? g[k] : '—')
const tag = (r) =>
  `<span class="event-status ${r.status === 'Flagged' ? 'gold' : r.status === 'No flags' ? 'teal' : 'muted'}">${r.status}</span>`
const noData = (r) => r.base[3] === 1
const gap = (r) => noData(r) || r.g?.[3] > 0 || r.g?.[4] > 0
const groupTests = {
  all: () => true,
  flag: (r) => r.g?.[6] > 0,
  gap,
  none: noData,
  out: (r) => r.status === 'Outside span',
  quiet: (r) => r.status === 'No flags',
  unknown: (r) => r.g && !r.g[12],
}
const choices = [
  ['all', 'All dates'],
  ['flag', 'Any flag'],
  ['gap', 'Any gap in span'],
  ['none', 'No usable data'],
  ['quiet', 'No flags · eligible'],
  ['unknown', 'Limited / unscored'],
  ['out', 'Outside span'],
]
const explain = {
  VER: 'Estimates from plotted first-mode frequency traces. Archive absences include unsupported plots.',
  SOU: 'Estimates from plotted first-mode frequency traces. Archive absences include unsupported plots.',
  SN: 'Hourly medians require at least three valid ten-minute labels. Quality masks can remove readings. Treat later records cautiously.',
  NCK: 'Daily statistics use the 48 half-hour slots. The plot uses hourly medians. Eleven days cannot supply the 20 comparators needed for scoring.',
  HRN: 'One published daily maximum in the 11–19 UTC window. This provides no hourly curve or event-time comparison.',
}
let data, latest
async function unpack(name) {
  return JSON.parse(new TextDecoder().decode(await load(name + '.json.gz')))
}
async function prepare() {
  const [book, days, checks, hrn, dp, hourStudy, flare] = await Promise.all([
    unpack('event-book'),
    unpack('event-days'),
    load('missing-at-flags.csv'),
    load('hrn.csv'),
    load('nck-dpfv.csv'),
    load('event-hours.csv'),
    load('flare-timing.csv'),
  ])
  const params = new URLSearchParams(location.search)
  const preset = book.events.find(
    (e) => e.group === params.get('family') && e.label === params.get('event'),
  )
  if (preset) {
    pref.category = preset.group
    pref.label = preset.label
    pref.focus = params.get('date')
    const idx = Number(params.get('series'))
    if (params.has('series') && Number.isInteger(idx) && days[idx])
      pref.series = idx
    if (['greg', 'chinese', 'hijri'].includes(params.get('basis')))
      pref.basis = params.get('basis')
    if (
      params.get('year') === 'all' ||
      book.dates.some(
        (_, i) => ykey(book, i, pref.basis) === params.get('year'),
      )
    )
      pref.year = params.get('year')
    if (['1', '2', '3', '4'].includes(params.get('lag')))
      pref.lag = +params.get('lag')
    if (params.get('match') === 'nonweekly') pref.match = 'nonweekly'
  }
  const overlap = d3.group(book.records, (x) => x.date)
  return {
    book,
    all: days.map(indexSeries),
    checks,
    hourStudy,
    flare,
    overlap,
    peaks: new Map(hrn.map((x) => [x.date, x.SR_max_ts])),
    profiles: new Map(dp.map((x) => [x.date, x])),
  }
}
function recount(rows) {
  const a = summary(rows)
  return (
    metrics([
      ['Event dates', n(a.dates, 0)],
      ['With readings', n(a.dates_with_readings, 0)],
      ['Flagged dates', a.scored ? n(a.flagged_dates, 0) : '—'],
      [
        'No usable data',
        a.within_span ? n(a.archive_absent + a.no_valid_in_grid, 0) : '—',
      ],
      ['Outside span', n(a.dates - a.within_span, 0)],
      [
        'Missing slots',
        a.expected_slots ? pct(a.missing_slots / a.expected_slots, 2) : '—',
      ],
    ]) +
    `<p>Eligible for signal comparisons · ${a.eligible_dates} dates. Archive absent on ${a.archive_absent} · empty grid on ${a.no_valid_in_grid}. Flagged slots · ${n(a.flagged, 0)} of ${n(a.scored, 0)} scored.</p>`
  )
}
function compareTable(rows) {
  const a = summary(rows)
  return (
    table(
      [
        'Outcome',
        'Matched dates',
        'On target dates',
        'On control dates',
        'Difference',
      ],
      outcomes.map((o, j) => [
        names[j],
        a[o + '_n'],
        rate(a[o + '_target'], j),
        rate(a[o + '_control'], j),
        delta(a[o + '_delta'], j),
      ]),
    ) +
    `<p>Each matched target has equal weight. Rate differences are in percentage points (pp). No usable data includes an absent archive entry or zero valid readings within the series span. Outside dates enter neither denominator. These exploratory comparisons are descriptive. ${link('tests', 'Original adjusted tests')}</p>`
  )
}
function missingPanel(checks) {
  const a = checks.filter((r) => r.scope === 'joint' && r.y_tail === 'both')
  return `<details><summary>When another station flags an anomaly, is data more often missing?</summary>
 <p>Of twelve directional comparisons, six showed more missing hours and six showed fewer. Several gaps overlapped the same long interruption. The comparison uses first-mode frequency in matching components and only overlapping station grids.</p>
 ${table(
   [
     'Missing at',
     'Flag measured at',
     'Component',
     'Missing / flagged',
     'Rate',
     'Missing / unflagged',
     'Rate',
     'Difference (pp)',
   ],
   a.map((r) => [
     r.x_station,
     r.y_station,
     r.channel,
     r.x_missing_flagged + '/' + r.y_flagged,
     pct(r.fraction_flagged, 2),
     r.x_missing_unflagged + '/' + r.y_unflagged,
     pct(r.fraction_unflagged, 2),
     signed(+r.difference_pp, 2),
   ]),
 )}
 <div class="row">${doc('docs/missing-at-flags', 'Timing checks and limitations')}${download('missing-at-flags-hours.csv', 'Overlapping hours')}${download('missing-at-flags.csv', 'All timing controls')}</div></details>`
}
const labelsFor = (r) => r.events.map((e) => e.name).join(' · ') || pref.label
function missingHours(g) {
  if (!g || g[1] === 1 || !g[3]) return ''
  if (!g[2]) return 'All hours'
  return d3
    .range(24)
    .filter((i) => !(g[13] & (1 << i)))
    .map(hh)
    .join(', ')
}
function timesText(g, daily) {
  if (!g?.[5]) return null
  if (!g[6]) return ''
  return daily
    ? 'Daily'
    : d3
        .range(24)
        .filter((i) => (g[15] | g[16]) & (1 << i))
        .map((i) => hh(i) + (g[15] & (1 << i) ? ' high' : ' low'))
        .join(', ')
}
function exportDates(items, book, series) {
  return items.map((r) => {
    const { g, source, d } = r,
      c = book.calendar[r.i],
      a = book.calendar[r.i + pref.lag]
    const result = {
      series: seriesId(series),
      unit: unit(series),
      group: pref.category,
      event: pref.label,
      labels: labelsFor(r),
      event_date: source,
      reported_utc: r.events.map((x) => x.utc || 'unknown').join('|'),
      at_event_hour: pref.lag
        ? ''
        : r.events.map((x) => atHour(g, x.utc) || 'unknown').join('|'),
      chinese_year: c[0],
      chinese_month: c[1],
      chinese_day: c[2],
      leap: c[3],
      hijri_year: c[4],
      hijri_month: c[5],
      hijri_day: c[6],
      lag_days: pref.lag,
      observed_date: d,
      status: r.status,
      expected: g?.[1],
      valid: g?.[2],
      missing: g?.[3],
      invalid: g?.[4],
      unavailable_utc_hours: missingHours(g),
      scored: g?.[5],
      flags: g?.[5] ? g[6] : null,
      flag_times: timesText(g, series.station === 'HRN'),
      median: g?.[7],
      mean: g?.[8],
      min: g?.[9],
      max: g?.[10],
      sd: g?.[11],
      eligible: g?.[12],
      lunar_angle: a[7],
      kp: a[9],
      f107: a[10],
      dst: a[11],
      match: pref.match,
    }
    outcomes.forEach((o, j) => {
      result[o + '_value'] = r.base[j]
      result[o + '_controls'] = r.pairs[j]
        .flatMap((x) => x.slice(0, 2))
        .join('|')
      result[o + '_delta'] = r.effects[j]
    })
    return result
  })
}
function timingNote(group) {
  if (group === 'Solar flares')
    return 'M and X reports use peak UTC when known. Unknown peaks use report dates. Multiple reports on one date count once in date totals. Select the individual peak below.'
  if (['Planetary alignments', 'Conjunctions', 'Oppositions'].includes(group))
    return 'Apparent longitudes as seen from Earth. Cluster onsets use a 12 UTC sample. The daily grid can miss shorter crossings.'
  if (group === 'Number patterns' || group === 'Repeated dates')
    return 'Gregorian UTC dates, with leading zeros for the YYYYMMDD tests. Repeating clock minutes require finer observations than these series provide.'
  if (group === 'Lunar cycle')
    return 'Geocentric lunar phase instants are in UTC. Perigee and apogee refer to extrema in the Earth–Moon distance.'
  if (
    [
      'Hindu',
      'Christian',
      'Jewish',
      'Islamic',
      'Buddhist',
      'Tibetan Buddhist',
      'Chinese',
      'Tithi proxy',
      'Lunar years',
    ].includes(group)
  )
    return 'Nominal local calendar dates are compared with the same Gregorian UTC labels. Sunset, time zone and regional observances can shift a date. Some sources cover only recent years.'
  return 'The event date and the response date may differ when a lag is selected.'
}

export async function events() {
  const { book, all, checks, overlap, peaks, profiles } = (data ??=
    await prepare())
  const series = all[pref.series]
  const options = book.events.filter((e) => e.group === pref.category)
  const event = options.find((e) => e.label === pref.label) || options[0]
  pref.label = event.label
  const exp = exposure(book, event)
  const years = Array.from(
    new Set(book.dates.map((_, i) => ykey(book, i, pref.basis))),
  ).reverse()
  const rows = compareDays(book, series, exp, {
    lag: pref.lag,
    weekly: pref.match === 'weekly',
    filter: (i, d) =>
      pref.year === 'span'
        ? d >= series.start && d <= series.end
        : pref.year === 'all'
          ? book.dates[i] >= '1993-01-01'
          : ykey(book, i, pref.basis) === pref.year,
  })
  const filtered = rows.filter(groupTests[pref.show])
  const latestIndex = filtered.findLastIndex((r) => r.source === pref.focus)
  if (latestIndex < 0)
    pref.focus = (filtered.findLast((r) => r.g?.[2]) || filtered.at(-1))?.source
  const current = filtered.find((r) => r.source === pref.focus)
  const suffix = unit(series)
  const first =
    pref.basis === 'greg'
      ? 'Gregorian'
      : pref.basis === 'hijri'
        ? 'Hijri'
        : 'Chinese'
  const seriesList = all.map((a, i) => [i, label(a)])
  const categories = [...new Set(book.events.map((e) => e.group))]
  const action = btn(
    'event-export',
    icon('download') + ' Dates CSV',
    'Download filtered event dates and control matches',
    'primary',
  )
  const titleText = esc(event.label)
  const tools =
    field(
      'Event family',
      choose('event-family', 'Event family', categories, pref.category),
    ) +
    field(
      'Event',
      choose(
        'event-type',
        'Event',
        options.map((x) => x.label),
        pref.label,
      ),
    ) +
    field(
      'Station, channel and measure',
      choose(
        'event-series',
        'Station, channel and measure',
        seriesList,
        pref.series,
      ),
    ) +
    field(
      'Year system',
      choose(
        'event-basis',
        'Year system',
        [
          ['greg', 'Gregorian'],
          ['chinese', 'Chinese lunisolar'],
          ['hijri', 'Hijri · Saudi'],
        ],
        pref.basis,
      ),
    ) +
    field(
      'Years',
      choose(
        'event-year',
        'Years',
        [['span', 'Series span'], ['all', '1993–2026'], ...years],
        pref.year,
      ),
    ) +
    field(
      'Measure after event',
      choose(
        'event-lag',
        'Measure after event',
        [
          [0, 'Same day'],
          [1, '+1 day'],
          [2, '+2 days'],
          [3, '+3 days'],
          [4, '+4 days'],
        ],
        pref.lag,
      ),
    ) +
    field(
      'Control pairs',
      choose(
        'event-controls',
        'Control pairs',
        [
          ['weekly', '±7, 14, 21, 28 d'],
          ['nonweekly', '±5, 11, 17, 23 d'],
        ],
        pref.match,
      ),
    )
  render(
    title(
      'Event explorer',
      'Compare the signal, flagged readings and data gaps on each event date.',
      action,
    ) +
      panel(
        titleText,
        `<div class="event-filters">${tools}</div><p class="sub">${series.start} – ${series.end} · ${explain[series.station]}</p>` +
          recount(rows) +
          `<p class="expert">${timingNote(pref.category)}</p>`,
        doc('docs/events', 'How to interpret'),
      ) +
      `<div class="row event-jump"><span>Explore dates</span>${choose('event-show', 'Filter dates', choices, pref.show)}<div class="group">${btn('event-prev', icon('chevron-left'), 'Previous event date')}${choose('event-date', 'Selected event date', filtered.length ? filtered.map((r) => [r.source, r.source + ' · ' + r.status]) : [['', 'No dates']], pref.focus)}${btn('event-next', icon('chevron-right'), 'Next event date')}</div><a href="#event-table" id="jump-table">See table ↓</a></div>
 <div id="event-detail" class="block"></div>` +
      panel(
        first + (singleYear() ? ' month comparison' : ' year comparison'),
        `<div id="event-trend"></div><p id="trend-label"></p><details><summary>Values and coverage by period</summary><div id="year-table"></div></details>`,
        choose(
          'event-plot',
          'Annual measure',
          [
            ['value', 'Mean daily median · ' + suffix],
            ['flags', 'Flagged slots (%)'],
            ['missing', 'Missing slots (%)'],
            ['empty', 'No usable data (%)'],
            ['absent', 'Archive absent (%)'],
          ],
          pref.chart,
        ),
      ) +
      panel(
        'Event dates · ' + n(filtered.length, 0),
        `<div id="event-table" tabindex="-1"></div><div class="row"><small>Choose a date to inspect it above. Showing ${esc(choices.find((x) => x[0] === pref.show)[1].toLowerCase())}. Filters here affect the date table and CSV only.</small><div id="page-actions" class="group"></div></div>`,
        '',
        'event-ledger',
      ) +
      panel(
        'Matched comparisons · all selected years',
        compareTable(rows) + missingPanel(checks),
        download('event-summary.csv', 'All series CSV'),
      ) +
      clockStudy(series, data.hourStudy, data.flare) +
      panel(
        'Sources & interpretation',
        `<p>${timingNote(pref.category)}</p><p>The archive has no complete minute-resolution series for 03:33, 11:11, 12:12 or 22:22. A daily or hourly flag cannot resolve those minutes.</p><div class="row foot">${doc('docs/protocol', 'Scoring')}${doc('docs/lunar-years', 'Lunar years')}${doc('docs/calendar-sources', 'Festivals')}${doc('docs/sky-events', 'Flares and geometry')}${link('library', 'Source files')}</div>`,
      ),
  )
  let disposed = false,
    clearPlot = () => {}
  s.clean = () => {
    disposed = true
    clearPlot()
  }
  function update(k, v) {
    pref[k] = v
    if (k === 'category') {
      pref.label = ''
      if (v === 'Lunar years' && pref.basis === 'greg') {
        pref.basis = 'chinese'
        pref.year = 'span'
      }
    }
    if (k === 'basis') pref.year = 'span'
    if (!['show', 'chart', 'match'].includes(k)) pref.show = 'all'
    pref.page = 0
    s.draw()
  }
  for (const [id, k] of Object.entries({
    family: 'category',
    type: 'label',
    series: 'series',
    basis: 'basis',
    year: 'year',
    lag: 'lag',
    controls: 'match',
    show: 'show',
    plot: 'chart',
  }))
    change('event-' + id, (v) =>
      update(k, ['series', 'lag'].includes(k) ? +v : v),
    )
  $('#event-export').disabled = !filtered.length
  click('event-export', () =>
    save(
      'events-' +
        series.station +
        '-' +
        pref.label.replaceAll(/[^\p{L}\d]/gu, '-'),
      exportDates(filtered, book, series),
    ),
  )
  click('jump-table', (e) => {
    e.preventDefault()
    $('#event-table').focus({ preventScroll: true })
    $('.event-ledger').scrollIntoView({ block: 'start' })
  })
  drawYears(rows, book, suffix)
  if ($('#peak-effect')) drawFlare(data.flare, series)

  const reversed = filtered.toReversed()
  function ledger() {
    const chunk = reversed.slice(pref.page * 40, pref.page * 40 + 40)
    const grouped = chunk.map((r) => {
      const g = r.g
      return [
        `<button class="inspect-event ${r.source === pref.focus ? 'active' : ''}" data-occurrence="${r.source}">${r.source}</button>`,
        tag(r),
        ...(pref.lag ? [r.d] : []),
        esc(labelsFor(r)),
        esc(r.events.map((t) => stamp(t.utc)).join(' · ')) || '—',
        esc(
          pref.lag
            ? '—'
            : r.events
                .map((t) => atHour(g, t.utc) || (!g && t.utc ? r.status : '—'))
                .join(' · '),
        ) || '—',
        g ? g[2] + '/' + g[1] : '—',
        count(g, 3),
        g ? pct(g[2] / g[1]) : '—',
        g?.[5] ? g[6] + '/' + g[5] : '—',
        n(g?.[7]),
        n(g?.[9]),
        n(g?.[10]),
        delta(r.effects[0], 0),
        delta(r.effects[2], 2),
        timesText(g, series.station === 'HRN') || '—',
        missingHours(g) || '—',
      ]
    })
    $('#event-table').innerHTML = table(
      [
        'Event UTC date',
        'Result',
        ...(pref.lag ? ['Observed date'] : []),
        'Event',
        'Time UTC',
        'During event hour',
        'Valid',
        'Missing',
        'Coverage',
        'Flags / scored',
        'Median · ' + suffix,
        'Min',
        'Max',
        'Δ median',
        'Δ missing',
        'Flag hours UTC',
        'Unavailable hours UTC',
      ],
      grouped,
    )
    $('#page-actions').innerHTML =
      btn('page-left', icon('chevron-left'), 'Previous table page') +
      `<span>${filtered.length ? pref.page + 1 : 0} / ${Math.ceil(filtered.length / 40)}</span>` +
      btn('page-right', icon('chevron-right'), 'Next table page')
    $('#page-left').disabled = !pref.page
    $('#page-right').disabled = (pref.page + 1) * 40 >= filtered.length
    click('page-left', () => {
      pref.page--
      ledger()
    })
    click('page-right', () => {
      pref.page++
      ledger()
    })
    for (const b of $$('[data-occurrence]'))
      b.onclick = () => {
        select(b.dataset.occurrence)
        $('.event-jump').scrollIntoView({ block: 'start' })
      }
  }
  function select(d) {
    const idx = filtered.findIndex((r) => r.source === d)
    pref.focus = d
    $('#event-date').value = d || ''
    $('#event-prev').disabled = idx <= 0
    $('#event-next').disabled = idx < 0 || idx === filtered.length - 1
    pref.page = idx < 0 ? 0 : Math.floor((filtered.length - idx - 1) / 40)
    ledger()
    const r = filtered[idx]
    clearPlot()
    if (!r) {
      $('#event-detail').innerHTML = panel(
        'No matching dates',
        '<p>This event, year and status combination has no recorded dates. Change the year or event filter to see other records. An absent calendar label does not tell us about station coverage.</p>',
      )
      return
    }
    const draw = async (j = 0) => {
      const token = (latest = Symbol())
      const selectedEvent = r.events[j]
      const instant = pref.lag ? null : selectedEvent?.utc
      clearPlot()
      $('#event-detail').innerHTML = detail(
        r,
        selectedEvent,
        instant,
        book,
        series,
        all,
        overlap,
        profiles,
        peaks,
        j,
      )
      const params = new URLSearchParams({
        family: pref.category,
        event: pref.label,
        series: pref.series,
        date: r.source,
        basis: pref.basis,
        year: pref.year,
        lag: pref.lag,
        match: pref.match,
      })
      $('#day-link').href = '?' + params.toString() + '#events'
      if ($('#pick-instant')) change('pick-instant', (v) => draw(+v))
      for (const b of $$('[data-series]'))
        b.onclick = () => update('series', +b.dataset.series)
      if (!r.g) return
      const plotNode = $('#event-curve')
      try {
        const traces = await trace(pref.series)
        if (disposed || latest !== token || pref.focus !== r.source) return
        const [values, baseline, z] = traces[r.d]
        clearPlot =
          drawDayPlot(plotNode, {
            values,
            baseline,
            z,
            unit: suffix,
            date: r.d,
            instant,
          }) || (() => {})
        $('#event-story').innerHTML = describe(values, z, series, instant, r.g)
        $('#trace-export').disabled = false
        click('trace-export', () =>
          save(
            series.station + '-' + r.d + '-profile',
            values.map((v, i) => ({
              date: r.d,
              series: seriesId(series),
              unit: suffix,
              hour_utc: values.length === 1 ? 'daily' : hh(i),
              value: v,
              baseline: baseline[i],
              robust_z: z[i],
              flag: z[i] == null ? null : Math.abs(z[i]) > 3.5,
            })),
          ),
        )
      } catch (e) {
        if (!disposed && latest === token)
          plotNode.textContent = 'Unable to load this profile. ' + e.message
      }
    }
    draw()
  }
  change('event-date', select)
  click('event-prev', () =>
    select(filtered[$('#event-date').selectedIndex - 1].source),
  )
  click('event-next', () =>
    select(filtered[$('#event-date').selectedIndex + 1].source),
  )
  select(current?.source)
}

let mostRecent
async function trace(index) {
  if (mostRecent?.index === index) return mostRecent.value
  const value = await unpack('traces/' + index)
  mostRecent = { index, value }
  return value
}

function describe(values, z, series, instant, g) {
  const u = unit(series),
    move = movement(values)
  const flags = z
    .map((v, i) =>
      v != null && Math.abs(v) > 3.5
        ? (values.length === 1 ? 'Daily' : hh(i)) +
          ' · ' +
          n(values[i]) +
          ' ' +
          u +
          ' (z ' +
          signed(v, 2) +
          ')'
        : null,
    )
    .filter(Boolean)
  const label = instant && atHour(g, instant)
  const eventNote = label
    ? `<p>At ${stamp(instant)} UTC · <strong>${label}</strong>. ${values.length > 1 ? 'The point summarizes the containing hour.' : ''}</p>`
    : ''
  if (!g[2])
    return '<p class="note">No usable observation on this grid. Whether an anomaly occurred is unknown.</p>'
  const sections = []
  if (missingHours(g))
    sections.push('No hourly reading at ' + missingHours(g) + ' UTC.')
  if (move) {
    const { first, last, net, low, high, biggest } = move
    sections.push(
      `The first available point at ${hh(first[1])} was ${n(first[0])} ${u}. The last at ${hh(last[1])} was ${n(last[0])} ${u} (${signed(net)} ${u}).`,
    )
    sections.push(
      `The hourly low was ${n(low[0])} at ${hh(low[1])} and the high was ${n(high[0])} at ${hh(high[1])}.`,
    )
    if (biggest)
      sections.push(
        `The largest adjacent change was ${signed(biggest[0])} ${u} from ${hh(biggest[1] - 1)} to ${hh(biggest[1])}.`,
      )
  }
  const note = !g[5]
    ? 'Insufficient comparison data to score anomalies.'
    : !g[12]
      ? 'Too few scored hours for a whole-day comparison.'
      : !flags.length
        ? 'No threshold crossings in the scored observations.'
        : ''
  const alerts = flags.length
    ? `<p class="gold">Flagged observations · ${flags.join(' · ')}</p>`
    : ''
  return (
    eventNote +
    (sections.length ? '<p>' + sections.join(' ') + '</p>' : '') +
    alerts +
    (note ? '<p>' + note + '</p>' : '')
  )
}

function detail(r, e, instant, book, series, all, overlap, profiles, peaks, j) {
  const { g, d } = r
  const a = book.calendar[r.i + pref.lag],
    c = book.calendar[r.i],
    daily = series.station === 'HRN',
    u = unit(series)
  const other = overlap.get(d) || []
  const measureDay = pref.lag ? day(r.source) + ' → ' + day(d) : day(d)
  const eventLabel = e?.name || pref.label
  const item = [
    e?.region,
    e?.estimated ? 'Estimated civil label' : null,
    e?.tithi ? 'Tithi ' + e.tithi : null,
    e?.utc ? stamp(e.utc) + ' UTC' : null,
    e?.km ? n(e.km, 0) + ' km' : null,
    e?.quality,
    e?.source,
  ]
    .filter(Boolean)
    .map(esc)
    .join(' · ')
  const when = e?.class
    ? `<p>${stamp(e.startUTC)} to ${stamp(e.endUTC)} UTC · ${e.utc ? 'Peak ' + stamp(e.utc) + ' UTC' : 'No reliable peak time'} · report ${esc(e.reportDate)} · ${esc(e.observatory)}</p>`
    : ''
  const cluster =
    e?.arcDeg != null
      ? `<p>Arc at onset ${n(e.arcDeg, 2)}° · ${e.days} noon samples through ${e.lastDate}. Narrowest arc ${n(e.minArcDeg, 2)}° on ${e.tightestDate}.</p>`
      : ''
  const namesAtTime =
    r.events.length > 1
      ? field(
          'Event on this date',
          choose(
            'pick-instant',
            'Event on this date',
            r.events.map((t, k) => [k, t.name + ' · ' + stamp(t.utc)]),
            j,
          ),
        )
      : ''
  const legend = tag(r)
  const dailyTitle = daily ? 'Daily peak' : 'Hourly profile'
  const coverage = g
    ? `<p>${g[2]} of ${g[1]} valid · ${g[3]} missing · ${g[4]} invalid · ${g[5]} scored ${daily ? 'daily values' : 'hours'}. ${daily && peaks.get(d) ? 'Reported peak ' + stamp(peaks.get(d)) + ' UTC.' : ''}</p>`
    : r.status === 'Outside span'
      ? '<p class="note">This date falls outside the selected series. No data here can establish a reading or a gap. Check other stations below.</p>'
      : '<p class="note">No usable archive entry for this date within the series. The cause and the signal are unknown.</p>'
  const readings = g
    ? metrics([
        ['Median · ' + u, n(g[7])],
        ['Mean', n(g[8])],
        ['Min / max', n(g[9]) + ' / ' + n(g[10])],
        ['Flags', g[5] ? String(g[6]) : '—'],
      ])
    : ''
  const contextual = `<div class="event-info"><h3>${esc(eventLabel)}</h3>${namesAtTime}<p>${item}</p>${when}${cluster}
 <dl><dt>Chinese date</dt><dd>${c[0]} · ${c[3] ? 'leap ' : ''}${c[1]}/${c[2]}</dd><dt>Hijri date</dt><dd>${c[4]} AH · ${c[5]}/${c[6]}</dd></dl>
 <p class="sub">On ${d} UTC</p>
 <dl><dt>Lunar angle · noon</dt><dd>${n(a[7], 1)}°</dd><dt>Moon distance</dt><dd>${n(a[8], 0)} km</dd><dt>Max Kp</dt><dd>${n(a[9], 2)}</dd><dt>F10.7 · sfu</dt><dd>${n(a[10], 1)}</dd><dt>Dst · nT</dt><dd>${n(a[11], 1)}</dd></dl>
 <p>${other.length ? other.map((o) => esc(o.name) + (o.utc ? ' ' + stamp(o.utc) : '')).join(' · ') : 'No additional calendar labels.'}</p>
 <div class="foot">${doc('reports/2-space', 'Units and sources')}</div></div>`
  const ctrls = table(
    ['Outcome', 'Target', 'Control mean', 'Difference', 'Control dates (UTC)'],
    outcomes.map((o, k) => [
      names[k],
      rate(r.base[k], k),
      rate(r.references[k], k),
      delta(r.effects[k], k),
      r.pairs[k].map((p) => p[0] + ' & ' + p[1]).join('<br>') || '—',
    ]),
  )
  const cross = all.map((other, i) => {
    const x = other.grid.get(d)
    return [
      `<button data-series="${i}" class="${i === pref.series ? 'active' : ''}">${esc(seriesId(other))}</button>`,
      status(other, d),
      atHour(x, instant) || '—',
      x ? x[2] + '/' + x[1] : '—',
      x?.[5] ? x[6] + '/' + x[5] : '—',
      n(x?.[7]),
      unit(other),
      timesText(x, other.station === 'HRN') || '—',
    ]
  })
  const support = all
    .filter((x) => x.metric === 'frequency' && x.mode === 1)
    .map((x) => {
      const a = x.grid.get(d)
      return x.station + ' ' + x.channel + ' ' + (a ? a[2] + '/' + a[1] : '—')
    })
    .join(' · ')
  const profile = profiles.get(d)
  const extra = profile
    ? `<p>Nagycenk also reports daily shape correlations for January and July reference profiles. Mode 1 · ${n(profile.jan1)}, ${n(profile.jul1)} (quality flag ${profile.flag1}). Mode 2 · ${n(profile.jan2)}, ${n(profile.jul2)} (quality flag ${profile.flag2}). These coefficients have no frequency units.</p>`
    : ''
  return (
    `<div class="grid event-inspector">` +
    panel(
      measureDay + ' · ' + dailyTitle,
      `<p>${esc(label(series))} · UTC</p>` +
        readings +
        coverage +
        (g
          ? `<div id="event-curve" aria-label="Signal for ${d}">Reading the archive…</div><div id="event-story"></div><div class="row foot"><span class="sub">${daily ? 'Nearby days' : 'Same hour'} ±28 days · flag if |z| > 3.5</span><button id="trace-export" disabled>${icon('download')} Profile CSV</button></div>`
          : '') +
        `<details><summary>Matched dates and differences</summary>${ctrls}</details>`,
      legend,
    ) +
    panel('Event context', contextual) +
    '</div>' +
    `<div class="panel event-cross"><div class="row"><h2>Station coverage · ${d}</h2><a id="day-link" class="link">Link to date ${icon('arrow-up-right')}</a></div>
 <p>First-mode frequency · valid / expected</p><p class="mono">${support}</p>
 <details><summary>Compare all 25 series and event-hour results</summary>${table(['Choose series', 'Day status', 'Event hour', 'Valid', 'Flags / scored', 'Median', 'Unit', 'UTC flags'], cross)}${extra}<p>Series from a single site can share instruments. A day label with no UTC instant cannot be matched to a specific hour.</p></details></div>`
  )
}

const singleYear = () => !['span', 'all'].includes(pref.year)
function drawYears(rows, book, suffix) {
  function month(r) {
    const c = book.calendar[r.i]
    return pref.basis === 'greg'
      ? r.source.slice(5, 7)
      : pref.basis === 'hijri'
        ? pad(c[5])
        : pad(c[1]) + (c[3] ? 'L' : '')
  }
  const byYear = d3.group(rows, (r) =>
    singleYear() ? month(r) : ykey(book, r.i, pref.basis),
  )
  const yearKeys = [...byYear.keys()].map(Number)
  if (!yearKeys.length) {
    $('#event-trend').textContent = 'No events in the selected period.'
    return
  }
  const dates = singleYear()
    ? d3
        .range(1, 13)
        .flatMap((m) =>
          pref.basis === 'chinese' &&
          book.calendar.some(
            (c) => String(c[0]) === pref.year && c[1] === m && c[3],
          )
            ? [pad(m), pad(m) + 'L']
            : [pad(m)],
        )
    : d3.range(d3.min(yearKeys), d3.max(yearKeys) + 1).map(String)
  const years = dates.map((y) => summary(byYear.get(y) || []))
  const vals = years.map((a, i) => {
    const rows = byYear.get(dates[i]) || []
    return {
      value: mean(rows.map((r) => r.base[0]).filter((v) => v !== null)),
      flags: a.scored ? (100 * a.flagged) / a.scored : null,
      missing: a.expected_slots
        ? (100 * a.missing_slots) / a.expected_slots
        : null,
      empty: a.within_span
        ? (100 * (a.no_valid_in_grid + a.archive_absent)) / a.within_span
        : null,
      absent: a.within_span ? (100 * a.archive_absent) / a.within_span : null,
    }
  })
  const level = pref.chart === 'value'
  const legend = $('#event-plot').selectedOptions[0].text
  plot(
    'event-trend',
    dates,
    [[legend, vals.map((x) => x[pref.chart]), level ? '#66e2bf' : '#ffbf74']],
    {
      height: 180,
      bars: !level,
      format: (v) =>
        v == null ? '—' : n(v, level ? 4 : 2) + (level ? ' ' + suffix : '%'),
    },
  )
  $('#trend-label').textContent =
    (singleYear()
      ? 'Months follow the event date. L marks a leap month. '
      : 'Years follow the event date. ') +
    (level
      ? 'Each eligible daily median has equal weight.'
      : 'Slot rates use recorded grids. Day rates use dates inside the series span.') +
    ' Empty periods can reflect absent events or no observations.'
  $('#year-table').innerHTML = table(
    [
      singleYear() ? 'Month' : 'Year',
      'Dates',
      'Readings',
      'Archive absent',
      'Grid empty',
      'Outside',
      'Eligible',
      'Flag days',
      'Flags / scored',
      'Missing / expected',
      'Median mean · ' + suffix,
    ],
    years.map((a, i) => [
      dates[i],
      a.dates,
      a.dates_with_readings,
      a.archive_absent,
      a.no_valid_in_grid,
      a.dates - a.within_span,
      a.eligible_dates,
      a.scored ? a.flagged_dates : '—',
      a.scored ? a.flagged + '/' + a.scored : '—',
      a.expected_slots ? a.missing_slots + '/' + a.expected_slots : '—',
      n(vals[i].value, 4),
    ]),
  )
}

function clockStudy(series, results, flare) {
  const id = seriesId(series)
  const selection = results.filter(
    (r) => r.series === id && r.event === pref.label && r.design === pref.match,
  )
  if (!selection.length) return ''
  const a = selection[0]
  const group = selection.map((r, i) => [
    ['Reading', 'Flagged', 'Missing on grid', 'No reading', 'Archive absent'][
      i
    ],
    r.eligible,
    r.matched,
    r.years,
    rate(r.target, i),
    rate(r.control, i),
    r.effect === '' ? '—' : delta(+r.effect, i),
    r.lower === '' ? '—' : delta(+r.lower, i) + ' to ' + delta(+r.upper, i),
    n(r.holm, 5),
  ])
  const peak =
    pref.label === 'All M and X flares' &&
    series.mode === 1 &&
    series.metric === 'frequency' &&
    flare.some(
      (r) => r.station === series.station && r.channel === series.channel,
    )
  const testNote =
    pref.label === 'New Moon'
      ? doc('docs/moon-timing', 'New Moon timing checks')
      : doc('docs/event-hours', 'Timing checks')
  return panel(
    'Event hours · full archive',
    `
 <p>Separate same-hour analysis · ${esc(pref.label)} · ${series.start} – ${series.end} · ${pref.match} controls. This table always uses the event hour across the full series, independent of year and day-lag filters.</p>
 ${metrics([
   ['Unique hours', a.hours],
   ['With readings', a.readings],
   ['No reading', String(+a.hours - a.readings)],
   ['Scored', a.scored],
   ['High / low flags', +a.scored ? a.high + ' / ' + a.low : '—'],
 ])}
 ${table(['Outcome', 'Eligible', 'Matched', 'Years', 'Target', 'Controls', 'Difference', '95% interval', 'Holm p'], group)}
 <p>Rate differences use percentage points. The intervals use calendar-year blocks and are pointwise. The 177 adjusted tests are exploratory. Rare flags and clustered gaps can make the sign-flip test unreliable. ${testNote}</p>
 ${
   peak
     ? `<div class="foot row"><h3>Frequency around the flare peak</h3>${choose(
         'peak-subset',
         'Flare selection',
         [
           ['all', 'All peak hours'],
           ['isolated', 'Isolated peaks'],
         ],
         'all',
       )}</div>
 <div id="peak-effect"></div><p id="peak-under"></p><p id="lead-difference"></p>
 <div class="row foot">${doc('docs/flare-timing', 'Flare timing methods')}${download('flare-timing.csv', 'Timing CSV')}</div>`
     : ''
 }`,
    download('event-hours.csv', 'Hour tests CSV'),
  )
}

function drawFlare(data, series) {
  const show = (mode) => {
    const entries = data
      .filter(
        (r) =>
          r.station === series.station &&
          r.channel === series.channel &&
          r.selection === mode,
      )
      .sort((a, b) => +a.lag - +b.lag)
    if (!entries.length) return
    $('#peak-effect').replaceChildren()
    const a = entries[0]
    $('#peak-under').textContent =
      a.matched +
      ' matched peaks with complete 13-hour windows. Horizontal labels give hours from the reported peak. Vertical values show the mean difference from same-hour weekly controls, in Hz. Negative time precedes the peak. This subset holds the sample fixed across times.'
    const peak = entries.find((t) => +t.lag === 0)
    if (peak?.vsPre) {
      const interval = peak.vsPreLower
        ? ' (pointwise 95% interval ' +
          signed(+peak.vsPreLower, 5) +
          ' to ' +
          signed(+peak.vsPreUpper, 5) +
          ' Hz)'
        : ''
      $('#lead-difference').textContent =
        'The difference at the peak was ' +
        signed(+peak.effect, 5) +
        ' Hz. Subtracting the six-hour lead-up leaves ' +
        signed(+peak.vsPre, 5) +
        ' Hz' +
        interval +
        '.'
    }
    const values = entries.map((r) => (r.effect === '' ? null : +r.effect))
    if (!values.some((v) => v != null)) {
      $('#peak-effect').textContent = 'No complete windows to match.'
      return
    }
    plot(
      'peak-effect',
      entries.map((r) => (+r.lag > 0 ? '+' : '') + r.lag + ' h'),
      [['Δ frequency', values]],
      {
        height: 196,
        bars: true,
        format: (v) => (v == null ? '—' : signed(v) + ' Hz'),
      },
    )
  }
  change('peak-subset', (v) => {
    pref.peak = v
    s.draw()
  })
  $('#peak-subset').value = pref.peak || 'all'
  show($('#peak-subset').value)
}
