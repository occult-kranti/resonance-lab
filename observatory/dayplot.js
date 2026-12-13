// The point at h + ½ represents [h, h + 1) UTC. No line spans an unsupported bin.
const active = new WeakMap()
let nextPlot = 0
const number = (v) => {
  if (typeof v === 'string' && v.trim()) v = Number(v)
  return Number.isFinite(v) ? v : null
}
const hour = (h) => String(h).padStart(2, '0') + ':00'
const clamp = (v, lo, hi) => Math.min(Math.max(lo, v), hi)

function eventWithinDay(date, instant) {
  if (!instant) return null
  const time = String(instant).trim()
  if (!/^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}/.test(time)) return null
  const stamp = Date.parse(
    /(Z|[+-]\d{2}:?\d{2})$/i.test(time) ? time : time + 'Z',
  )
  const elapsed = (stamp - Date.parse(date + 'T00:00:00Z')) / 3600000
  if (!(elapsed >= 0 && elapsed < 24)) return null
  const iso = new Date(stamp).toISOString()
  return {
    hour: elapsed,
    label: iso.slice(11, iso.slice(17, 19) === '00' ? 16 : 19) + ' UTC',
  }
}

/** Render 24 hourly slots or one daily summary. Call the returned function on unmount. */
export function drawDayPlot(
  node,
  { values = [], baseline = [], z = [], unit = '', date, instant },
) {
  active.get(node)?.()
  node.replaceChildren()
  const daily = values.length === 1
  const event = eventWithinDay(date, instant)
  const rows = d3.range(daily ? 1 : 24).map((i) => {
    const value = number(values[i]),
      typical = number(baseline[i])
    const score = value === null ? null : number(z[i])
    return {
      i,
      value,
      typical,
      score,
      flagged: score !== null && Math.abs(score) > 3.5,
    }
  })
  const all = rows.flatMap((r) => [r.value, r.typical]).filter(Number.isFinite)
  const missing = rows.filter((r) => r.value === null)
  const flags = rows.filter((r) => r.flagged)
  const hasBaseline = rows.some((r) => r.typical !== null)
  const format = d3.format('.6~g')
  const measured = (v) =>
    v === null ? 'Missing' : (format(v) + ' ' + unit).trim()
  const period = (r) =>
    daily ? date : hour(r.i) + '–' + hour(r.i + 1) + ' UTC'
  const scoreText = (r) => {
    if (r.score === null) return 'Not scored'
    // A rounded score of 3.50 must not appear to exceed the strict threshold.
    if (r.flagged && Math.abs(r.score) < 3.505)
      return r.score < 0 ? '< −3.50 · flagged' : '> +3.50 · flagged'
    return d3.format('+.2f')(r.score) + (r.flagged ? ' · flagged' : '')
  }
  const label = daily ? 'Daily baseline' : 'Same-hour baseline'
  const hatch = 'sr-gap-' + ++nextPlot
  const figure = d3.select(node).append('figure').attr('class', 'sr-dayplot')
  const legend = figure.append('figcaption')
  function key(type, text) {
    const entry = legend.append('span')
    entry
      .append('i')
      .attr('class', 'dp-' + type)
      .attr('aria-hidden', 'true')
    entry.append('span').text(text)
  }
  key('value', 'Observed' + (unit ? ' (' + unit + ')' : ''))
  if (hasBaseline) key('base', label)
  if (flags.length) key('flag', '|z| > 3.5')
  if (missing.length) key('gap', 'Missing')
  if (event) key('event', 'Event ' + event.label)
  else if (!daily) legend.append('span').attr('class', 'dp-zone').text('UTC')

  let observer
  function cleanup() {
    observer?.disconnect()
    figure.remove()
    if (active.get(node) === cleanup) active.delete(node)
  }
  active.set(node, cleanup)
  if (!all.length) {
    figure
      .append('p')
      .attr('class', 'dp-empty')
      .text('No observations or baseline available for ' + date + '.')
    return cleanup
  }

  // Daily products have no point on an intraday time axis. Compare categories instead.
  const svg = figure
    .append('svg')
    .attr('tabindex', 0)
    .attr('role', daily ? 'img' : 'slider')
    .attr(
      'aria-label',
      daily
        ? [
            date,
            'Observed ' + measured(rows[0].value),
            label + ' ' + measured(rows[0].typical),
            'Robust z ' + scoreText(rows[0]),
          ].join('. ')
        : 'UTC hour on ' + date + '. Use the arrow keys to inspect each hour.',
    )
  if (!daily)
    svg
      .attr('aria-valuemin', 0)
      .attr('aria-valuemax', 23)
      .attr('aria-valuenow', 0)
  const tip = figure
    .append('div')
    .attr('class', 'dp-tip')
    .attr('aria-hidden', true)
    .property('hidden', true)
  const heading = tip.append('strong')
  const fields = ['Observed', 'Baseline', 'Robust z'].map((name) => {
    const row = tip.append('div')
    row.append('span').text(name)
    return row.append('b')
  })

  let current = 0,
    width = 0,
    x,
    y,
    cursor,
    line,
    target
  function describe(r) {
    if (!daily)
      svg
        .attr('aria-valuenow', r.i)
        .attr(
          'aria-valuetext',
          [
            period(r),
            'observed ' + measured(r.value),
            label + ' ' + measured(r.typical),
            'robust z ' + scoreText(r),
          ].join('. '),
        )
  }
  describe(rows[0])
  function hide() {
    tip.property('hidden', true)
    cursor?.attr('display', 'none')
  }
  function inspect(i) {
    if (!x) return
    current = i
    const r = rows[i]
    describe(r)
    heading.text(period(r))
    fields[0].text(measured(r.value))
    fields[1].text(measured(r.typical))
    fields[2].text(scoreText(r)).classed('dp-hot', r.flagged)
    tip.property('hidden', false)
    const px = x(i + 0.5)
    const tw = tip.node().offsetWidth
    const left = px + tw + 16 < width ? px + 12 : px - tw - 12
    tip.style('left', clamp(left, 0, width - tw) + 'px')
    const pointY = y(r.value ?? r.typical ?? y.domain()[0])
    const overlaps = left < 0 || daily
    const placeAbove = pointY > svg.node().clientHeight / 2
    tip
      .style('top', overlaps ? (placeAbove ? '0' : 'auto') : null)
      .style('bottom', overlaps && !placeAbove ? '0' : null)
      .style('transform', overlaps ? 'none' : null)
    if (!daily) {
      cursor.attr('display', null)
      line.attr('x1', px).attr('x2', px)
      target
        .attr('cx', px)
        .attr('cy', pointY)
        .attr('display', r.value === null ? 'none' : null)
    }
  }
  function point(e) {
    if (!x) return
    const [px] = d3.pointer(e, svg.node())
    inspect(daily ? 0 : clamp(Math.floor(x.invert(px)), 0, 23))
  }
  svg
    .on('pointerdown pointermove', point)
    .on('pointerleave', (e) => {
      if (e.pointerType !== 'touch') hide()
    })
    .on('pointercancel blur', hide)
    .on('focus', () => inspect(current))
    .on('keydown', (e) => {
      if (e.key === 'Escape') {
        hide()
        return
      }
      if (daily) return
      const moves = {
        ArrowLeft: current - 1,
        ArrowDown: current - 1,
        ArrowRight: current + 1,
        ArrowUp: current + 1,
        Home: 0,
        End: 23,
      }
      if (Object.hasOwn(moves, e.key)) {
        e.preventDefault()
        inspect(clamp(moves[e.key], 0, 23))
      }
    })

  function render() {
    const w = figure.node().clientWidth
    if (!w || width === w) return
    width = w
    hide()
    const height = w < 500 ? 236 : 256
    const top = 15,
      bottom = height - 31
    const [min, max] = d3.extent(all)
    const pad = (max - min) * 0.1 || Math.abs(max) * 0.015 || 0.05
    y = d3.scaleLinear([min - pad, max + pad], [bottom, top]).nice(5)
    const tick = y.tickFormat(5)
    const left = 10 + d3.max(y.ticks(5), (v) => tick(v).length) * 7
    const right = w - 9
    x = d3.scaleLinear([0, daily ? 2 : 24], [left, right])
    svg.attr('viewBox', '0 0 ' + w + ' ' + height).attr('height', height)
    svg.selectAll('*').remove()
    const plot = svg.append('g').attr('aria-hidden', true)
    plot
      .append('g')
      .attr('class', 'dp-axis')
      .attr('transform', 'translate(' + left + ',0)')
      .call(
        d3
          .axisLeft(y)
          .ticks(5)
          .tickPadding(8)
          .tickSize(left - right),
      )
    const ticks = daily
      ? [0.5, 1.5]
      : d3.range(0, 25, w < 320 ? 8 : w < 510 ? 6 : w < 760 ? 4 : 3)
    plot
      .append('g')
      .attr('class', 'dp-axis dp-hours')
      .attr('transform', 'translate(0,' + bottom + ')')
      .call(
        d3
          .axisBottom(x)
          .tickValues(ticks)
          .tickSize(0)
          .tickPadding(11)
          .tickFormat((v) =>
            daily ? (v === 0.5 ? 'Observed' : 'Baseline') : hour(v),
          ),
      )
      .selectAll('text')
      .attr('text-anchor', (v) =>
        daily ? 'middle' : v === 0 ? 'start' : v === 24 ? 'end' : 'middle',
      )

    if (!daily && missing.length) {
      svg
        .append('defs')
        .append('pattern')
        .attr('id', hatch)
        .attr('patternUnits', 'userSpaceOnUse')
        .attr('width', 6)
        .attr('height', 6)
        .append('path')
        .attr('d', 'M-1,1L1,-1 M0,6L6,0 M5,7L7,5')
        .attr('class', 'dp-hatch')
      plot
        .selectAll('rect')
        .data(missing)
        .join('rect')
        .attr('x', (r) => x(r.i))
        .attr('y', top)
        .attr('width', x(1) - x(0))
        .attr('height', bottom - top)
        .attr('fill', 'url(#' + hatch + ')')
    }
    if (!daily && event) {
      const px = x(event.hour)
      plot
        .append('path')
        .attr('class', 'dp-time')
        .attr('d', 'M' + px + ',' + top + 'V' + bottom)
      plot
        .append('path')
        .attr('class', 'dp-pin')
        .attr('transform', 'translate(' + px + ',' + top + ')')
        .attr('d', 'M-5,-7H5L0,0Z')
    }

    function trace(field, cls) {
      const center = (r) => x(daily && field === 'typical' ? 1.5 : r.i + 0.5)
      const points = rows.filter((r) => r[field] !== null)
      if (!daily) {
        const path = d3
          .line()
          .defined((r) => r[field] !== null)
          .x(center)
          .y((r) => y(r[field]))
        plot
          .append('path')
          .attr('class', 'dp-line dp-' + cls)
          .attr('d', path(rows))
      }
      plot
        .append('g')
        .selectAll('circle')
        .data(points)
        .join('circle')
        .attr('class', 'dp-point dp-' + cls)
        .attr('r', daily ? 4.5 : field === 'value' ? 2.7 : 1.7)
        .attr('cx', center)
        .attr('cy', (r) => y(r[field]))
      if (daily) {
        const r = rows[0]
        plot
          .append('text')
          .attr('class', 'dp-data dp-' + cls)
          .attr('text-anchor', 'middle')
          .attr('x', center(r))
          .attr('y', r[field] === null ? (top + bottom) / 2 : y(r[field]) - 12)
          .text(r[field] === null ? 'Missing' : format(r[field]))
      }
    }
    trace('typical', 'base')
    trace('value', 'value')
    plot
      .append('g')
      .selectAll('path')
      .data(flags)
      .join('path')
      .attr('class', 'dp-anomaly')
      .attr(
        'transform',
        (r) => 'translate(' + x(r.i + 0.5) + ',' + y(r.value) + ')',
      )
      .attr('d', 'M0,-6L6,0L0,6L-6,0Z')
    cursor = plot.append('g').attr('class', 'dp-cursor').attr('display', 'none')
    line = cursor.append('line').attr('y1', top).attr('y2', bottom)
    target = cursor.append('circle').attr('r', 5)
    if (document.activeElement === svg.node()) inspect(current)
  }
  observer = new ResizeObserver(render)
  observer.observe(figure.node())
  render()
  return cleanup
}
