import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { compareAdjacent, compareYears } from '../year-pairs.js'

const read = (name) =>
  readFileSync(new URL('../data/' + name, import.meta.url), 'utf8')
const index = JSON.parse(read('years/index.json'))
const data = JSON.parse(read('years/values.json'))
const through = '2026-12-12'
// The regression snapshot is fixed. Live refreshes can add later years.
const all = compareAdjacent(index, data, { through }).filter(
  (p) => p.next <= 2026,
)
const rollover = compareAdjacent(
  {
    years: [
      { year: 2026, days: 365 },
      { year: 2027, days: 365 },
    ],
  },
  {},
  { through: '2027-01-01' },
)
assert.equal(rollover[0].days, 1)
assert.equal(all.length, 33)
assert.deepEqual(
  all.map((p) => [p.year, p.next]),
  Array.from({ length: 33 }, (_, i) => [1993 + i, 1994 + i]),
)
assert.throws(() => compareYears(index, data, 2026), RangeError)
assert.throws(() => compareYears(index, data, 2020, 2019), RangeError)
assert.throws(
  () => compareYears(index, data, 2024, 2025, { through: '2025-02-29' }),
  RangeError,
)

for (const pair of all) {
  assert.equal(pair.days, pair.next === 2026 ? 346 : 365)
  for (const r of [...pair.signals, ...pair.derived, ...pair.coverage]) {
    assert.equal(r.n + r.onlyLeft + r.onlyRight + r.neither, pair.days)
    assert.equal(r.n === 0, r.delta === null)
    assert.equal(r.n === 0, r.pairedLeft === null)
    assert.equal(r.n === 0, r.pairedRight === null)
    for (const side of [r.left, r.right]) {
      assert.equal(side.total, pair.days)
      assert.equal(side.available + side.missing + side.flagged, pair.days)
      assert.ok(side.available >= r.n)
    }
  }
}

// Cross-check every comparable signal from the source's ISO date labels,
// independently of index offsets and February leap-day arithmetic.
function reference(pairs) {
  if (!pairs.length) return null
  const sorted = pairs.map(([a, b]) => b - a).sort((a, b) => a - b)
  return (
    (sorted[Math.floor((sorted.length - 1) / 2)] +
      sorted[Math.floor(sorted.length / 2)]) /
    2
  )
}
let checked = 0
for (const s of JSON.parse(read('days.json'))) {
  if (s.mode !== 1 || !['frequency', 'peak'].includes(s.metric)) continue
  const records = new Map(
    s.dates.filter((r) => r[7] != null).map((r) => [r[0], r[7]]),
  )
  for (const p of all) {
    const row = p.signals.find((r) => r.key === s.station + s.channel)
    const pairs = []
    for (const [date, v] of records) {
      if (!date.startsWith(p.year + '-')) continue
      const next = p.next + date.slice(4)
      if (next <= through && records.has(next))
        pairs.push([v, records.get(next)])
    }
    if (!row) {
      assert.equal(pairs.length, 0)
      continue
    }
    assert.equal(row.n, pairs.length)
    assert.equal(row.delta, reference(pairs))
    assert.equal(row.unit, s.metric === 'peak' ? 'pT' : 'Hz')
    checked += pairs.length
  }
}
assert.ok(checked > 15000)

// Independent linear-power average from each 3-minute Fort Churchill product.
// Never combine channels or substitute the mean of logarithmic bin values.
if (index.tracks.fh) {
  const catalog = JSON.parse(read('recent/fchu-index.json'))
  const matched = new Map()
  for (const [date, entry] of Object.entries(catalog)) {
    const source = JSON.parse(read('recent/' + entry.product))
    assert.equal(source.date, date)
    assert.equal(source.duration, 180)
    assert.equal(source.start, '00:00:00Z')
    const year = date.slice(0, 4)
    const day = (Date.parse(date) - Date.parse(year + '-01-01')) / 86400000
    const bands = {}
    for (const k of ['H', 'D']) {
      const bins = source[k].slice(28, 36)
      assert.equal(bins.length, 8)
      const band = bins.includes(null)
        ? null
        : Number(
            (
              10 *
              Math.log10(bins.reduce((sum, v) => sum + 10 ** (v / 10), 0) / 8)
            ).toFixed(3),
          )
      assert.equal(data[year]['fchu' + k][day], band)
      bands[k] = band
    }
    matched.set(date, bands)
  }
  for (const p of all) {
    for (const k of ['H', 'D']) {
      const row = p.signals.find((r) => r.key === 'fchu' + k)
      if (!row) continue
      const pairs = []
      for (const [date, bands] of matched) {
        if (!date.startsWith(p.year + '-') || bands[k] == null) continue
        const target = p.next + date.slice(4)
        const other = matched.get(target)?.[k]
        if (target <= through && other != null) pairs.push([bands[k], other])
      }
      assert.equal(row.n, pairs.length)
      assert.equal(row.delta, reference(pairs))
      checked += pairs.length
    }
  }
}

