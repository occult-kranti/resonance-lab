export const $ = (q) => document.querySelector(q),
  $$ = (q) => [...document.querySelectorAll(q)]
export const state = {
  date: '2020-12-12',
  probe: 'VER',
  channel: 'NS',
  station: 'NCK',
  series: 'VER NS 1 frequency',
  context: '2020-12-12',
  expert: false,
  draw: () => {},
  clean: () => {},
}
export const esc = (s) =>
  String(s ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
export const icon = (name) =>
  `<svg class="icon" aria-hidden="true"><use href="vendor/icons.svg#${name}"/></svg>`
export const btn = (id, s, title, cl = '') =>
  `<button id="${id}" class="${cl}" title="${esc(title)}" aria-label="${esc(title)}">${s}</button>`
export const link = (key, name) =>
  `<a class="link" href="#${key}">${name} ${icon('arrow-up-right')}</a>`
export const download = (file, name = 'Download CSV') =>
  `<a class="button" download href="data/${file}">${icon('download')}${name}</a>`
export const doc = (key, label = 'Read methods') =>
  `<a href="${key}.md" data-doc="${key}.md" class="link">${label} ${icon('book-open')}</a>`
export const panel = (t, body, side = '', cl = '') =>
  `<section class="panel ${cl}"><div class="row"><h2>${t}</h2>${side}</div>${body}</section>`
export const title = (t, p, side = '') =>
  `<div class="heading"><div><h1>${t}</h1><p>${p}</p></div>${side}</div>`
export const n = (v, d = 3) =>
  v == null || v === '' || !isFinite(v)
    ? '—'
    : Number(v).toLocaleString('en-US', {
        minimumFractionDigits: d,
        maximumFractionDigits: d,
      })
export const pct = (v, d = 1) =>
  v == null || v === '' ? '—' : n(v * 100, d) + '%'
export const options = (a, sel) =>
  a
    .map((el) => {
      let [id, name] = Array.isArray(el) ? el : [el, el]
      return `<option value="${esc(id)}" ${String(id) === String(sel) ? 'selected' : ''}>${esc(name)}</option>`
    })
    .join('')
export const choose = (id, name, items, v) =>
  `<select id="${id}" aria-label="${name}" title="${name}">${options(items, v)}</select>`
export const field = (label, control) => `<label>${label}${control}</label>`
export const key = (label, col = 'var(--teal)') =>
  `<span class="key"><i style="background:${col}"></i>${label}</span>`
export const metrics = (items) =>
  `<div class="readouts">${items.map(([k, v]) => `<div><small>${k}</small><strong>${v}</strong></div>`).join('')}</div>`
export const table = (headers, rows) =>
  `<div class="scroll" tabindex="0"><table><thead><tr>${headers.map((c) => '<th>' + c + '</th>').join('')}</tr></thead><tbody>${rows.map((r) => '<tr>' + r.map((c) => '<td>' + (c ?? '—') + '</td>').join('') + '</tr>').join('')}</tbody></table>${rows.length ? '' : '<p>No matching records in this selection.</p>'}</div>`
export const day = (d) => d3.utcFormat('%d %b %Y')(new Date(d + 'T00:00:00Z'))
export const offset = (d, i) =>
  new Date(Date.parse(d) + 86400000 * i).toISOString().slice(0, 10)
export const seriesId = (x) =>
  [x.station, x.channel, x.mode, x.metric].join(' ')
export const unit = (x) =>
  ({
    frequency: 'Hz',
    amplitude: 'source units',
    peak: 'pT',
    p: 'pT/√Hz',
    psi: 'pT²',
    power: 'source units',
  })[x.metric] || 'source units'
export const render = (html) => {
  $('main').innerHTML = html
}
export const change = (id, fn) => {
  $('#' + id).onchange = (e) => fn(e.target.value)
}
export const click = (id, fn) => {
  $('#' + id).onclick = fn
}
const cache = new Map()
export function refreshArchive(index, values) {
  for (const key of cache.keys())
    if (key.startsWith('recent/')) cache.delete(key)
  cache.set('years/index.json', Promise.resolve(index))
  cache.set('years/values.json', Promise.resolve(values))
}
export function load(file) {
  if (!cache.has(file))
    cache.set(
      file,
      (async () => {
        const res = await fetch('data/' + file)
        if (!res.ok) throw Error(file + ' · ' + res.status)
        if (file.endsWith('.csv')) return d3.csvParse(await res.text())
        if (file.endsWith('.gz')) {
          const b = new Uint8Array(await res.arrayBuffer())
          if (b[0] !== 31 || b[1] !== 139) return b
          return new Uint8Array(
            await new Response(
              new Blob([b])
                .stream()
                .pipeThrough(new DecompressionStream('gzip')),
            ).arrayBuffer(),
          )
        }
        return res.json()
      })().catch((e) => {
        cache.delete(file)
        throw e
      }),
    )
  return cache.get(file)
}
export const loads = (...files) => Promise.all(files.map(load))
export function modal(label, html) {
  $('#detail').innerHTML =
    `<div class="row"><h2 id="modal-label">${label}</h2>${btn('close', icon('x'), 'Close', 'bare')}</div>${html}`
  click('close', () => $('#dialog').close())
  $('#dialog').setAttribute('aria-labelledby', 'modal-label')
  if (!$('#dialog').open) $('#dialog').showModal()
  $('#dialog').scrollTop = 0
}
export function tip(e, txt) {
  const el = $('#tip')
  el.hidden = !txt
  if (!txt) return
  el.textContent = txt
  el.style.left =
    Math.max(8, Math.min(innerWidth - el.offsetWidth - 10, e.clientX + 14)) +
    'px'
  el.style.top =
    Math.max(8, Math.min(innerHeight - el.offsetHeight - 10, e.clientY + 12)) +
    'px'
}
export function resize(el, fn) {
  let old = 0
  const ro = new ResizeObserver(() => {
    if (el.clientWidth && old !== el.clientWidth) {
      old = el.clientWidth
      fn(old)
    }
  })
  ro.observe(el)
  const c = state.clean
  state.clean = () => {
    ro.disconnect()
    c()
  }
}
export function plot(
  id,
  xlabels,
  lines,
  {
    height = 205,
    format = (v) => n(v),
    bars = false,
    low,
    high,
    ticks = 6,
  } = {},
) {
  const el = $('#' + id)
  const vals = lines
    .flatMap((l) => l[1])
    .filter((v) => v != null && isFinite(v))
  if (!vals.length) {
    el.innerHTML = '<p>No supported values for this selection.</p>'
    return
  }
  const [lo, hi] = d3.extent(vals),
    pad = (hi - lo) * 0.15 || 0.05
  el.classList.add('graph')
  el.setAttribute(
    'aria-label',
    lines.map((l) => l[0]).join(' and ') +
      ' · ' +
      xlabels[0] +
      ' to ' +
      xlabels.at(-1),
  )
  el.tabIndex = 0
  resize(el, (width) => {
    const a = width < 450 ? 44 : 54,
      b = width - 15,
      h = height - 28
    const x = d3.scaleLinear([0, Math.max(1, xlabels.length - 1)], [a, b]),
      y = d3
        .scaleLinear(
          [low ?? (bars ? Math.min(lo, 0) : lo - pad), high ?? hi + pad],
          [h, 10],
        )
        .nice(5)
    el.replaceChildren()
    const svg = d3.select(el).append('svg').attr('height', height)
    const steps = Math.min(
      xlabels.length - 1,
      Math.max(
        1,
        Math.min(
          ticks,
          Math.floor((b - a) / (xlabels[0]?.length > 6 ? 90 : 52)),
        ),
      ),
    )
    const xt = steps
      ? d3
          .range(steps + 1)
          .map((i) => Math.round((i * (xlabels.length - 1)) / steps))
      : [0]
    svg
      .append('g')
      .attr('class', 'axis')
      .attr('transform', `translate(${a},0)`)
      .call(
        d3
          .axisLeft(y)
          .ticks(4)
          .tickSize(a - b)
          .tickPadding(8),
      )
    svg
      .append('g')
      .attr('class', 'axis')
      .attr('transform', `translate(0,${h})`)
      .call(
        d3
          .axisBottom(x)
          .tickValues(xt)
          .tickFormat((i) => xlabels[i])
          .tickSize(0)
          .tickPadding(10),
      )
      .selectAll('text')
      .attr('text-anchor', (v, i) =>
        i == xt.length - 1 ? 'end' : i === 0 ? 'start' : 'middle',
      )
    for (const [, vs, color = '#66e2bf'] of lines) {
      if (bars) {
        const w = Math.max(1, ((b - a) / vs.length) * 0.68)
        svg
          .append('g')
          .selectAll('rect')
          .data(vs)
          .join('rect')
          .attr('x', (_, i) => x(i) - w / 2)
          .attr('width', w)
          .attr('height', (v) => (v == null ? 0 : Math.abs(y(v) - y(0))))
          .attr('y', (v) => Math.min(y(v), y(0)))
          .attr('fill', color)
          .attr('rx', 1)
      } else {
        const line = d3
          .line()
          .defined((v) => v != null && isFinite(v))
          .x((_, i) => x(i))
          .y(y)
        svg
          .append('path')
          .attr('d', line(vs))
          .attr('stroke', color)
          .attr('fill', 'none')
          .attr('stroke-width', vs.length > 400 ? 1.25 : 2)
          .attr('stroke-linejoin', 'round')
        if (vs.length <= 70)
          svg
            .append('g')
            .selectAll('circle')
            .data(vs)
            .join('circle')
            .attr('cx', (_, i) => x(i))
            .attr('cy', (v) => y(v))
            .attr('r', (v) => (v == null ? 0 : 2.7))
            .attr('stroke', '#0c1823')
            .attr('fill', color)
      }
    }
    const cursor = svg
      .append('line')
      .attr('y1', 10)
      .attr('y2', h)
      .attr('stroke', '#c1d4e0')
      .attr('stroke-dasharray', '3 4')
      .attr('opacity', 0)
    let idx = 0
    function inspect(e, i) {
      idx = Math.max(0, Math.min(xlabels.length - 1, i))
      cursor.attr('x1', x(idx)).attr('x2', x(idx)).attr('opacity', 0.8)
      tip(
        e,
        [
          xlabels[idx],
          ...lines.map(([s, vs]) => s + '   ' + format(vs[idx])),
        ].join('\n'),
      )
    }
    el.onpointermove = (e) =>
      inspect(
        e,
        Math.round(x.invert(e.clientX - el.getBoundingClientRect().left)),
      )
    el.onkeydown = (e) => {
      if (['ArrowLeft', 'ArrowRight'].includes(e.key)) {
        e.preventDefault()
        inspect(
          {
            clientX: el.getBoundingClientRect().left + x(idx),
            clientY: el.getBoundingClientRect().top,
          },
          idx + (e.key === 'ArrowLeft' ? -1 : 1),
        )
      }
    }
    el.onblur = el.onpointerleave = () => {
      tip()
      cursor.attr('opacity', 0)
    }
  })
}
export function save(file, rows) {
  const url = URL.createObjectURL(
    new Blob([d3.csvFormat(rows)], { type: 'text/csv' }),
  )
  const a = document.createElement('a')
  a.href = url
  a.download = file + '.csv'
  a.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
