import { readFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import assert from 'node:assert/strict'
import { camera } from '../globe.js'

const jpeg = readFileSync(new URL('../globe/august-2004.jpg', import.meta.url))
assert.equal(createHash('sha256').update(jpeg).digest('hex'), '594d132b6110756214ac1927abca0048a8b88f03677e9e3ed1fe4097474ba89f')
const meridian = camera(0,0)
assert.deepEqual(meridian.unproject(0,0), [0,0])
assert.deepEqual(meridian.unproject(0,-1), [90,0])
assert.deepEqual(meridian.unproject(1,0), [0,90])
assert.equal(meridian.unproject(1,1),null)
assert.equal(meridian.project(0,180)[2], -1)
let count = 0
for (const cam of [meridian, camera(38,26),camera(90,3),camera(-28,179)]) {
  for (let a=-89;a<=89;a+=2) for (let b=-180;b<180;b+=3) {
    const [x,y,z] = cam.project(a,b)
    assert(Math.abs(x*x+y*y+z*z-1)<1e-12)
    if (z < .0001) continue
    const [u,v]=cam.unproject(x,y)
    assert(Math.abs(a-u)<1e-7)
    assert(Math.abs((b-v+540)%360-180)<1e-7)
    ++count
  }
}
console.log('Asset, visibility and round-trip checks passed:',count)
