import { $, $$, state, icon, btn, tip, modal, esc } from './ui.js'
import { overview, stations, signals, compare } from './observations.js'
import { episodes, matrix, tests } from './research.js'
import { lunar, weather, calendar } from './context.js'
import { learn, library, graph } from './library.js'
import { recent } from './recent.js'
import { yearCompare } from './year-compare.js'
import { years } from './years.js'
import { live } from './live.js'
import { events } from './events.js'
const groups = [
  [
    'Observe',
    ['overview', 'Overview', 'layout-dashboard', overview],
    ['live', 'Live monitor', 'radio', live],
    ['years', 'Yearly charts', 'calendar-range', years],
    ['recent', 'Station plots', 'audio-lines', recent],
    ['year-compare', 'Compare years', 'columns-2', yearCompare],
    ['timeline', 'Full timeline', 'chart-no-axes-combined', years],
    ['stations', 'Station network', 'globe', stations],
    ['spectrum', 'Spectrograms', 'audio-lines', overview],
    ['signals', 'Signal explorer', 'chart-line', signals],
    ['compare', 'Compare stations', 'columns-2', compare],
  ],
  [
    'Analyze',
    ['events', 'Event explorer', 'calendar-search', events],
    ['gaps', 'Data gaps', 'scan-line', episodes],
    ['anomalies', 'Anomaly lab', 'activity', episodes],
    ['dates', 'Repeated dates', 'calendar-days', matrix],
    ['tests', 'Hypothesis tests', 'flask-conical', tests],
  ],
  [
    'Context',
    ['lunar', 'Lunar phases', 'moon', lunar],
    ['weather', 'Space weather', 'sun', weather],
    ['calendar', 'Cultural calendars', 'landmark', calendar],
    ['astrology', 'Planetary cycles', 'orbit', calendar],
  ],
  [
    'Reference',
    ['physics', 'Cavity physics', 'waves', learn],
    ['graph', 'Knowledge graph', 'network', graph],
    ['library', 'Research library', 'book-open', library],
  ],
]
const pages = groups.flatMap((g) => g.slice(1))
$('nav').innerHTML = groups
  .map(
    ([s, ...a]) =>
      '<h3>' +
      s +
      '</h3>' +
      a.map(([id, t, i]) => `<a href="#${id}">${icon(i)}${t}</a>`).join(''),
  )
  .join('')
let active = false,
  queued = false
function hide() {
  document.body.classList.remove('open')
  $('#menu')?.setAttribute('aria-expanded', 'false')
}
$('#shade').onclick = hide
$('nav').onclick = hide
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') hide()
})
async function draw() {
  if (active) {
    queued = true
    return
  }
  active = true
  state.clean()
  state.clean = () => {}
  tip()
  const [id, label, , fn] =
    pages.find((a) => a[0] === location.hash.slice(1).split('/')[0]) || pages[0]
  state.page = id
  for (const a of $$('nav a')) {
    a.classList.toggle('active', a.hash === '#' + id)
    if (a.classList.contains('active')) a.setAttribute('aria-current', 'page')
    else a.removeAttribute('aria-current')
  }
  document.title = label + ' · Schumann Resonance Observatory'
  $('header').innerHTML =
    btn('menu', icon('menu'), 'Open navigation', 'mobile bare') +
    `<a class="desktop" href="../">Resonance Lab</a><span class="desktop">/</span><b>${label}</b><button class="push switch" role="switch" id="expert" aria-checked="${state.expert}">Expert<span class="desktop"> mode</span><i></i></button>` +
    btn('help', icon('circle-help'), 'Using the observatory', 'bare')
  $('#menu').onclick = () => {
    document.body.classList.add('open')
    $('#menu').setAttribute('aria-expanded', 'true')
    $('nav .active').focus()
  }
  $('#expert').onclick = () => {
    state.expert = !state.expert
    document.body.classList.toggle('expert', state.expert)
    $('#expert').setAttribute('aria-checked', state.expert)
  }
  $('#help').onclick = () =>
    modal(
      'Using the observatory',
      `<article class="prose"><p>The Yearly charts page offers one downloadable PNG per calendar year. Use Station plots for the 2021–2026 archive and Compare years for consecutive pairs. Open Full timeline to scroll across years, or select a date to check for daily spectrograms. Choose an archived day, then move over a chart to read individual values. On line charts use the left and right arrow keys. Toggle Expert mode for processing details, source fields and mathematical notes.</p><p>Measurements come from different studies and instruments. A missing record, a blank plot and a low reading have different meanings. Times are UTC where supported. Intervals include the start and exclude the end.</p><p>The repeated-date matrix uses only supported cells. Calendar coincidences can be viewed separately for years outside station records. A dash means the value is unknown or inapplicable.</p><p>Use the research library to download source registers, audit reports and data. The Live monitor requests the current plot directly from Nagycenk. The Event explorer analyzes the separate, dated research archive.</p></article>`,
    )
  const timer = setTimeout(() => {
    $('main').innerHTML = '<p role="status">Loading archived records…</p>'
  }, 320)
  try {
    await fn(id)
  } catch (e) {
    console.error(e)
    $('main').innerHTML =
      '<h1>Unable to open this view</h1><p>' +
      esc(e.message) +
      '</p><button id="retry">Retry</button>'
    $('#retry').onclick = draw
  } finally {
    clearTimeout(timer)
    active = false
    if (queued) {
      queued = false
      draw()
    }
  }
}
state.draw = draw
window.onhashchange = () => {
  if (location.hash === '#content') return
  hide()
  $('#dialog').close()
  window.scrollTo(0, 0)
  $('main').focus({ preventScroll: true })
  draw()
}
document.addEventListener('click', async (e) => {
  const a = e.target.closest('a[data-doc],.prose a[href$=".md"]')
  if (!a || e.metaKey || e.ctrlKey) return
  e.preventDefault()
  const file = new URL(a.href)
  if (file.origin !== location.origin) return
  const { marked } = await import('./vendor/marked.js')
  const r = await fetch(file)
  if (!r.ok) return modal('Document unavailable', esc(file.pathname))
  const article = document.createElement('article')
  article.className = 'prose'
  article.innerHTML = marked.parse(await r.text())
  for (const child of article.querySelectorAll('[href]'))
    child.href = new URL(child.getAttribute('href'), file).href
  for (const child of article.querySelectorAll('img')) {
    child.src = new URL(child.getAttribute('src'), file).href
    child.style.maxWidth = '100%'
  }
  for (const t of article.querySelectorAll('table')) {
    let wrap = document.createElement('div')
    wrap.className = 'scroll'
    t.replaceWith(wrap)
    wrap.append(t)
  }
  modal('Research notes', article.outerHTML)
})
draw()