// The polar plot masks are independent of the first-mode frequency traces.
const available = JSON.parse(read('dates.json'))
const invalid = JSON.parse(read('spectrum-exclusions.json'))
for (const k of ['SOU', 'VER']) {
  const accepted = new Set(available[k].filter((d) => !invalid[k].includes(d)))
  for (const p of all) {
    const row = p.coverage.find((r) => r.key === k)
    if (!row) continue
    const left = [...accepted].filter(
      (d) => d.startsWith(p.year + '-') && !d.endsWith('02-29'),
    )
    const right = [...accepted].filter(
      (d) => d.startsWith(p.next + '-') && !d.endsWith('02-29'),
    )
    assert.equal(row.left.present, left.length)
    assert.equal(row.right.present, right.length)
    assert.equal(
      row.bothPresent,
      left.filter((d) => accepted.has(p.next + d.slice(4))).length,
    )
    if (left.length && right.length) {
      assert.equal(row.n, 365)
      assert.equal(row.delta, (100 * (right.length - left.length)) / 365)
    } else assert.equal(row.delta, null)
  }
}
const p2015 = all.find((p) => p.year === 2015)
const sn = p2015.signals.find((r) => r.key === 'SNNS')
assert.equal(sn.n, 355)
assert.equal(sn.delta, -0.046875)
const hrn = all
  .find((p) => p.year === 2024)
  .signals.find((r) => r.key === 'HRNEW')
assert.equal(hrn.left.available, 152)
assert.equal(hrn.right.available, 212)
assert.equal(hrn.n, 0)
assert.equal(hrn.delta, null)
const exportRows = all.at(-1).coverage.find((r) => r.key === 'feed')
assert.equal(exportRows.n, 344)
assert.equal(exportRows.right.present, 260)
assert.equal(exportRows.right.missing, 2)
assert.equal(exportRows.unit, 'pp')

// Check the quality screen independently against dated template correlations.
const quality = new Map(
  read('nck-dpfv.csv')
    .trim()
    .split(/\r?\n/)
    .slice(1)
    .map((line) => line.split(','))
    .filter((r) => r[3] === '0' && r[1] && r[2])
    .map((r) => [r[0], r.slice(1, 3).map(Number)]),
)
for (const p of all)
  for (const r of p.derived) {
    const col = r.key === 'jan1' ? 0 : 1
    const pairs = []
    for (const [date, v] of quality) {
      if (!date.startsWith(p.year + '-')) continue
      const next = quality.get(p.next + date.slice(4))
      if (next) pairs.push([v[col], next[col]])
    }
    assert.equal(r.n, pairs.length)
    assert.equal(r.delta, reference(pairs))
  }
assert.equal(p2015.derived[0].n, 236)

// A flagged zero, an unknown observation, a leap-day outlier, and an
// explicitly empty feed row must be distinguishable.
const fakeIndex = {
  years: [
    { year: 2020, days: 366 },
    { year: 2021, days: 365 },
  ],
}
const blank = (days, points) => Object.assign(Array(days).fill(null), points)
const mock = {
  2020: {
    VERNS: blank(366, { 0: 0, 58: 40, 59: 999, 60: 10 }),
    jan1: blank(366, { 0: 0, 1: 0 }),
    flag1: blank(366, { 0: 1, 1: 0 }),
    feed: blank(366, { 0: 0, 1: 24, 2: 24 }),
  },
  2021: {
    VERNS: blank(365, { 0: 10, 58: 42, 59: 0 }),
    jan1: blank(365, { 0: 1, 1: 0.5 }),
    flag1: blank(365, { 0: 0, 1: 0 }),
    feed: blank(365, { 0: 24, 1: 24 }),
  },
}
const specialSignals = {
  2020: {
    fchuH: blank(366, { 59: 3, 60: -4 }),
    fchuD: blank(366, { 60: 0 }),
    fchu: blank(366, { 60: 1 }),
  },
  2021: {
    fchuH: blank(365, { 59: -6 }),
    fchuD: blank(365, { 59: 1.5 }),
    fchu: blank(365, { 59: 1 }),
  },
}
for (const key of ['esk', 'kil', 'abi', 'ath']) {
  specialSignals[2020][key] = blank(366, { 60: 0 })
  specialSignals[2021][key] = blank(365, { 59: 1 })
}
const fort = compareYears(fakeIndex, specialSignals, 2020)
assert.deepEqual(
  fort.signals.map((r) => [r.key, r.unit, r.n, r.delta]),
  [
    ['fchuH', 'dB', 1, -2],
    ['fchuD', 'dB', 1, 1.5],
  ],
)
assert.equal(fort.coverage.length, 5)
assert.equal(fort.coverage[0].bothPresent, 1)
assert.ok(
  fort.coverage
    .slice(1)
    .every((r) => r.delta === 100 && r.unit === 'pp' && r.bothPresent === 0),
)

const demo = compareYears(fakeIndex, mock, 2020)
assert.equal(demo.signals[0].n, 3)
assert.equal(demo.signals[0].delta, 2)
assert.equal(demo.signals[0].pairedRight - demo.signals[0].pairedLeft, 0)
assert.equal(demo.derived[0].left.flagged, 1)
assert.equal(demo.derived[0].n, 1)
assert.equal(demo.derived[0].delta, 0.5)
assert.equal(demo.coverage[0].n, 2)
assert.equal(demo.coverage[0].delta, 50)
assert.equal(demo.coverage[0].bothPresent, 1)
assert.equal(
  compareYears(fakeIndex, mock, 2020, 2021, { through: '2021-02-28' })
    .signals[0].n,
  2,
)
assert.equal(
  compareYears(fakeIndex, mock, 2020, 2021, { through: '2021-03-01' }).days,
  60,
)
assert.equal(
  compareAdjacent({ years: [index.years[0], index.years[2]] }, data).length,
  0,
)
assert.throws(
  () => compareYears(fakeIndex, { 2020: { VERNS: [1] } }, 2020),
  /Invalid daily data/,
)
console.log(
  'Passed all ' +
    all.length +
    ' adjacent years and independently checked ' +
    checked +
    ' daily signal pairs.',
)
