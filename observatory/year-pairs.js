// Descriptive year comparisons on the same Gregorian month and day.
// Series IDs are explicit. Never join two stations by unit or infer field strength
// from image colors. Monthly composites cannot supply independent daily values.
const channels = [
  ['fchuH', 'Fort Churchill · H · 7–9 Hz', 'dB'],
  ['fchuD', 'Fort Churchill · D · 7–9 Hz', 'dB'],
  ['VERNS', 'Vernadsky · NS', 'Hz'],
  ['VEREW', 'Vernadsky · EW', 'Hz'],
  ['SOUNS', 'SOUSY · NS', 'Hz'],
  ['SOUEW', 'SOUSY · EW', 'Hz'],
  ['SNNS', 'Sierra Nevada · NS', 'Hz'],
  ['SNEW', 'Sierra Nevada · EW', 'Hz'],
  ['NCKEz', 'Nagycenk · vertical electric', 'Hz'],
  ['HRNEW', 'Hornsund · EW daily peak', 'pT'],
  ['sample', 'Tomsk · partial day', 'Hz'],
]
const patterns = [
  ['jan1', 'Nagycenk · January template', 'r'],
  ['jul1', 'Nagycenk · July template', 'r'],
]
const inventories = [
  ['fchu', 'Fort Churchill · 00:00–00:03 UTC available', 'pp'],
  ['esk', 'Eskdalemuir · listings', 'pp'],
  ['kil', 'Kilpisjärvi · listings', 'pp'],
  ['abi', 'Abisko · listings', 'pp'],
  ['ath', 'Athabasca · listings', 'pp'],
  ['captures', 'Tomsk · days with captures', 'pp'],
  ['feed', 'GCI · days with export rows', 'pp'],
]
const siteNames = { VER: 'Vernadsky', SOU: 'SOUSY' }

function median(values) {
  if (!values.length) return null
  const sorted = [...values].sort((a, b) => a - b)
  const i = Math.floor(sorted.length / 2)
  return sorted.length % 2 ? sorted[i] : (sorted[i - 1] + sorted[i]) / 2
}

// Pair by calendar labels, without changing the source timezone. UTC here
// only provides Gregorian date arithmetic independent of browser locale.
function calendar(row) {
  const begin = Date.UTC(row.year, 0, 1)
  const days = (Date.UTC(row.year + 1, 0, 1) - begin) / 86400000
  if (row.days !== days)
    throw Error('Unexpected calendar length for ' + row.year)
  return Array.from({ length: days }, (_, i) =>
    new Date(begin + i * 86400000).toISOString().slice(0, 10),
  )
}

function matchedDates(first, second, through) {
  if (
    through !== undefined &&
    (!/^\d{4}-\d{2}-\d{2}$/.test(through) ||
      !Number.isFinite(Date.parse(through)) ||
      new Date(through).toISOString().slice(0, 10) !== through)
  )
    throw RangeError('Expected a valid YYYY-MM-DD cutoff')
  const left = new Map(calendar(first).map((d, i) => [d.slice(5), i]))
  const matches = []
  calendar(second).forEach((d, j) => {
    const i = left.get(d.slice(5))
    if (i !== undefined && (!through || d <= through)) matches.push([i, j])
  })
  return matches
}

function side(archive, values, key, days, column, kind) {
  const isMask = kind === 'mask'
  const binary = isMask || kind === 'inventory'
  const source = isMask ? archive.spectra?.[key] : values[key]
  if (
    source != null &&
    (source.length !== archive.days ||
      (isMask
        ? typeof source !== 'string' || /[^01]/.test(source)
        : !Array.isArray(source)))
  )
    throw Error('Invalid daily data for ' + key + ' in ' + archive.year)
  let flagged = 0,
    present = 0
  const data = days.map((pair) => {
    const i = pair[column]
    const v = source?.[i]
    if (v == null || (!isMask && !Number.isFinite(v))) return null
    if (binary) {
      // A zero is known absence in the *product*. Null remains unknown.
      const yes = Number(v) > 0
      if (yes) present++
      return Number(yes)
    }
    present++
    if (kind === 'pattern' && values.flag1?.[i] !== 0) {
      flagged++
      return null
    }
    return v
  })
  const valid = data.filter((v) => v != null)
  return {
    data,
    summary: {
      available: valid.length,
      missing: days.length - valid.length - flagged,
      flagged,
      median: binary ? null : median(valid),
      present,
      total: days.length,
      supported: source != null,
    },
  }
}

// 'n' is the number of paired values (or paired known statuses for coverage).
// Paired medians describe the shared subset. Delta is the median of the daily
// changes, which generally differs from the difference of those medians.
function compareSeries(spec, kind, years, values, days) {
  const [key, label, unit] = spec
  const [a, b] = years.map((year, col) =>
    side(year, values[year.year] ?? {}, key, days, col, kind),
  )
  if (!a.summary.supported && !b.summary.supported) return null
  const x = [],
    y = []
  for (let i = 0; i < days.length; i++) {
    if (a.data[i] == null || b.data[i] == null) continue
    x.push(a.data[i])
    y.push(b.data[i])
  }
  const n = x.length
  const onlyLeft = a.summary.available - n
  const onlyRight = b.summary.available - n
  const row = {
    key,
    label,
    unit,
    kind,
    left: a.summary,
    right: b.summary,
    n,
    onlyLeft,
    onlyRight,
    neither: days.length - n - onlyLeft - onlyRight,
  }
  if (kind === 'mask' || kind === 'inventory') {
    const l = x.filter(Boolean).length,
      r = y.filter(Boolean).length
    return {
      ...row,
      pairedLeft: n ? (100 * l) / n : null,
      pairedRight: n ? (100 * r) / n : null,
      delta: n ? (100 * (r - l)) / n : null,
      bothPresent: x.filter((v, i) => v && y[i]).length,
    }
  }
  return {
    ...row,
    pairedLeft: median(x),
    pairedRight: median(y),
    delta: median(y.map((v, i) => v - x[i])),
  }
}

/**
 * Compare two years from data/years/index.json and data/years/values.json.
 * Optional through is the last included ISO date, useful for a partial year.
 * Missing includes unsupported calendar dates and does not establish downtime.
 * An absent series in one year stays visible with no paired estimate.
 */
export function compareYears(
  index,
  values,
  year,
  next = year + 1,
  { through } = {},
) {
  const pair = [year, next].map((y) => index.years.find((r) => r.year === y))
  if (!pair[0] || !pair[1] || year >= next)
    throw RangeError('Expected two increasing archived years')
  const days = matchedDates(...pair, through)
  const collect = (specs, kind) =>
    specs.map((s) => compareSeries(s, kind, pair, values, days)).filter(Boolean)
  const sites = new Set(pair.flatMap((r) => Object.keys(r.spectra ?? {})))
  const masks = [...sites].map((key) => [
    key,
    (siteNames[key] ?? key) + ' · spectrogram days',
    'pp',
  ])
  return {
    year,
    next,
    days: days.length,
    signals: collect(channels, 'signal'),
    derived: collect(patterns, 'pattern'),
    coverage: [...collect(masks, 'mask'), ...collect(inventories, 'inventory')],
  }
}

export function compareAdjacent(index, values, options) {
  const years = new Set(index.years.map((r) => r.year))
  return [...years]
    .sort((a, b) => a - b)
    .filter((y) => years.has(y + 1))
    .map((y) => compareYears(index, values, y, y + 1, options))
}
