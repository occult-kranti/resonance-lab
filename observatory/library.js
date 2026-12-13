import {
  $,
  $$,
  state as s,
  icon,
  btn,
  link,
  doc,
  panel,
  title,
  n,
  pct,
  choose,
  field,
  key,
  metrics,
  table,
  day,
  offset,
  render,
  change,
  click,
  load,
  loads,
  plot,
  save,
  download,
  esc,
  modal,
} from './ui.js'
import { mountGlobe } from './globe.js'
const glyphs = [
  ['c', 'Speed of light in vacuum', '299,792,458 m/s'],
  ['R', 'Mean Earth radius in this model', '6,371,000 m'],
  ['n', 'Spherical harmonic degree', 'positive integer'],
  ['f', 'Frequency', 'Hz or cycles per second'],
  ['Δf', 'Full width at half maximum power', 'Hz'],
  ['λ₀', 'Free-space wavelength', 'm'],
  ['Q', 'Resonance quality factor', 'dimensionless'],
  ['ELF', 'Extremely low frequency', 'frequency band'],
  ['PSD', 'Power spectral density', 'e.g. pT²/Hz'],
  ['pT', 'Picotesla, magnetic flux density', '10⁻¹² tesla'],
  ['UT / UTC', 'Universal Time / Coordinated Universal Time', 'time standards'],
  ['MAD', 'Median absolute deviation', 'same units as observations'],
]
const guide = [7.83, 14.3, 20.8, 27.3, 33.8]
export async function learn() {
  const mode = s.degree || 1
  render(
    title(
      'Cavity physics',
      'Explore an ideal electromagnetic mode and compare it with measured peak frequencies.',
      doc('docs/physics', 'Full derivations'),
    ) +
      '<div class="grid equal">' +
      panel(
        'Standing-wave model',
        '<div id="globe" style="height:310px"></div><p>Two colors mark opposite signs of an ideal zonal field. Drag to rotate. The atmosphere is drawn schematically. NASA Earth Observatory texture.</p>',
        choose(
          'degree',
          'Angular degree',
          d3.range(1, 11).map((i) => [i, 'Degree ' + i]),
          mode,
        ),
        'space',
      ) +
      panel(
        'What resonates?',
        `<p>Lightning launches extremely low frequency electromagnetic waves. Some travel around Earth between the conducting ground and the ionosphere. Interference favors broad peaks in the spectrum.</p><p>In a perfectly conducting thin spherical cavity, the angular patterns have eigenvalues n(n+1). The ideal frequency is c√[n(n+1)] / (2πR).</p><div id="model"></div><p>The real ionosphere conducts imperfectly. Losses and dispersion change both peak positions and widths. Lightning geography and antenna orientation affect what a station sees.</p><p class="expert">The globe plots the zonal Legendre polynomial Pₙ(sin latitude) with azimuthal order zero. Other orders and real source distributions are omitted.</p>`,
      ) +
      '</div>' +
      panel(
        'Wavelength and quality factor',
        `<div class="tools">${field('Peak f · Hz', '<input id="hz" type="number" min="0.01" step=".01" value="7.83">')}${field('Width Δf · Hz', '<input id="width" type="number" min=".01" step=".01" value="1.5">')}</div><div id="values"></div><p>The free-space result λ₀ = c / f is a scale comparison. The cavity phase velocity varies with frequency. For an isolated narrow peak, Q ≈ f / Δf. These inputs are illustrative.</p>`,
      ) +
      panel(
        'Formula and variable dictionary',
        table(['Symbol', 'Meaning', 'Units or value'], glyphs),
        '<a href="../study-atlas/">Study Atlas</a>',
      ),
  )
  const g = mountGlobe($('#globe'), { mode })
  s.clean = () => g.destroy()
  function update(i) {
    s.degree = +i
    g.setMode(+i)
    $('#model').innerHTML = metrics([
      [
        'Perfect cavity',
        n((299792458 * Math.sqrt(i * (+i + 1))) / (2 * Math.PI * 6371000), 2) +
          ' Hz',
      ],
      ['Approximate guide', guide[i - 1] ? guide[i - 1] + ' Hz' : '—'],
    ])
  }
  function calc() {
    const f = +$('#hz').value,
      d = +$('#width').value
    $('#values').innerHTML =
      f > 0 && d > 0
        ? metrics([
            ['λ₀', n(299792.458 / f, 1) + ' km'],
            ['Q', n(f / d, 2)],
          ])
        : '<p role="alert">Use positive values for frequency and width.</p>'
  }
  update(mode)
  change('degree', update)
  calc()
  $('#hz').oninput = $('#width').oninput = calc
}
const reading = [
  ['docs/findings', 'Principal findings and limits'],
  ['docs/years', 'Yearly charts and continuous timeline'],
  ['docs/live', 'Nagycenk monitor and update timing'],
  ['docs/events', 'Event explorer and worked examples'],
  ['docs/event-review', 'Control comparisons and data availability'],
  ['docs/event-hours', 'Event-hour statistical analysis'],
  ['docs/flare-timing', 'Solar flare timing and isolated peaks'],
  ['docs/missing-at-flags', 'Missing data during other stations’ anomalies'],
  ['docs/moon-timing', 'New Moon timing and negative controls'],
  ['docs/sky-events', 'Solar reports and planetary alignments'],
  ['docs/lunar-years', 'Chinese and Hijri calendar conventions'],
  ['docs/physics', 'Physics, examples and derivations'],
  ['docs/reconstruction', 'Chart reconstruction and calibration'],
  ['docs/protocol', 'Frozen statistical protocol'],
  ['docs/calendar-protocol', 'Calendar definitions'],
  ['docs/calendar-sources', 'Calendar provenance'],
  ['docs/context-protocol', 'Space-weather definitions'],
  ['docs/statistical-exports', 'Data dictionary'],
  ['docs/decisions', 'Director’s round decisions'],
  ['docs/repositories', 'Repository and atlas audit'],
  ['README', 'Rebuild the observatory'],
]
const docs = (rows) =>
  '<div class="library">' +
  rows.map(([path, t]) => doc(path, '<span>' + t + '</span>')).join('') +
  '</div>'
