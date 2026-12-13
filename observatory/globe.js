// Orthographic projection, camera axis +Z, screen coordinates east and down.
const DEG = Math.PI / 180
const clamp = (x, min, max) => Math.max(min, Math.min(max, x))
const safe = (point) =>
  Number.isFinite(point.lat) &&
  Number.isFinite(point.lon) &&
  Math.abs(point.lat) <= 90 &&
  Math.abs(point.lon) <= 180

export function camera(latitude, longitude) {
  const lat = latitude * DEG,
    lon = longitude * DEG,
    c = Math.cos(lat),
    s = Math.sin(lat)
  return {
    project(latitude, longitude) {
      const a = latitude * DEG,
        b = longitude * DEG - lon
      const r = Math.cos(a),
        y = Math.sin(a),
        z = Math.cos(b) * r
      return [Math.sin(b) * r, s * z - c * y, c * z + s * y]
    },
    unproject(x, y) {
      const zz = 1 - x * x - y * y
      if (zz < -1e-10) return null
      const z = Math.sqrt(Math.max(0, zz))
      const longitude = lon + Math.atan2(x, z * c + y * s)
      return [
        Math.asin(clamp(z * s - y * c, -1, 1)) / DEG,
        ((longitude / DEG + 540) % 360) - 180,
      ]
    },
  }
}

let texture
function getTexture() {
  return (texture ??= (async () => {
    const img = new Image()
    img.src = new URL('./globe/august-2004.jpg', import.meta.url).href
    await img.decode()
    const canvas = document.createElement('canvas')
    const w = (canvas.width = 2700),
      h = (canvas.height = 1350)
    const ctx = canvas.getContext('2d')
    ctx.drawImage(img, 0, 0, w, h)
    // Night palette derived only from daytime topography, no artificial lights.
    const pixels = ctx.getImageData(0, 0, w, h).data
    for (let i = 0; i < pixels.length; i += 4) {
      const r = pixels[i],
        g = pixels[i + 1],
        b = pixels[i + 2]
      const land = clamp((g - b + 19) / 24, 0, 1)
      const light = (r + 2 * g + b) / 4
      pixels[i] = 3 + 0.08 * b + land * (15 + 0.46 * light)
      pixels[i + 1] = 13 + 0.23 * b + land * (56 + 0.47 * light)
      pixels[i + 2] = 25 + 0.33 * b + land * (52 + 0.32 * light)
    }
    return { w, h, pixels }
  })())
}

function sphere(map, cam, diameter, degree) {
  const canvas = document.createElement('canvas')
  canvas.width = canvas.height = diameter
  const ctx = canvas.getContext('2d')
  const frame = ctx.createImageData(diameter, diameter),
    output = frame.data
  const { w, h, pixels } = map
  for (let j = 0; j < diameter; ++j) {
    const y = (2 * j + 1) / diameter - 1
    for (let i = 0; i < diameter; ++i) {
      const x = (2 * i + 1) / diameter - 1
      const ll = cam.unproject(x, y)
      if (!ll) continue
      const [lat, lon] = ll
      const k =
        4 *
        (Math.min(h - 1, Math.floor(((90 - lat) * h) / 180)) * w +
          Math.floor(((lon + 180) * w) / 360))
      const m = 4 * (j * diameter + i),
        z = Math.sqrt(Math.max(0, 1 - x * x - y * y))
      const light = 0.31 + 0.86 * Math.max(0, 0.83 * z - 0.55 * x - 0.33 * y)
      const haze = (1 - z) ** 3 * (0.83 - 0.23 * x - 0.18 * y)
      let r = light * pixels[k] + 65 * haze,
        g = light * pixels[k + 1] + 175 * haze,
        b = light * pixels[k + 2] + 229 * haze
      if (degree) {
        // Zonal Legendre harmonic; colors show instantaneous sign, arbitrary normalization.
        const u = Math.sin(lat * DEG)
        let a = 1,
          p = u
        for (let n = 2; n <= degree; ++n)
          [a, p] = [p, ((2 * n - 1) * u * p - (n - 1) * a) / n]
        const amount = 0.86 * Math.sqrt(Math.abs(p))
        r += amount * ((p < 0 ? 255 : 63) - r)
        g += amount * ((p < 0 ? 175 : 235) - g)
        b += amount * ((p < 0 ? 65 : 211) - b)
      }
      output[m] = r
      output[m + 1] = g
      output[m + 2] = b
      output[m + 3] = 255
    }
  }
  ctx.putImageData(frame, 0, 0)
  return canvas
}

