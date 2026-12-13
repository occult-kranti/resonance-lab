// The same date joins run offline for the study CSV and in the interactive view.
export const outcomes = ['level', 'flags', 'missing', 'empty', 'archive']
export const names = [
  'Daily median',
  'Flagged fraction',
  'Missing slots',
  'No usable data',
  'No archive entry',
]
export const mean = (a) =>
  a.length ? a.reduce((x, y) => x + y, 0) / a.length : null
export const sum = (rows, fn) => rows.reduce((s, r) => s + (fn(r) ?? 0), 0)

export function indexSeries(entry) {
  return {
    ...entry,
    grid: new Map(entry.dates.map((r) => [r[0], r])),
    start: entry.dates[0][0],
    end: entry.dates.at(-1)[0],
  }
}

export function status(series, date) {
  const r = series.grid.get(date)
  if (!r)
    return date < series.start || date > series.end
      ? 'Outside span'
      : 'Archive absent'
  if (!r[2]) return 'No valid data'
  if (!r[5]) return 'Unscored'
  if (r[6]) return 'Flagged'
  if (!r[12]) return 'Limited scoring'
  return 'No flags'
}

export function atHour(r, instant) {
  if (!instant || !r) return null
  if (r[1] === 1) return 'Daily only'
  const hour = new Date(instant).getUTCHours()
  if (!Number.isFinite(hour) || r[0] !== instant.slice(0, 10)) return null
  const bit = 1 << hour
  if (!(r[13] & bit)) return 'No hourly reading'
  if (!(r[14] & bit)) return 'Unscored hour'
  return r[15] & bit ? 'High flag' : r[16] & bit ? 'Low flag' : 'No hour flag'
}

function measures(series, date) {
  if (!date || date < series.start || date > series.end)
    return [null, null, null, null, null]
  const r = series.grid.get(date)
  return [
    r?.[12] ? r[7] : null,
    r?.[12] && r[5] ? r[6] / r[5] : null,
    r ? r[3] / r[1] : null,
    r?.[2] ? 0 : 1,
    r ? 0 : 1,
  ]
}

export function exposure(book, event) {
  const exclude =
    event.group === 'Repeated dates'
      ? book.events.find((e) => e.key === 'repeat')
      : event
  const blocked = new Set(book.unknown[event.key] || [])
  for (const row of exclude.rows) blocked.add(row[0])
  return { event, blocked }
}

// Controls may be outside the year filter. Both sides of a pair must be observed
// for that outcome. Absence counts as a 1 only for within-span availability.
export function compareDays(book, series, design, options = {}) {
  const { dates } = book,
    { event, blocked } = design
  const { lag = 0, weekly = true, filter = () => true } = options
  const offsets = weekly ? [7, 14, 21, 28] : [5, 11, 17, 23]
  const result = []
  for (const [i, ...ids] of event.rows) {
    const d = dates[i + lag]
    if (!d || !filter(i, d)) continue
    const base = measures(series, d),
      g = series.grid.get(d)
    const pairs = outcomes.map(() => [])
    if (!event.descriptive && base[3] !== null) {
      for (const step of offsets) {
        if (
          i - step < 0 ||
          i + step >= dates.length ||
          blocked.has(i - step) ||
          blocked.has(i + step)
        )
          continue
        const a = dates[i - step + lag],
          b = dates[i + step + lag]
        const av = measures(series, a),
          bv = measures(series, b)
        for (let j = 0; j < pairs.length; j++) {
          if (base[j] !== null && av[j] !== null && bv[j] !== null)
            pairs[j].push([a, b, (av[j] + bv[j]) / 2])
        }
      }
    }
    const references = pairs.map((p) => mean(p.map((x) => x[2])))
    result.push({
      i,
      d,
      source: dates[i],
      g,
      status: status(series, d),
      events: ids.map((k) => book.records[k]),
      base,
      pairs,
      references,
      effects: references.map((v, k) => (v === null ? null : base[k] - v)),
    })
  }
  return result
}

export function summary(rows) {
  const inSpan = rows.filter((r) => r.status !== 'Outside span')
  return {
    dates: rows.length,
    within_span: inSpan.length,
    archive_absent: sum(inSpan, (r) => +!r.g),
    no_valid_in_grid: sum(inSpan, (r) => +(r.g?.[2] === 0)),
    dates_with_readings: sum(inSpan, (r) => +(r.g?.[2] > 0)),
    eligible_dates: sum(inSpan, (r) => +!!r.g?.[12]),
    flagged_dates: sum(inSpan, (r) => +(r.g?.[6] > 0)),
    valid_slots: sum(inSpan, (r) => r.g?.[2]),
    expected_slots: sum(inSpan, (r) => r.g?.[1]),
    missing_slots: sum(inSpan, (r) => r.g?.[3]),
    invalid_slots: sum(inSpan, (r) => r.g?.[4]),
    scored: sum(inSpan, (r) => r.g?.[5]),
    flagged: sum(inSpan, (r) => r.g?.[6]),
    ...Object.fromEntries(
      outcomes.flatMap((outcome, k) => {
        const paired = inSpan.filter((r) => r.effects[k] !== null)
        return [
          ['n', paired.length],
          ['target', mean(paired.map((r) => r.base[k]))],
          ['control', mean(paired.map((r) => r.references[k]))],
          ['delta', mean(paired.map((r) => r.effects[k]))],
        ].map(([name, v]) => [outcome + '_' + name, v])
      }),
    ),
  }
}

export function movement(values) {
  const available = values.map((v, i) => [v, i]).filter(([v]) => v != null)
  if (available.length < 2) return null
  const low = available.reduce((a, b) => (a[0] <= b[0] ? a : b))
  const high = available.reduce((a, b) => (a[0] >= b[0] ? a : b))
  const steps = available
    .filter(([, i]) => i && values[i - 1] != null)
    .map(([v, i]) => [v - values[i - 1], i])
  const biggest = steps.length
    ? steps.reduce((a, b) => (Math.abs(a[0]) >= Math.abs(b[0]) ? a : b))
    : null
  const last = available.at(-1),
    first = available[0]
  return { first, last, low, high, biggest, net: last[0] - first[0] }
}