export async function library() {
  const [papers, files] = await loads('papers.json', 'catalog.json')
  const roles = ['physics', 'archives', 'stats', 'space', 'culture', 'visual']
  render(
    title(
      'Research library',
      'Papers, primary data, methods and the complete five-round review.',
      link('graph', 'Knowledge graph'),
    ) +
      panel(
        'Study guides',
        docs(reading),
        '<a href="../study-atlas/downloads/complete-study.pdf">496-page Study Atlas</a>',
      ) +
      panel(
        'Data and source registers',
        '<p>Each source retains its own license. Sierra Nevada fitted records and derivatives are for noncommercial use with attribution. Review source terms before reuse.</p><div id="files" class="library"></div>',
        '<input id="search" type="search" placeholder="Filter downloads" aria-label="Filter downloads">',
      ) +
      panel(
        'Research papers',
        papers
          .map(
            (x) =>
              `<article class="foot"><h3><a href="${esc(x.url)}">${esc(x.title)} ${icon('arrow-up-right')}</a></h3><small>${esc(x.authors)} · ${x.year} · ${esc(x.status)}</small><p>${esc(x.note)}</p></article>`,
          )
          .join(''),
      ) +
      panel(
        'Specialist reports',
        `<p>Six AI specialist roles in five directed rounds. These reports document the analyses and their corrections. Later reports supersede provisional results.</p>` +
          ['Discovery', 'Reconstruction', 'Analysis', 'Challenge', 'Release']
            .map(
              (t, i) =>
                `<details><summary>Round ${i + 1} · ${t}</summary>${docs(roles.map((k) => ['reports/' + (i + 1) + '-' + k, k]))}</details>`,
            )
            .join(''),
      ),
  )
  function filter() {
    $('#files').innerHTML =
      files
        .filter((t) =>
          (t.file + ' ' + t.label)
            .toLowerCase()
            .includes($('#search').value.toLowerCase()),
        )
        .map(
          (t) =>
            `<a download href="data/${t.file}">${icon('download')}<span>${t.label}</span><small>${t.size}</small></a>`,
        )
        .join('') || '<p>No matching download.</p>'
  }
  $('#search').oninput = filter
  filter()
}
export async function graph() {
  const { nodes, edges } = await load('network.json')
  render(
    title(
      'Knowledge graph',
      'Select a node to trace the evidence and its limits.',
      download('network.json', 'Graph JSON'),
    ) +
      panel(
        'Observations and explanations',
        '<div class="legend">' +
          key('Mechanism') +
          key('Measurement', '#83bffa') +
          key('Test', '#ffc174') +
          '</div><div id="net"></div><div id="explain"></div>',
        choose(
          'node',
          'Concept',
          nodes.map((t) => [t.id, t.label]),
          nodes[0].id,
        ),
      ),
  )
  const map = new Map(nodes.map((t) => [t.id, t]))
  const svg = d3
    .select('#net')
    .append('svg')
    .attr('viewBox', '0 0 900 440')
    .style('width', '100%')
    .style('min-width', '610px')
  $('#net').style.overflowX = 'auto'
  const paths = svg
    .selectAll('line')
    .data(edges)
    .join('line')
    .attr('x1', (r) => map.get(r[0]).x)
    .attr('y1', (r) => map.get(r[0]).y)
    .attr('x2', (r) => map.get(r[2]).x)
    .attr('y2', (r) => map.get(r[2]).y)
  const node = svg
    .selectAll('g')
    .data(nodes)
    .join('g')
    .attr('transform', (r) => 'translate(' + r.x + ',' + r.y + ')')
    .style('cursor', 'pointer')
    .on('click', (_, r) => focus(r.id))
  node
    .append('circle')
    .attr('r', 11)
    .attr('fill', (r) => ['#66e2bf', '#83bffa', '#ffc174'][r.type])
  node
    .append('text')
    .attr('y', 31)
    .attr('text-anchor', 'middle')
    .attr('fill', '#eef5fa')
    .attr('stroke', '#0e1926')
    .attr('stroke-width', 5)
    .attr('paint-order', 'stroke')
    .text((r) => r.label)
  function focus(id) {
    const a = map.get(id)
    $('#node').value = id
    paths
      .attr('stroke', (r) =>
        [r[0], r[2]].includes(id) ? '#65dabd' : '#304357',
      )
      .attr('stroke-width', 2)
    node.select('circle').attr('r', (r) => (r.id === id ? 16 : 10))
    $('#explain').innerHTML =
      '<h3>' +
      a.label +
      '</h3><p>' +
      a.note +
      '</p>' +
      table(
        ['From', 'Relation', 'To'],
        edges
          .filter((r) => [r[0], r[2]].includes(id))
          .map(([i, r, j]) => [map.get(i).label, r, map.get(j).label]),
      ) +
      doc(a.source, 'Evidence and scope')
  }
  change('node', focus)
  focus(nodes[0].id)
}
