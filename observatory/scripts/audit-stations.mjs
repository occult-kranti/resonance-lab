import { camera } from '../globe.js'
import { readFileSync } from 'node:fs'
import assert from 'node:assert/strict'

const points=JSON.parse(readFileSync(new URL('../data/stations.json',import.meta.url)))
assert.equal(new Set(points.map(p=>p.id)).size,points.length)
const cam=camera(38,26)
const overlaps=[]
for (const p of points) {
  assert(Math.abs(p.lat)<=90 && Math.abs(p.lon)<=180)
  assert.equal(new URL(p.source).protocol,'https:')
  const [x,y,z]=cam.project(p.lat,p.lon)
  if (z<=0) { console.log(p.id, 'rear hemisphere'); continue }
  for (const q of points.filter(q=>q.id>p.id)){
    const [a,b,c]=cam.project(q.lat,q.lon)
    const d=320*.437*Math.hypot(x-a,y-b)
    if (c>0 && d<14) overlaps.push([p.id,q.id,d.toFixed(2)])
  }
}
assert(points.find(p=>p.id==='VER').lat<0)
assert(points.find(p=>p.id==='SOU').lat>0)
console.log('Overlapping halos in 430 × 320 view (CSS px)',overlaps)
