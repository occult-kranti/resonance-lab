import {
  $,
  $$,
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
  plot,
  save,
  download,
  esc,
  modal,
  seriesId,
  unit,
} from './ui.js'
import { dateSummary } from './context.js'
const pick = (a) =>
  choose(
    'series',
    'Observation series',
    a.map((x) => [
      seriesId(x),
      seriesId(x)
        .replace(' 0 psi', ' · band power')
        .replace(/ p$/, ' · amplitude density') +
        ' (' +
        unit(x) +
        ')',
    ]),
    s.series,
  )
const setSeries = (v) => {
  s.series = v
  s.draw()
}
const byId = (x) => seriesId(x) === s.series
const short = (d) => d.slice(0, 16).replace('T', ' ')
const dayButton = (r) =>
  `<button data-ref="${esc(r.id)}">${short(r.start)}</button>`
const stats = (v, u = '') => (v == null ? '—' : n(v, 2) + u)
function eventDetail(x, events, weather, scores) {
  const start = x.start.slice(0, 10),
    end = new Date(Date.parse(x.end) - 1).toISOString().slice(0, 10)
  const labels = events.filter((r) => r.date >= start && r.date <= end)
  const flags = scores.filter(
    (f) => seriesId(f) === seriesId(x) && f.start >= x.start && f.start < x.end,
  )
  modal(
    x.station + ' · ' + esc(x.status),
    `<div class="mono sub">${esc(x.id)}</div>` +
      metrics([
        ['Hours', n(x.hours, 2)],
        ['Days', n(x.days, 3)],
        ['Minutes', n(x.minutes, 0)],
        ['Seconds', n(x.seconds, 0)],
      ]) +
      table(
        ['Field', 'Value'],
        [
          ['UTC interval', '[' + short(x.start) + ', ' + short(x.end) + ')'],
          ['Local start', x.local_start],
          ['Local end', x.local_end],
          ['Channel and mode', x.channel + ' · ' + (x.mode ?? x.modes)],
          ['Previous valid', x.previous || '—'],
          ['Next valid', x.next || '—'],
          [
            'Truncated left / right',
            x.left_censored + ' / ' + x.right_censored,
          ],
          ['Evidence', esc(x.evidence)],
          ['Classification', esc(x.confidence)],
        ],
      ) +
      '<p>' +
      esc(x.explanation) +
      '</p><p class="note">Other records during this interval · ' +
      esc(x.other || 'No comparable coverage established') +
      '</p>' +
      (flags.length
        ? table(
            ['UTC', 'Reading', 'Baseline', 'MAD', 'Comparators', 'Robust z'],
            flags.map((f) => [
              short(f.start),
              n(f.value, 4),
              n(f.baseline, 4),
              n(f.mad, 4),
              f.comparators,
              n(f.z, 2),
            ]),
          )
        : '') +
      '<h3 class="foot">Start date context</h3>' +
      dateSummary(start, weather) +
      '<p>Labels share civil dates with the interval. Exact timing and geography may differ.</p>' +
      table(
        ['Date', 'Event', 'Class'],
        labels.map((r) => [r.date, esc(r.name), r.group]),
      ),
  )
}
export async function episodes(id) {
  const gaps = id === 'gaps'
  const [
    a,
    source,
    availability,
    scores,
    detect,
    raw,
    astro,
    culture,
    space,
    chart,
    derived,
  ] = await loads(
    'days.json',
    'episodes.csv',
    'availability.csv',
    'scores.csv',
    'detection.csv',
    'sierra-gaps.csv',
    'astro.json',
    'culture.json',
    'space.json',
    'chart-coverage.csv',
    'nck-dpfv-gaps.csv',
  )
  const mode = gaps ? s.gapView || 'series' : 'series'
  const native = mode === 'native'
  const pairs = native
    ? new Map(
        d3
          .csvParse(
            new TextDecoder().decode(await load('event-context.csv.gz')),
          )
          .filter((r) => r.register === 'sierra-gaps')
          .map((r) => [r.id, r.other]),
      )
    : new Map()
  const sn = raw
    .filter((r) => r.channel === (s.nativeDir || 'NS+EW'))
    .map((r) => ({
      ...r,
      start: r.start_utc,
      end: r.end_utc,
      status: 'missing cells',
      evidence: r.source,
      explanation: r.cause,
      next: r.following,
      left_censored: r.start_truncated,
      right_censored: r.end_truncated,
      other: pairs.get(r.id),
    }))
  const all = native
    ? sn
    : source.filter((x) => byId(x) && (x.status === 'missing') === gaps)
  const av = availability.filter(byId),
    summary = av.find((x) => x.period === 'all')
  const types = gaps
    ? choose(
        'gapView',
        'Register',
        [
          ['series', 'Analysis series'],
          ['native', 'Sierra Nevada · native 10 min'],
          ['charts', 'Polar archive exclusions'],
          ['derived', 'Nagycenk · derived series'],
        ],
        mode,
      )
    : ''
  const intro = title(
    gaps ? 'Data gaps' : 'Anomaly lab',
    gaps
      ? 'Every interval includes its start and excludes its end. Causes remain unverified.'
      : 'High and low values are screening flags. Review baselines and source coverage.',
    types,
  )
  if (['charts', 'derived'].includes(mode)) {
    const polar = mode === 'charts'
    const rows = polar ? chart : derived.slice().sort((a, b) => b.days - a.days)
    render(
      intro +
        panel(
          polar
            ? 'Between usable full-day frequency plots'
            : 'Missing profile correlations',
          `<p>${polar ? 'Interior dates without an accepted plot. These may be absent files, incomplete windows or changed axes.' : 'January and July template correlations lack entries on these source dates. Time zone unspecified.'}</p>` +
            table(
              ['Series', 'Start', 'End', 'Days'],
              rows.map((r) => [
                r.station || 'NCK · F' + r.mode,
                r.start || r.start_date,
                r.end || r.exclusive_end_date,
                r.days,
              ]),
            ),
          download(polar ? 'chart-coverage.csv' : 'nck-dpfv-gaps.csv'),
        ),
    )
    change('gapView', (v) => {
      s.gapView = v
      s.draw()
    })
    return
  }
  const yr = s.episodeYear || 'All',
    sort = s.order || 'Longest'
  const years = [...new Set(all.map((r) => r.start.slice(0, 4)))].sort()
  const selected = years.includes(yr) ? yr : 'All'
  const filtered = all.filter(
    (r) => selected === 'All' || r.start.startsWith(selected),
  )
  filtered.sort((x, y) =>
    sort === 'Longest' ? y.seconds - x.seconds : y.start.localeCompare(x.start),
  )
  const daily = d3
    .rollups(
      filtered,
      (r) => r.length,
      (r) => r.start.slice(0, 10),
    )
    .sort((a, b) => b[1] - a[1])
  const groups = av.filter((r) =>
    ({ Year: /^\d{4}$/, Month: /^\d{4}-\d\d$/, Hour: /Z$/ })[
      s.span || 'Year'
    ].test(r.period),
  )
  const att = native
    ? 'Rounded midpoint labels are shown as slots. Quality screening can remove ten-minute cells. Native periods can differ from hourly support.'
    : {
        VER: 'A line may be hidden by another trace. Unavailable plots are outside this denominator.',
        SOU: 'A gap in a trace can reflect overlap or a partial day.',
        HRN: 'A day here denotes one peak summary. No interruption duration can be inferred.',
        SN: 'Hourly support requires three of six ten-minute marks. Multiple modes share masks.',
        NCK: 'Native half-hour samples. The short span prevents baseline scoring.',
      }[s.series.split(' ')[0]]
  const header = metrics([
    ['Intervals', n(filtered.length, 0)],
    [
      'Hours in intervals',
      n(
        d3.sum(filtered, (r) => +r.hours),
        1,
      ),
    ],
    [
      'Longest · hours',
      n(
        d3.max(filtered, (r) => +r.hours),
        1,
      ),
    ],
    ...(!native && summary
      ? [
          [
            gaps ? 'Full-series coverage' : 'Scored slots',
            gaps ? pct(summary.coverage, 2) : n(summary.scored, 0),
          ],
        ]
      : []),
  ])
  const windowPick = choose(
    'span',
    'Availability interval',
    ['Year', 'Month', 'Hour'],
    s.span,
  )
  const tools =
    '<div class="tools">' +
    (native
      ? choose('nativeDir', 'Channels', ['NS+EW', 'NS', 'EW'], s.nativeDir)
      : pick(a)) +
    choose(
      'filterYear',
      'Start year',
      [['All', 'All years'], ...years],
      selected,
    ) +
    choose('sort', 'Sort by', ['Longest', 'Latest'], sort) +
    btn('export', icon('download') + ' Filtered CSV', 'Export selection') +
    '</div>'
  const controls = detect.filter(byId)
  render(
    intro +
      tools +
      panel(
        'Interval register',
        `<p>${att}</p>` +
          header +
          '<p>Select a start time to inspect local dates, source evidence and overlapping events.</p><div id="intervals"></div><div class="row">' +
          btn('older', 'Previous', 'Previous page') +
          '<span class="sub" id="count"></span>' +
          btn('more', 'Next', 'Next page') +
          '</div>',
        doc('docs/statistical-exports', 'Definitions'),
      ) +
      (native
        ? ''
        : panel(
            gaps ? 'Availability by period' : 'Flagged hours or reporting days',
            '<div id="trend"></div>' +
              table(
                [
                  'Period',
                  'Acquired',
                  'Readable',
                  'Missing',
                  'Scored',
                  'Flags',
                  'Coverage',
                ],
                groups.map((r) => [
                  r.period,
                  r.expected,
                  r.valid,
                  r.missing,
                  r.scored,
                  r.flags,
                  pct(r.coverage),
                ]),
              ),
            windowPick,
          )) +
      (gaps
        ? panel(
            'Most frequent start dates',
            table(['Date UTC', 'Interval starts'], daily.slice(0, 15)),
            download('availability.csv', 'All periods'),
          )
        : panel(
            'Threshold sensitivity',
            table(
              [
                'Radius · days',
                'Threshold',
                'Scored',
                'Eligible days',
                'High',
                'Low',
              ],
              controls.map((x) => [
                x.radius,
                x.threshold,
                x.scored,
                x.eligible,
                x.high,
                x.low,
              ]),
            ),
            doc('docs/protocol', 'Protocol'),
          )) +
      (gaps
        ? panel(
            'Coverage across analysis products',
            table(
              [
                'Series',
                'Dates',
                'Readability',
                'Slot-hours lost',
                'Gap runs',
                'Largest · h',
              ],
              (await load('reliability.csv')).map((r) => [
                seriesId(r),
                r.dates,
                pct(r.coverage, 2),
                n(r.missing_slot_hours, 1),
                r.gap_runs,
                n(r.longest_hours, 1),
              ]),
            ) +
              '<p>Readability depends on archive coverage, processing and cadence. These series overlap. Do not add their durations or interpret the table as hardware reliability.</p>',
            download('reliability.csv'),
          )
        : '') +
      '<div class="row">' +
      doc('reports/2-archives', 'Feed and chart gaps') +
      doc('reports/3-physics', 'Published absences') +
      doc('reports/4-stats', 'Cross-station checks') +
      '</div>',
  )
  let page = 0
  function paginate() {
    const rows = filtered.slice(page * 30, page * 30 + 30)
    $('#intervals').innerHTML = table(
      ['Start UTC', 'End UTC', 'Hours', 'Status', 'Edge', 'Evidence'],
      rows.map((x) => [
        dayButton(x),
        short(x.end),
        n(x.hours, 2),
        x.status,
        [x.left_censored, x.right_censored].includes('True')
          ? 'Truncated'
          : '—',
        esc(x.confidence),
      ]),
    )
    $('#count').textContent = filtered.length
      ? 1 +
        page * 30 +
        '–' +
        (page * 30 + rows.length) +
        ' of ' +
        filtered.length
      : '0'
    $('#older').disabled = page === 0
    $('#more').disabled = (page + 1) * 30 >= filtered.length
    $$('[data-ref]').forEach(
      (b) =>
        (b.onclick = () =>
          eventDetail(
            rows.find((x) => x.id === b.dataset.ref),
            astro.concat(culture),
            space,
            scores,
          )),
    )
  }
  paginate()
  click('older', () => {
    page--
    paginate()
  })
  click('more', () => {
    page++
    paginate()
  })
  click('export', () => save(id, filtered))
  if (!native)
    plot(
      'trend',
      groups.map((r) => r.period),
      [
        [
          gaps ? 'Coverage %' : 'Flags',
          groups.map((r) => (gaps ? 100 * r.coverage : +r.flags)),
          gaps ? '#66e2bf' : '#ffc174',
        ],
      ],
      { bars: true, format: (v) => n(v, 1), high: gaps ? 100 : undefined },
    )
  for (const [el, k] of Object.entries({
    gapView: 'gapView',
    nativeDir: 'nativeDir',
    series: 'series',
    sort: 'order',
    filterYear: 'episodeYear',
    span: 'span',
  }))
    if ($('#' + el))
      change(el, (v) => {
        s[k] = v
        if (el === 'series' || el === 'gapView') s.episodeYear = 'All'
        if (el === 'series') s.matrixView = null
        s.draw()
      })
}
const pad = (i) => String(i).padStart(2, '0')
const dateKey = (y, m) => y + '-' + pad(m) + '-' + pad(m)
export async function matrix() {
  const [days, rep, astro, culture, space, fits] = await loads(
    'days.json',
    'repeated.json',
    'astro.json',
    'culture.json',
    'space.json',
    'sierra-fit-daily.csv',
  )
  const initial = days.find(byId),
    labels = d3.group(astro.concat(culture), (x) => x.date)
  const desired = {
    frequency: 'frequency',
    p: 'amplitude',
    amplitude: 'amplitude',
    peak: 'amplitude',
    psi: 'power',
  }
  const view = s.matrixView || desired[initial.metric],
    calendar = view === 'events' || view === 'moon'
  const outcome =
    view === 'flags'
      ? 'flag_rate'
      : view === 'missing'
        ? 'missing_rate'
        : 'level'
  const series =
    days.find(
      (t) =>
        t.station === initial.station &&
        t.channel === initial.channel &&
        desired[t.metric] === view &&
        (t.mode === (initial.mode || 1) || t.mode === 0),
    ) || initial
  if (!calendar) s.series = seriesId(series)
  const available =
    calendar ||
    ['flags', 'missing'].includes(view) ||
    desired[series.metric] === view
  const qmap = new Map(
    fits.map((r) => [
      r.date,
      r[series.channel + '_Q_isolated' + (series.mode || 1)],
    ]),
  )
  const years = calendar
    ? d3.range(1932, 2027)
    : d3.range(
        +series.dates[0][0].slice(0, 4),
        +series.dates.at(-1)[0].slice(0, 4) + 1,
      )
  const others = days.filter(
    (x) =>
      x.station === series.station &&
      x.channel === series.channel &&
      (x.mode === (series.mode || 1) || x.metric === 'psi'),
  )
  const observations = Object.fromEntries(
    others.map((x) => [x.metric, new Map(x.dates.map((r) => [r[0], r]))]),
  )
  const matches = new Map(rep.find(byId).dates.map((r) => [r.date, r]))
  const list = years.flatMap((y) =>
    d3.range(1, 13).map((m) => {
      const d = dateKey(y, m),
        r = observations[series.metric]?.get(d),
        q = matches.get(d),
        l = labels.get(d) || []
      const f = (k) => observations[k]?.get(d)?.[7] ?? null
      const amount = f('amplitude') ?? f('peak') ?? f('p')
      const v = {
        frequency: f('frequency'),
        amplitude: amount,
        power: f('psi'),
        missing: r ? r[3] / r[1] : null,
        flags: r?.[5] ? r[6] / r[5] : null,
        events: l.length,
        moon: l.filter((x) => ['New Moon', 'Full Moon'].includes(x.name))
          .length,
      }[view]
      return {
        d,
        y,
        m,
        r,
        q,
        l,
        v,
        quality: series.station === 'SN' && series.mode ? qmap.get(d) : null,
        amount,
        hz: f('frequency'),
        power: f('psi'),
      }
    }),
  )
  const v = list.map((x) => x.v).filter((x) => x != null),
    scale = d3.scaleLinear(d3.extent(v), ['#487da0', '#7aebc4'])
  const chosen =
    list.find((x) => x.d === s.cell) ||
    list.filter((x) => x.v != null).at(-1) ||
    list[0]
  const comparisonName = outcome === 'level' ? unit(series) : 'fraction'
  const label = {
    frequency: 'Hz',
    amplitude:
      series.station === 'SN'
        ? 'pT/√Hz'
        : series.station === 'HRN'
          ? 'pT'
          : 'source units',
    power: 'pT²',
    missing: 'fraction missing',
    flags: 'flag fraction',
    events: 'date labels',
    moon: 'new / full moons',
  }[view]
  const fmt = (v) =>
    ['flags', 'missing'].includes(view) ? pct(v) : n(v, calendar ? 0 : 3)
  const rows = d3
    .range(1, 13)
    .map(
      (m) =>
        '<tr><th>' +
        m +
        '/' +
        m +
        '</th>' +
        list
          .filter((x) => x.m === m)
          .map(
            ({ d, v }) =>
              `<td><button data-day="${d}" aria-pressed="${d === chosen.d}" title="${d} · ${fmt(v)} ${label}" aria-label="${d} · ${fmt(v)} ${label}" class="${v == null ? 'empty' : ''}" style="${v != null ? 'background:' + scale(v) : ''}">${v == null ? '—' : calendar ? v : ['flags', 'missing'].includes(view) ? pct(v, 0) : n(v, 2)}</button></td>`,
          )
          .join('') +
        '</tr>',
    )
    .join('')
  const grid = `<div tabindex="0" class="scroll"><table class="matrix"><thead><tr><th>Date</th>${years.map((y) => '<th>' + y + '</th>').join('')}</tr></thead><tbody>${rows}</tbody></table></div>`
  render(
    title(
      'Repeated dates',
      'Choose a cell to inspect the readings, individual controls and event labels.',
    ) +
      '<div class="tools">' +
      pick(days) +
      choose(
        'view',
        'Matrix metric',
        [
          ['frequency', 'Frequency'],
          ['amplitude', 'Amplitude'],
          ['power', 'Band power'],
          ['flags', 'Anomaly rate'],
          ['missing', 'Missingness'],
          ['events', 'Event count'],
          ['moon', 'New or full moon'],
        ],
        view,
      ) +
      btn('export', icon('download') + ' All dates', 'Export repeated dates') +
      '</div>' +
      panel(
        calendar ? 'Calendar only · 1932–2026' : 'Median or rate by UTC date',
        `<p>${calendar ? 'No measurement is required for these counts.' : 'An empty cell means no supported value. Other signal columns refer to the same channel and mode.'}</p>${grid}<div class="row"><small>${v.length ? fmt(d3.min(v)) + ' to ' + fmt(d3.max(v)) + ' · ' + label : 'This series does not report this quantity.'}</small>${doc('docs/protocol', 'Matching rules')}</div>`,
      ) +
      '<div id="selected"></div><div id="bydate"></div>',
  )
  function show(x) {
    s.cell = x.d
    $$('[data-day]').forEach((b) =>
      b.setAttribute('aria-pressed', b.dataset.day === x.d),
    )
    const { d, r, l, q } = x,
      controls = q?.[outcome]
    const subset = list.filter((i) => i.m === x.m)
    $('#selected').innerHTML = panel(
      day(d),
      metrics([
        ['Available', r ? r[2] + ' / ' + r[1] : '—'],
        ['Coverage', r ? pct(r[2] / r[1]) : '—'],
        [series.mode ? 'Median Hz' : 'F1 · Hz', n(x.hz)],
        [series.mode ? 'Amplitude' : 'F1 amplitude', n(x.amount)],
        ['Power · pT²', n(x.power)],
        ['Alternate fit Q', n(x.quality)],
      ]) +
        '<p>' +
        s.series +
        ' · ' +
        unit(series) +
        ' · ' +
        (r?.[12] ? 'Eligible' : 'No eligible daily level test') +
        '</p>' +
        (r
          ? table(
              [
                'Mean',
                'Minimum',
                'Maximum',
                'SD',
                'Missing',
                'Flags',
                'Flag hours¹',
                'Gaps',
                'Gap hours¹',
              ],
              [
                [
                  ...r.slice(8, 12).map((v) => n(v)),
                  r[3],
                  r[5] ? r[6] : '—',
                  stats(
                    q?.anomalySeconds == null ? null : q.anomalySeconds / 3600,
                  ),
                  q?.gaps,
                  stats(q?.gapSeconds == null ? null : q.gapSeconds / 3600),
                ],
              ],
            ) +
            '<p>¹ Hours of reporting slots, clipped to this date. HRN reports one daily summary. Gaps describe this record only.</p>'
          : '<p>No acquired record in the selected series.</p>') +
        (calendar || !available
          ? '<p>Calendar labels and unavailable metrics have no station contrast in this view.</p>'
          : '<div class="foot"><h3>Weekly comparison · ' +
            outcome +
            ' · ' +
            comparisonName +
            ' · ' +
            s.series +
            '</h3><p>' +
            (controls?.controls.length
              ? 'Target minus control mean ' +
                n(controls.effect, 5) +
                ' · pair range ' +
                n(controls.pairMin, 5) +
                ' to ' +
                n(controls.pairMax, 5) +
                '. A single target has no year-block confidence interval.'
              : 'No matched estimate available.') +
            '</p><p class="mono">' +
            (controls?.controls.join(' · ') || '') +
            '</p></div>') +
        (series.station === 'SN'
          ? '<p>Q uses a separate isolated-component fit from the same instruments. Labels are rounded ten-minute midpoints. Power is in pT². Peak density is in pT/√Hz.</p>'
          : '') +
        dateSummary(d, space) +
        '<p>' +
        esc(
          l.map((t) => t.name + ' (' + t.group + ')').join(' · ') ||
            'No indexed label',
        ) +
        '</p>',
      link('tests', 'Pooled tests'),
    )
    $('#bydate').innerHTML = panel(
      x.m + '/' + x.m + ' through time · ' + label,
      '<div id="history"></div>' +
        table(
          [
            'Year',
            'Value',
            'Readable',
            'Missing',
            'Gap starts or overlaps',
            'Flagged slots',
            'Matched Δ¹',
          ],
          subset.map((i) => [
            i.y,
            fmt(i.v),
            i.r?.[2],
            i.r?.[3],
            i.q?.gaps,
            i.r?.[5] ? i.r[6] : null,
            calendar || !available ? '—' : n(i.q?.[outcome].effect, 5),
          ]),
        ) +
        '<p>¹ ' +
        outcome +
        ' · ' +
        comparisonName +
        '.</p>',
    )
    plot(
      'history',
      subset.map((i) => String(i.y)),
      [[label, subset.map((i) => i.v)]],
      { bars: calendar, format: fmt },
    )
  }
  show(chosen)
  $$('[data-day]').forEach(
    (b) => (b.onclick = () => show(list.find((r) => r.d === b.dataset.day))),
  )
  change('series', (v) => {
    s.matrixView =
      {
        p: 'amplitude',
        amplitude: 'amplitude',
        peak: 'amplitude',
        psi: 'power',
      }[v.split(' ').at(-1)] || 'frequency'
    setSeries(v)
  })
  change('view', (v) => {
    s.matrixView = v
    s.draw()
  })
  click('export', () =>
    save(
      'repeated-dates',
      list.map(({ d, r, q, l, hz, amount, power, quality }) => ({
        date: d,
        series: s.series,
        valid: r?.[2],
        missing: r?.[3],
        coverage: r ? r[2] / r[1] : null,
        medianHz: hz,
        amplitude: amount,
        power,
        alternateFitQ: quality,
        mean: r?.[8],
        min: r?.[9],
        max: r?.[10],
        sd: r?.[11],
        flags: r?.[5] ? r[6] : null,
        anomalies: q?.anomalies,
        anomalySeconds: q?.anomalySeconds,
        gaps: q?.gaps,
        gapSeconds: q?.gapSeconds,
        angle: space.days[d]?.[0],
        kp: space.days[d]?.[3],
        f107: space.days[d]?.[5],
        labels: l.map((t) => t.name).join(' | '),
        outcome,
        controls: calendar || !available ? '' : q?.[outcome].controls.join(' '),
        delta: calendar || !available ? null : q?.[outcome].effect,
        pairMin: calendar || !available ? null : q?.[outcome].pairMin,
        pairMax: calendar || !available ? null : q?.[outcome].pairMax,
      })),
    ),
  )
}
export async function tests() {
  const [a, c] = await loads('days.json', 'contrasts.csv')
  const series = a.find(byId),
    data = c.filter(byId)
  const outcome = s.outcome || 'level',
    design = s.design || 'weekly'
  const family = s.family || 'numeric',
    items = data.filter(
      (x) =>
        x.family === family && x.outcome === outcome && x.design === design,
    )
  const ci = (x) => (x.lower ? n(x.lower, 5) + ' to ' + n(x.upper, 5) : '—')
  const select = (id, choices, v) => field(id, choose(id, id, choices, v))
  const count = c.filter((x) => x.p !== '').length
  render(
    title(
      'Hypothesis tests',
      'Inspect a frozen contrast. Changing filters never changes the correction family.',
      download('contrasts.csv', 'Full results'),
    ) +
      '<div class="tools">' +
      field('Series', pick(a)) +
      select('family', [...new Set(data.map((x) => x.family))], family) +
      select('outcome', ['level', 'flag_rate', 'missing_rate'], outcome) +
      select(
        'design',
        ['weekly', 'nonweekly', 'phase', 'description'],
        design,
      ) +
      '</div>' +
      panel(
        'Matched differences · ' +
          (outcome === 'level' ? unit(series) : 'fraction'),
        '<p>Target minus controls. Select a contrast to inspect exclusions. A dash means that support or assumptions were insufficient.</p>' +
          table(
            [
              'Contrast',
              'Lag · d',
              'Matched',
              'Δ',
              '95% interval',
              'Raw p',
              'Holm',
              'BH',
            ],
            items.map((x, i) => [
              btn('test' + i, esc(x.event), x.event),
              x.shift,
              x.matched,
              n(x.effect, 5),
              ci(x),
              n(x.p, 5),
              n(x.holm, 4),
              n(x.bh, 4),
            ]),
          ) +
          '<div id="result"></div>',
        doc('docs/protocol', 'Protocol'),
      ) +
      panel(
        'How strong is the evidence?',
        `<p class="note">The eclipse missingness result failed a rotation check. All 43 targets had zero unreadable hours. In 856 of 4,999 rotations, the difference was at least as extreme.</p><p>The family contains ${count} estimable contrasts. Intervals resample whole calendar years. Sign flips assume symmetric year-level differences. Holm controls the family-wise error rate. Benjamini–Hochberg (BH) screens the false discovery rate under dependence assumptions.</p><p>Only Vernadsky has enough years here for adjusted inference. The positive north–south Kp estimate weakens under phase matching. East–west readings disagree. A single date or component cannot establish a cause.</p><div class="row foot">${doc('reports/3-stats', 'Results')}${doc('reports/4-stats', 'Negative controls')}${doc('reports/4-space', 'Storm timing')}</div>`,
      ),
  )
  function focus(x) {
    $('#result').innerHTML =
      '<h3 class="foot">' +
      esc(x.event) +
      ' · lag ' +
      x.shift +
      ' d</h3>' +
      metrics([
        ['Targets', x.targets],
        ['In record', x.available],
        ['Eligible', x.eligible],
        ['Matched', x.matched],
        ['Pairs', x.pairs],
        ['Years', x.years],
      ]) +
      '<p>Estimated difference ' +
      n(x.effect, 6) +
      ' · 95% interval ' +
      ci(x) +
      ' · Holm ' +
      n(x.holm, 5) +
      '</p>'
  }
  items.forEach((x, i) => click('test' + i, () => focus(x)))
  if (items.length) focus(items[0])
  change('series', (v) => {
    s.matrixView = null
    setSeries(v)
  })
  for (const k of ['family', 'design', 'outcome'])
    change(k, (v) => {
      s[k] = v
      s.draw()
    })
}
