import assert from 'node:assert/strict'
import { liveWindow, nextCheck, cadence, timeLabel } from '../live-view.js'

const at = (time) => Date.parse('2026-12-13T' + time + 'Z')
const sample = (time, mode = 'fit', lag = 0) => liveWindow(at(time), mode, lag)
assert.equal(sample('00:00:00'), null)
assert.equal(sample('00:15:59'), null)
assert.equal(sample('00:16:00').end, 10)
assert.equal(sample('01:39:42', 'original'), null)
assert.equal(sample('01:39:42', 'fit', 9), null)
assert.equal(sample('01:39:42', 'fit', 3).end, 60)
for (const [time, lastColumn] of [
  ['01:16:17', 120],
  ['01:33:17', 123],
  ['01:39:42', 126],
]) {
  const r = sample(time)
  assert.equal(r.x + r.wide - 1, lastColumn)
}
assert.equal(sample('01:45:59', 'follow').start, 0)
assert.equal(
  sample('18:39:00', 'follow').end - sample('18:39:00', 'follow').start,
  144,
)
assert.equal(timeLabel(1400), '23:20')
assert.equal(timeLabel(90), '01:30')
assert.equal(nextCheck(at('01:45:59')), at('01:46:00'))
assert.equal(nextCheck(at('23:56:00')), Date.parse('2026-12-14T00:06:00Z'))
for (let minute = 0; minute < 24 * 60; minute++) {
  const ms = at('00:00:00') + minute * 60_000
  assert.ok(nextCheck(ms) > ms && nextCheck(ms) <= ms + cadence)
  for (const mode of ['fit', 'follow']) {
    const r = liveWindow(ms, mode)
    if (r) {
      assert.ok(r.end <= minute && r.end > r.start && r.start >= 0)
      assert.ok(r.x >= 101 && r.wide > 0 && r.x + r.wide <= 532)
      if (mode === 'follow') assert.ok(r.end - r.start <= 144)
    }
  }
}
console.log(
  'Passed original, delay, rollover, measured crop edges, and both windows for all 1,440 UTC minutes.',
)
