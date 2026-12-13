// Recompute every same-day descriptive comparison with the browser's own engine.
import { readFileSync, writeFileSync } from 'node:fs'
import { gunzipSync } from 'node:zlib'
import { indexSeries, exposure, compareDays, summary } from '../event-model.js'
const read = (n) =>
  JSON.parse(
    gunzipSync(
      readFileSync(new URL('../data/' + n + '.json.gz', import.meta.url)),
    ),
  )
const book = read('event-book'),
  series = read('event-days').map(indexSeries)
const fmt = (v) =>
  v == null
    ? ''
    : typeof v === 'number'
      ? String(Number(v.toPrecision(11)))
      : '"' + String(v).replace(/"/g, '""') + '"'
const lines = []
for (const ev of book.events) {
  const design = exposure(book, ev)
  for (const s of series) {
    const rows = compareDays(book, s, design, {
      filter: (_, d) => d >= s.start && d <= s.end,
    })
    const item = {
      group: ev.group,
      label: ev.label,
      series: [s.station, s.channel, s.mode, s.metric].join(' '),
      start: s.start,
      end: s.end,
      ...summary(rows),
    }
    if (!lines.length) lines.push(Object.keys(item).join(','))
    lines.push(Object.values(item).map(fmt).join(','))
  }
}
console.log(lines.length - 1, 'same-day series comparisons')
writeFileSync(
  new URL('../data/event-summary.csv', import.meta.url),
  lines.join('\n') + '\n',
)
