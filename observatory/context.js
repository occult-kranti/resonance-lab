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
} from './ui.js'
const ok = (d) => d >= '1932-01-01' && d <= '2026-12-12'
const current = () => (ok(s.context) ? s.context : '2020-12-12')
const picker = () =>
  `<input type="date" id="ctx" aria-label="Context date" value="${current()}" min="1932-01-01" max="2026-12-12">`
const listen = () =>
  change('ctx', (d) => {
    if (ok(d)) {
      s.context = d
      s.draw()
    }
  })
export function dateSummary(d, space) {
  const a = space.days[d]
  return a
    ? metrics([
        ['Lunar angle', n(a[0], 1) + '°'],
        ['Moon · km', n(a[1], 0)],
        ['Max Kp', n(a[3], 2)],
        ['Daily Ap', n(a[4], 0)],
        ['F10.7 · sfu', n(a[5], 1)],
      ])
    : '<p>No indexed context.</p>'
}
const figure = (path, alt) =>
  `<img style="width:100%;max-width:840px;display:block;margin:12px auto" src="${path}.svg" alt="${alt}">`
function moon(angle) {
  const x = Math.cos((angle * Math.PI) / 180) * 61
  const arc = angle < 180 ? 1 : 0
  return `<svg width="148" height="148" viewBox="0 0 148 148" aria-label="Geometric lunar illumination" role="img"><circle cx="74" cy="74" r="61" fill="#172434" stroke="#354456"/><path d="M74 13 A61 61 0 0 ${arc} 74 135 A${Math.abs(x)} 61 0 0 ${x > 0 ? 1 - arc : arc} 74 13" fill="#e5e9da"/></svg>`
}
export async function lunar() {
  const [space, astro, c] = await loads(
    'space.json',
    'astro.json',
    'calendar.json',
  )
  const d = current(),
    v = space.days[d],
    p = c.periods[s.period || 0]
  const phases = astro.filter(
    (x) => x.group === 'Moon' && x.date.startsWith(d.slice(0, 7)),
  )
  render(
    title(
      'Lunar phases',
      'Geocentric geometry at noon UTC · ' + day(d),
      picker(),
    ) +
      panel(
        'Lunar illumination',
        `<div class="row">${moon(v[0])}<div><span class="big">${pct((1 - Math.cos((v[0] * Math.PI) / 180)) / 2)}</span><p>${v[0] < 180 ? 'Waxing' : 'Waning'} · approximate lit fraction from elongation</p>${metrics(
          [
            ['Elongation', n(v[0], 2) + '°'],
            ['Distance', n(v[1], 0) + ' km'],
          ],
        )}</div><div>${table(
          ['UTC', 'Event'],
          phases.map((r) => [
            (r.utc || r.date).slice(5, 16).replace('T', ' '),
            r.name,
          ]),
        )}</div></div>`,
        doc('reports/2-space', 'Ephemeris'),
      ) +
      panel(
        'New and full moons on repeated dates',
        `<p>Calendar-only counts. A phase is assigned by the UTC instant of the crossing.</p>${metrics(
          [
            ['Targets', p.repeats],
            ['New', p.new],
            ['Full', p.full],
            ['Coincidence rate', pct((p.new + p.full) / p.repeats, 2)],
          ],
        )}<div class="legend">${key('New moon')}${key('Full moon', '#ffc174')}</div><div id="lunar"></div>${table(
          ['Date', 'New', 'Full', 'New moon years', 'Full moon years'],
          p.rows.map((r) => [
            r.month + '/' + r.month,
            r.new,
            r.full,
            r.newYears.join(', '),
            r.fullYears.join(', '),
          ]),
        )}`,
        choose(
          'period',
          'Calendar period',
          c.periods.map((r, i) => [i, r.id]),
          s.period || 0,
        ),
      ) +
      panel(
        'Matched calendar controls',
        table(
          [
            'Matching',
            'Eligible',
            'Pairs',
            'Target',
            'Control',
            '95% interval · pp',
            'Holm',
          ],
          p.comparisons.map((x) => [
            x.design,
            x.eligible,
            x.pairs,
            pct(x.targetRate, 2),
            pct(x.controlRate, 2),
            x.ci.map((t) => n(t * 100, 2)).join(' to '),
            n(x.holm),
          ]),
        ) +
          '<p>October 1984’s full moon fell on October 9 at 23:58:09 UTC, just before 10/10. The previous exclusion rules could not be reconstructed. With the documented rules, 779 targets and 3,114 weekly pairs remain for 1961–2025.</p><div class="row foot">' +
          doc('reports/3-space', 'Replication') +
          doc('reports/4-space', 'Phase controls') +
          download('calendar-pairs.csv') +
          '</div>',
      ),
  )
  plot(
    'lunar',
    p.rows.map((r) => r.month + '/' + r.month),
    [
      ['New', p.rows.map((r) => r.new)],
      ['Full', p.rows.map((r) => r.full), '#ffc174'],
    ],
    { ticks: 11, format: (v) => n(v, 0), low: 0 },
  )
  listen()
  change('period', (v) => {
    s.period = v
    s.draw()
  })
}
export async function weather() {
  const [space, kp, delays, sun] = await loads(
    'space.json',
    'kp3.json',
    'solar-delay.json',
    'sunspot-nc.json',
  )
  const d = current(),
    a = space.days[d],
    window = d3
      .range(-14, 15)
      .map((i) => offset(d, i))
      .filter(ok)
  const choices = [
    [3, 'Maximum Kp'],
    [4, 'Ap'],
    [5, 'F10.7 · sfu'],
    [6, 'Dst · nT'],
    [7, 'Solar wind · km/s'],
    [8, 'Interplanetary field · nT'],
    [9, 'Bz · nT'],
    [13, 'CME reports'],
    [14, 'ICME reports'],
    [15, 'M/X flare reports'],
    [2, 'Earth–Sun distance · au'],
  ]
  const i = +(s.weather || 3)
  render(
    title(
      'Space weather',
      'Solar sources, near-Earth arrivals and geomagnetic responses · ' +
        day(d),
      picker(),
    ) +
      panel(
        'Planetary Kp · three-hour intervals',
        dateSummary(d, space) +
          '<div id="kp"></div><p>Kp measures planetary geomagnetic disturbance on a 0–9 scale. A value of 5 or more enters the storm range.</p>',
        doc('reports/2-space', 'Source coverage'),
      ) +
      panel(
        'Daily context',
        `<div id="wind"></div><p>Report counts reflect catalog coverage. A zero can mean no report. A dash denotes an unavailable value.</p><div class="expert">${table(
          ['Field', 'Daily value'],
          choices.map(([i, k]) => [k, n(a[i])]),
        )}</div>`,
        choose('weather', 'Series', choices, i),
      ) +
      panel(
        'Solar cycle ' + sun[d][1] + ' · international sunspot number',
        '<div id="sunspots"></div><p>Daily totals, version 2.0. Latest counts may be preliminary. WDC–SILSO, Royal Observatory of Belgium, Brussels, via GFZ. <a href="https://creativecommons.org/licenses/by-nc/4.0/">CC BY-NC 4.0</a> · <a href="https://doi.org/10.1007/s11207-016-1014-y">Clette and Lefèvre</a>.</p>',
        n(sun[d][0], 0),
      ) +
      panel(
        'How long after solar activity?',
        figure(
          'data/solar-delay',
          'Lagged changes in storm-day frequency around solar and near-Earth events',
        ) +
          table(
            [
              'Event',
              'Day offset',
              'Targets',
              'Kp ≥ 5',
              'Matched days',
              'Holm',
            ],
            delays.exposures.flatMap((x) =>
              x.lags
                .filter((l) => [0, 3].includes(l.lag))
                .map((l) => [
                  x.name,
                  l.lag,
                  l.eligible,
                  pct(l.targetRate),
                  pct(l.controlRate),
                  n(l.holm, 4),
                ]),
            ),
          ) +
          '<p>Coronal mass ejections (CMEs) take time to reach Earth. An interplanetary CME (ICME) observed near Earth is a different exposure. These comparisons concern geomagnetic storms.</p>',
        doc('reports/3-space', 'Solar delays'),
      ) +
      panel(
        'Does the resonance shift at storm onset?',
        figure(
          'data/ver-timing',
          'Vernadsky north–south residuals before and after a Kp threshold crossing',
        ) +
          '<p>Vernadsky’s daily north–south estimate is higher on storm days, but readings were already elevated before the crossing. The onset comparison does not resolve a sharp step.</p>',
        doc('reports/4-space', 'Timing controls'),
      ),
  )
  plot(
    'sunspots',
    window,
    [['Sunspots', window.map((d) => sun[d][0]), '#ffc174']],
    { format: (v) => n(v, 0), height: 145 },
  )
  plot(
    'kp',
    d3.range(8).map((i) => String(3 * i).padStart(2, '0') + ':00'),
    [['Kp', kp.days[d]]],
    { bars: true, low: 0, high: 9, ticks: 7, height: 158 },
  )
  plot('wind', window, [
    [
      choices.find((x) => x[0] === i)[1],
      window.map((d) => space.days[d][i]),
      '#ffc174',
    ],
  ])
  listen()
  change('weather', (v) => {
    s.weather = v
    s.draw()
  })
}
export async function calendar(id) {
  const stars = id === 'astrology'
  const [culture, astro, retro, mansions] = await loads(
    'culture.json',
    'astro.json',
    'retrograde.csv',
    'nakshatra.csv',
  )
  const d = current(),
    y = d.slice(0, 4),
    stamp = d + 'T12:00:00Z',
    frame = ['Tropical', 'Sidereal', 'Planet']
  const events = (stars ? culture.concat(astro) : culture)
    .filter((t) => stars === frame.includes(t.group))
    .sort((a, b) => a.date.localeCompare(b.date))
  const today = events.filter((x) => x.date === d),
    rx = retro.filter((r) => stamp >= r.start_utc && stamp < r.end_utc),
    nak = mansions.filter((t) => t.utc <= stamp).at(-1)
  const groups = [...new Set(events.map((e) => e.group))].sort()
  const list = (rows) =>
    table(
      ['Date', 'Event', 'Tradition or frame', 'Region', 'UTC instant'],
      rows.map((t) => [
        t.date,
        esc(t.name),
        t.group,
        esc(t.region || 'Geocentric'),
        esc(t.utc?.slice(11, 19) || '—'),
      ]),
    )
  render(
    title(
      stars ? 'Planetary cycles' : 'Cultural calendars',
      stars
        ? 'Apparent motion, longitude crossings and astronomical alignments.'
        : 'Local daytime labels compared on a common date key.',
      picker(),
    ) +
      panel(
        day(d),
        (stars
          ? '<p>Apparent retrograde at noon UTC · ' +
            (rx.map((t) => t.planet).join(', ') || 'None recorded') +
            '</p><p>Sidereal lunar mansion · ' +
            (nak?.nakshatra || 'Unavailable') +
            '</p>'
          : '') +
          (today.length
            ? list(today)
            : '<p>No indexed event labels for this day.</p>') +
          '<p class="foot">' +
          (stars
            ? 'Tropical longitude begins at the equinox. Sidereal longitude here uses the Lahiri offset. These coordinates alone do not imply a physical influence.'
            : 'Civil dates are not simultaneous instants. Sunset boundaries, local sightings and jurisdictional rules vary. Tithi labels use a fixed morning time in India.') +
          '</p>',
        doc('docs/calendar-sources', 'Conventions'),
      ) +
      panel(
        'Browse ' + y,
        `<div class="tools">${choose('group', 'Tradition or frame', ['All', ...groups], 'All')}<input id="find" type="search" placeholder="Search events" aria-label="Search events">${btn('save', icon('download'), 'Export filtered dates')}</div><div id="list"></div>`,
        link('tests', 'Test associations'),
      ) +
      (stars
        ? panel(
            'Apparent retrograde intervals',
            table(
              ['Planet', 'Start UTC', 'End UTC'],
              retro
                .filter(
                  (r) =>
                    r.start_utc.slice(0, 4) <= y && r.end_utc.slice(0, 4) >= y,
                )
                .map((r) => [
                  r.planet,
                  r.start_utc +
                    (r.left_truncated === '1' ? ' (truncated)' : ''),
                  r.end_utc + (r.right_truncated === '1' ? ' (truncated)' : ''),
                ]),
            ),
            download('retrograde.csv'),
          )
        : panel(
            'When calendar arithmetic resembles a signal',
            figure(
              'docs/calendar-alias',
              'Counts of new and full moons by digital root compared with a constant lunar clock',
            ) +
              '<p>A fixed 29.53-day cycle reproduces much of the striking pattern between lunar dates and digit sums. No station measurement enters that calculation.</p>',
            doc('reports/3-culture', 'Calendar controls'),
          )),
  )
  let filtered
  function update() {
    filtered = events.filter(
      (t) =>
        t.date.startsWith(y) &&
        ($('#group').value === 'All' || $('#group').value === t.group) &&
        t.name.toLowerCase().includes($('#find').value.trim().toLowerCase()),
    )
    $('#list').innerHTML =
      '<p>' + filtered.length + ' events</p>' + list(filtered)
  }
  update()
  $('#find').oninput = update
  change('group', update)
  click('save', () => save(id + '-' + y, filtered))
  listen()
}