export function mountGlobe(
  container,
  { stations = [], selected, onSelect, mode = 0 } = {},
) {
  const points = stations.filter(safe)
  const canvas = document.createElement('canvas')
  canvas.style.cssText =
    'display:block;width:100%;height:100%;touch-action:pan-y pinch-zoom;cursor:grab'
  canvas.setAttribute('role', 'img')
  canvas.tabIndex = 0
  canvas.setAttribute(
    'aria-keyshortcuts',
    'ArrowLeft ArrowRight ArrowUp ArrowDown Home' +
      (points.length ? ' PageUp PageDown' : ''),
  )
  canvas.setAttribute(
    'aria-description',
    'Use arrow keys to rotate, Home for the initial view.' +
      (points.length
        ? ' Page Up or Page Down selects a station. Tap again for an overlapping station.'
        : ''),
  )
  container.append(canvas)
  const ctx = canvas.getContext('2d')
  let lat = 38,
    lon = 26,
    frame,
    drag,
    map,
    closed = false,
    hits = []
  let width, height, radius
  function focus() {
    const station = points.find((p) => p.id === selected)
    if (
      station &&
      camera(lat, lon).project(station.lat, station.lon)[2] < 0.55
    ) {
      lat = station.lat
      lon = station.lon
    }
  }
  focus()

  function ring(r) {
    ctx.beginPath()
    ctx.arc(0, 0, r, 0, 2 * Math.PI)
  }
  function draw() {
    if (closed || !map) return
    const dpr = Math.min(window.devicePixelRatio || 1, 2)
    width = canvas.clientWidth
    height = canvas.clientHeight
    radius = Math.min(width, height) * 0.437
    if (!radius) return
    canvas.width = Math.round(width * dpr)
    canvas.height = Math.round(height * dpr)
    ctx.scale(dpr, dpr)
    ctx.translate(width / 2, height / 2)
    const cam = camera(lat, lon)
    const size = Math.ceil(Math.min(drag ? 192 : 1200, 2 * radius * dpr))
    const surface = sphere(map, cam, size, mode)
    const haze = ctx.createRadialGradient(
      0,
      0,
      radius * 0.97,
      0,
      0,
      radius * 1.17,
    )
    haze.addColorStop(0, 'rgba(103,220,255,.62)')
    haze.addColorStop(0.21, 'rgba(66,185,254,.21)')
    haze.addColorStop(0.46, 'rgba(66,171,249,.07)')
    haze.addColorStop(1, 'rgba(52,146,245,0)')
    ctx.fillStyle = haze
    ring(radius * 1.17)
    ctx.fill()
    ctx.drawImage(surface, -radius, -radius, radius * 2, radius * 2)
    ctx.lineWidth = 0.65
    ctx.strokeStyle = '#b2f6ffb8'
    ring(radius)
    ctx.stroke()
    ctx.strokeStyle = '#80dfff48'
    ring(radius * 1.055)
    ctx.stroke()

    function trace(start, end, f) {
      let visible = false
      for (let n = start; n <= end; n += 2) {
        const [x, y, z] = f(n)
        if (z > 0) ctx[visible ? 'lineTo' : 'moveTo'](x * radius, y * radius)
        visible = z > 0
      }
    }
    ctx.strokeStyle = '#caf4ff3b'
    ctx.lineWidth = 0.55
    ctx.beginPath()
    for (let a = -75; a <= 75; a += 15)
      trace(-180, 180, (b) => cam.project(a, b))
    for (let b = -180; b < 180; b += 15)
      trace(-90, 90, (a) => cam.project(a, b))
    ctx.stroke()

    hits = []
    for (const p of points) {
      const [x, y, z] = cam.project(p.lat, p.lon)
      if (z > 0) hits.push({ p, x: x * radius, y: y * radius })
    }
    hits.sort(
      (a, b) => Number(a.p.id === selected) - Number(b.p.id === selected),
    )
    for (const { p, x, y } of hits) {
      ctx.save()
      ctx.translate(x, y)
      const active = p.id === selected
      const color = active ? '#ffc567' : '#5ce3bd'
      ctx.fillStyle = color + '25'
      ctx.strokeStyle = color + 'bc'
      ctx.lineWidth = 1
      ring(active ? 11 : 7)
      ctx.fill()
      ctx.stroke()
      ctx.shadowBlur = 10
      ctx.shadowColor = color
      ctx.fillStyle = color
      ctx.strokeStyle = '#071820'
      ctx.lineWidth = 1.5
      ring(active ? 5.5 : 4)
      ctx.fill()
      ctx.stroke()
      ctx.restore()
    }
    const current = points.find((p) => p.id === selected)
    const model = mode
      ? 'Idealized zonal harmonic degree ' +
        mode +
        '. ' +
        (+mode + 1) +
        ' latitude bands alternate between positive and negative, starting positive at the north pole.'
      : 'Earth, station projection.'
    canvas.setAttribute(
      'aria-label',
      model +
        (current ? ' Selected: ' + current.name + '.' : '') +
        (points.length
          ? ' Visible stations: ' +
            (hits.map((h) => h.p.name).join(', ') || 'none') +
            '.'
          : ''),
    )
  }
  function queue() {
    cancelAnimationFrame(frame)
    if (!closed) frame = requestAnimationFrame(draw)
  }
  const observer = new ResizeObserver(queue)
  observer.observe(container)
  const fallback = document.createTextNode('Globe texture unavailable.')
  getTexture()
    .then((t) => {
      map = t
      queue()
    })
    .catch(() => {
      if (!closed) canvas.replaceWith(fallback)
    })
  function nearby(e) {
    const rect = canvas.getBoundingClientRect()
    const x = e.clientX - rect.left - width / 2,
      y = e.clientY - rect.top - height / 2
    return hits
      .map((h) => ({ p: h.p, d: Math.hypot(h.x - x, h.y - y) }))
      .filter((h) => h.d <= 14)
      .sort((a, b) => a.d - b.d || points.indexOf(a.p) - points.indexOf(b.p))
  }
  function nextMarker(e) {
    const matches = nearby(e)
    if (!matches.length) return
    // Preserve exact projected locations. A second tap can reach the obscured pin.
    const cluster = matches.filter((h) => h.d - matches[0].d < 7)
    return cluster[
      (cluster.findIndex((h) => h.p.id === selected) + 1) % cluster.length
    ].p
  }
  canvas.onpointerdown = (e) => {
    if (!e.isPrimary || e.button !== 0 || !radius) return
    canvas.setPointerCapture(e.pointerId)
    drag = { x: e.clientX, y: e.clientY, lat, lon }
    canvas.style.cursor = 'grabbing'
  }
  canvas.onkeydown = (e) => {
    if (e.ctrlKey || e.altKey || e.metaKey) return
    switch (e.key) {
      case 'ArrowRight':
        lon += 15
        break
      case 'ArrowLeft':
        lon -= 15
        break
      case 'ArrowUp':
        lat = Math.min(90, lat + 15)
        break
      case 'ArrowDown':
        lat = Math.max(-90, lat - 15)
        break
      case 'Home':
        lat = 38
        lon = 26
        break
      case 'PageDown':
      case 'PageUp': {
        if (!points.length) return
        const previous = points.findIndex((p) => p.id === selected)
        const step = e.key === 'PageDown' ? 1 : -1
        const first = step === 1 ? 0 : points.length - 1
        const index =
          previous === -1
            ? first
            : (previous + step + points.length) % points.length
        selected = points[index].id
        focus()
        onSelect?.(selected)
        break
      }
      default:
        return
    }
    lon = ((lon + 540) % 360) - 180
    e.preventDefault()
    queue()
  }
  canvas.onpointermove = (e) => {
    if (!e.isPrimary) return
    if (!drag) {
      const near = nearby(e)
      canvas.style.cursor = near.length ? 'pointer' : 'grab'
      const group = near.filter((h) => h.d - near[0].d < 7)
      canvas.title =
        group.map((h) => h.p.name).join(' · ') +
        (group.length > 1 ? ' — tap again to cycle' : '')
      return
    }
    const dx = e.clientX - drag.x,
      dy = e.clientY - drag.y
    if (Math.hypot(dx, dy) < 4 && !drag.moved) return
    drag.moved = true
    lat = clamp(drag.lat + dy / radius / DEG, -90, 90)
    lon = ((((drag.lon - dx / radius / DEG) % 360) + 540) % 360) - 180
    queue()
  }
  canvas.onpointerup =
    canvas.onpointercancel =
    canvas.onlostpointercapture =
      (e) => {
        if (!drag || !e.isPrimary) return
        const station = !drag.moved && e.type === 'pointerup' && nextMarker(e)
        drag = null
        canvas.style.cursor = 'grab'
        queue()
        if (station) {
          selected = station.id
          onSelect?.(selected)
        }
      }
  return {
    destroy() {
      closed = true
      observer.disconnect()
      cancelAnimationFrame(frame)
      canvas.remove()
      fallback.remove()
    },
    select(id) {
      selected = id
      focus()
      queue()
    },
    setMode(n) {
      mode = clamp(Math.round(n), 0, 20)
      queue()
    },
  }
}
