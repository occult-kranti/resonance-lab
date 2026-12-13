import {
  annualPanel,
  followCurrent,
  watchYear,
  updatedImage,
} from './annual-live.js'
import {
  $,
  $$,
  state,
  btn,
  icon,
  choose,
  day,
  n,
  doc,
  tip,
  title,
  render,
  loads,
  modal,
  resize,
} from './ui.js'

const dir = 'data/years/'
const msDay = 86400000
const start = (y) => Date.UTC(y, 0, 1)
const clamp = (x, a, b) => Math.max(a, Math.min(x, b))
const iso = (t) => new Date(t).toISOString().slice(0, 10)
const download = (file, caption, id = '') =>
  `<a class="button ${id ? 'primary' : ''}" ${id ? 'id="' + id + '"' : ''} href="${dir + file}" download>${icon('download')}${caption}</a>`

// One index across the archive, including leap days, gaps and archive-only dates.
export async function years(page) {
  const [db, records] = await loads('years/index.json', 'years/values.json')
  const all = db.years
  const asset = (row, file = row.file) =>
    dir + file + (db.revalidated ? '?v=' + row.sha256.slice(0, 12) : '')
  const first = all[0].year,
    last = all.at(-1).year
  const begin = start(first),
    end = start(last + 1),
    duration = (end - begin) / msDay
  const asDate = (i) =>
    iso(begin + clamp(Math.floor(i), 0, duration - 1) * msDay)
  const dayIndex = (d) => (Date.parse(d) - begin) / msDay
  const at = (y) => all[y - first]
  const range = first + '–' + last
  const continuous = page === 'timeline'
  const target = Number(location.hash.split('/')[1])
  const initial =
    at(target) ||
    at(state.archiveYear) ||
    (continuous && at(2016)) ||
    all.at(-1)
  let current = initial
  const opposite = continuous ? 'years' : 'timeline'
  const altTitle = continuous ? 'Yearly charts' : 'Full timeline'
  const options = all.map((a) => [a.year, a.year])
  const picker = `<div class="group year-nav">${btn('year-prev', icon('chevron-left'), 'Previous year')}${choose('year-picker', 'Archive year', options, current.year)}${btn('year-next', icon('chevron-right'), 'Next year')}</div>`
  const side = `<div class="year-actions">
      ${download(current.file, current.year + ' PNG', 'year-png')}
      ${download(db.archive, 'All ' + all.length + ' PNGs · ZIP')}
    </div>`
  render(
    title(
      continuous ? 'Full timeline' : 'Yearly charts',
      `${range} &nbsp; / &nbsp; ${continuous ? n(duration, 0) + ' calendar days' : all.length + ' calendar years'} &nbsp; · &nbsp; Through ${day(db.through)}`,
      side,
    ) +
      `<section class="panel year-page">
      <div class="row year-tools">
        <div class="year-actions">${picker}
        <a class="button" id="other-chart" href="#${opposite}/${current.year}">${icon(continuous ? 'calendar-range' : 'chart-no-axes-combined')}${altTitle}</a>
        <a class="button" id="annual-compare">${icon('columns-2')} Compare years</a>
        <a class="button" id="annual-recent">${icon('audio-lines')} Station plots</a></div>
        ${
          continuous
            ? `<div class="year-actions"><label for="span-picker" class="sub">Visible span</label>
          ${choose(
            'span-picker',
            'Visible span',
            [
              [30, '30 days'],
              [90, '90 days'],
              [365, '1 year'],
              [1096, '3 years'],
              [3652, '10 years'],
              [duration, 'All years'],
            ],
            1096,
          )}</div>`
            : `<div class="year-actions"><div class="group" id="plate-zoom" role="group" aria-label="Chart magnification">
            <button data-zoom="fit">Fit year</button><button data-zoom="read">Enlarge</button><button data-zoom="native">1:1</button>
          </div><a id="open-png" target="_blank" rel="noopener" class="link" href="${dir + current.file}">Open PNG ${icon('external-link')}</a></div>`
        }
      </div>
      ${annualPanel()}
      <div id="year-plot"></div>
      <div class="row year-read">
        <div class="year-actions"><label for="year-date" class="sub">Inspect day</label>
          <input type="date" id="year-date" min="${iso(begin)}" max="${iso(end - msDay)}" required>
          <button id="year-inspect">View day</button>
        </div>
        ${doc('docs/years', 'Sources and method')}
      </div>
      <p class="sub expert">Each polar color column summarizes three hours of chart colors. Each line point is a daily summary. A day can have a frequency estimate without a usable spectrum. SOUSY’s vertical scale shows relative height because the source limits disagree.</p>
    </section>
    <div class="row year-caption"><span class="sub"><a href="#recent">Station plots since 2021</a> · The ZIP holds the published snapshot through ${day(db.through)}. The current page also checks Nagycenk and UK listings.</span><a class="link" href="${dir + db.archive}" download>Download all · ${n(db.size / 1048576, 1)} MB</a></div>
    <section class="panel year-index">
      <div class="row"><h2>Browse by year</h2><button id="gallery-toggle" aria-controls="year-list" aria-expanded="false">${icon('layers')} Scroll all PNGs</button></div>
      <div id="year-list" class="year-list">${all.map((a) => `<div data-row="${a.year}"><button data-year="${a.year}"><b>${a.year}</b><span>${a.kind}</span></button><a href="${dir + a.file}" aria-label="Download ${a.year} PNG" title="Download ${a.year} PNG" download>${icon('download')}</a></div>`).join('')}</div>
    </section>`,
  )
  const dateField = $('#year-date')
  const select = $('#year-picker')
  const holder = $('#year-plot')
  const jump = (year) => {
    const y = at(+year)
    if (y) go(y)
  }
  $('#year-prev').onclick = () => jump(current.year - 1)
  $('#year-next').onclick = () => jump(current.year + 1)
  select.onchange = () => jump(select.value)
  for (const b of $$('[data-year]'))
    b.onclick = () => {
      jump(b.dataset.year)
      select.focus({ preventScroll: true })
      $('.year-page').scrollIntoView({ block: 'start' })
    }
  // Keep the full-size PNGs near the visible part of the vertical gallery.
  // Reserve each sheet's aspect ratio so scrolling never shifts the other dates.
  let observer
  const gallery = $('#year-list'),
    toggle = $('#gallery-toggle')
  function stack(show) {
    observer?.disconnect()
    for (const figure of gallery.querySelectorAll('figure')) figure.remove()
    gallery.classList.toggle('stacked', show)
    toggle.setAttribute('aria-expanded', show)
    toggle.innerHTML =
      icon(show ? 'list-filter' : 'layers') +
      (show ? ' Show year list' : ' Scroll all PNGs')
    if (!show) return
    observer = new IntersectionObserver(
      (entries) => {
        for (const { target, isIntersecting } of entries) {
          const row = at(+target.parentElement.dataset.row)
          if (!isIntersecting) target.replaceChildren()
          else if (!target.firstChild) {
            const img = new Image(row.width, row.height)
            img.alt = row.year + ' · ' + row.summary
            img.src = asset(row)
            target.append(img)
          }
        }
      },
      { rootMargin: '600px 0px' },
    )
    for (const el of $$('[data-row]')) {
      const row = at(+el.dataset.row)
      const figure = document.createElement('figure')
      figure.style.aspectRatio = row.width + '/' + row.height
      el.append(figure)
      observer.observe(figure)
    }
  }
  let stopLive,
    changes,
    session = 0
  const live = $('.year-now')
  const stopYear = watchYear(() => state.draw())
  const release = () => {
    session++
    stopLive?.()
    stopLive = null
    if (changes) {
      for (const url of Object.values(changes)) URL.revokeObjectURL(url)
      changes = null
    }
  }
  state.clean = () => {
    observer?.disconnect()
    release()
    stopYear()
  }
  let liveValues = null
  function monitor(row) {
    if (row.year !== new Date().getUTCFullYear() || !row.listingTop) {
      if (stopLive) {
        if (continuous)
          $('[data-tile="' + last + '"]').src = dir + 'strip-' + last + '.png'
        release()
        liveValues = null
      }
      return
    }
    if (stopLive) return
    const generation = ++session
    const raw = records[row.year].esk
    stopLive = followCurrent(live, row.year, raw, async (next) => {
      const url = await updatedImage(asset(row), row, db, next)
      let tile
      if (continuous)
        tile = await updatedImage(
          asset(row, 'strip-' + row.year + '.png'),
          row,
          db,
          next,
          true,
        )
      if (session !== generation) {
        URL.revokeObjectURL(url)
        if (tile) URL.revokeObjectURL(tile)
        return
      }
      if (changes)
        for (const old of Object.values(changes)) URL.revokeObjectURL(old)
      changes = tile ? { url, tile } : { url }
      liveValues = next
      if (continuous) $('[data-tile="' + row.year + '"]').src = tile
      else $('#open-png').href = $('#plate img').src = url
      $('#year-png').href = url
      $('#year-png').download = row.file
    })
  }
  toggle.onclick = () => stack(!gallery.classList.contains('stacked'))
  function setYear(row) {
    current = row
    state.archiveYear = row.year
    select.value = row.year
    $('#year-prev').disabled = row.year === first
    $('#year-next').disabled = row.year === last
    $('#other-chart').href = '#' + opposite + '/' + row.year
    $('#annual-compare').href = '#year-compare/' + Math.min(row.year, last - 1)
    $('#annual-recent').hidden = row.year < 2021
    $('#annual-recent').href = '#recent/' + row.year
    monitor(row)
    const png = $('#year-png')
    png.href = changes?.url || asset(row)
    png.download = row.file
    png.innerHTML = icon('download') + row.year + ' PNG'
    png.title = `Download ${row.year} · ${row.width} × ${row.height} px`
    $('.year-list [aria-current]')?.removeAttribute('aria-current')
    $('[data-year="' + row.year + '"]').setAttribute('aria-current', 'true')
    if (
      location.hash.split('/')[0] === '#' + page &&
      (target || row.year !== initial.year || location.hash.includes('/'))
    )
      history.replaceState(null, '', '#' + page + '/' + row.year)
  }
  function info(d) {
    const y = +d.slice(0, 4),
      row = at(y),
      i = (Date.parse(d) - start(y)) / msDay
    const r = records[y],
      lines = [],
      sites = []
    const value = (k, prec = 3) => n(r[k]?.[i], prec)
    for (const [id, label] of [
      ['VER', 'Vernadsky'],
      ['SOU', 'SOUSY'],
      ['SN', 'Sierra Nevada'],
    ]) {
      if (row.spectra[id]?.[i] === '1') sites.push([id, label])
      if (r[id + 'NS'])
        lines.push(
          `${label} · NS / EW\n${value(id + 'NS')} / ${value(id + 'EW')} Hz`,
        )
    }
    if (r.NCKEz) lines.push('Nagycenk · ' + value('NCKEz') + ' Hz')
    if (r.HRNEW) lines.push('Hornsund · ' + value('HRNEW') + ' pT peak')
    if (r.jan1)
      lines.push(
        `Nagycenk r · Jan / Jul\n${value('jan1')} / ${value('jul1')}${r.flag1[i] && r.jan1[i] != null ? ' · low quality' : ''}`,
      )
    if (r.sample?.[i] != null)
      lines.push('Tomsk · ' + value('sample') + ' Hz · partial day')
    if (r.captures) lines.push('Tomsk capture index · ' + value('captures', 0))
    if (r.feed)
      lines.push(
        r.feed[i] == null
          ? 'GCI · outside archive'
          : 'GCI public rows · ' + value('feed', 0) + ' / 24',
      )
    if (r.fchu) {
      lines.push(
        r.fchu[i] === 1
          ? 'Fort Churchill · 00:00–00:03 UTC\nH / D · ' +
              value('fchuH', 2) +
              ' / ' +
              value('fchuD', 2) +
              ' dB · 7–9 Hz'
          : r.fchu[i] === 0
            ? 'Fort Churchill · File unavailable at retrieval'
            : 'Fort Churchill · No sample in this archive',
      )
      if (d === '2022-01-15' || d === '2023-09-01')
        lines.push('Hylaty · two magnetic spectrograms')
      const named = ['esk', 'kil', 'abi', 'ath'].filter(
        (k) =>
          (k === 'esk' && liveValues && y === last ? liveValues : r[k])?.[i] ===
          1,
      )
      lines.push(
        'Plot listings · ' +
          (named.length ? named.join(' / ').toUpperCase() : 'none indexed'),
      )
    } else if (!sites.length) lines.push('No verified daily spectrogram')
    return { lines, sites }
  }
  function inspect(d) {
    if (!d || !at(+d.slice(0, 4))) return
    const { lines, sites } = info(d)
    dateField.value = d
    modal(
      day(d),
      `<div class="year-day">${lines.map((line) => '<p>' + line.replace('\n', '<br>') + '</p>').join('')}
      <div class="year-actions">${+d.slice(0, 4) >= 2021 ? `<a class="button primary" href="#recent/${d}">View station plots ${icon('arrow-up-right')}</a>` : ''}${sites.map(([id, label]) => `<a class="button primary" data-daily="${id}" href="#spectrum">${label} spectrogram ${icon('arrow-up-right')}</a>`).join('')}</div>
      <p class="sub">Frequency values are first-mode daily medians. A dash means unavailable. Capture counts and feed rows describe archives. The monthly profiles have no daily reading.</p></div>`,
    )
    for (const a of $$('[data-daily]'))
      a.onclick = () => {
        state.probe = a.dataset.daily
        state.date = state.context = d
        state.channel = 'NS'
      }
  }
  $('#year-inspect').onclick = () => {
    if (dateField.reportValidity()) {
      const d = dateField.value
      if (continuous || +d.slice(0, 4) !== current.year)
        go(at(+d.slice(0, 4)), d)
      inspect(d)
    }
  }
  dateField.onkeydown = (e) => {
    if (e.key === 'Enter') $('#year-inspect').click()
  }
  // Native horizontal scrolling on touch and trackpads. A mouse can also drag.
  function interact(scroller, surface, getDay) {
    let down = null
    const hide = () => {
      tip()
      surface.classList.remove('show-guide')
    }
    surface.onpointerdown = (e) => {
      if (e.button !== 0) return
      down = {
        id: e.pointerId,
        x: e.clientX,
        y: e.clientY,
        left: scroller.scrollLeft,
        moved: false,
      }
      if (e.pointerType === 'mouse') surface.setPointerCapture(e.pointerId)
    }
    surface.onpointermove = (e) => {
      if (down && e.pointerId === down.id) {
        const delta = down.x - e.clientX
        if (Math.abs(delta) > 4 || Math.abs(down.y - e.clientY) > 4)
          down.moved = true
        if (down.moved && e.pointerType === 'mouse')
          scroller.scrollLeft = down.left + delta
        hide()
        return
      }
      if (e.pointerType === 'touch') return
      const hit = getDay(e)
      if (!hit) return hide()
      surface.style.setProperty('--guide', hit.x + 'px')
      surface.classList.toggle('show-guide', !hit.inset)
      tip(e, day(hit.d) + '\n' + info(hit.d).lines.join('\n'))
    }
    surface.onpointerup = (e) => {
      const hit = getDay(e)
      const click = down && e.pointerId === down.id && !down.moved && hit
      down = null
      hide()
      if (click) {
        if (hit.inset) location.hash = '#recent/' + hit.d
        else inspect(hit.d)
      }
    }
    surface.onpointercancel = () => {
      down = null
      hide()
    }
    surface.onpointerleave = hide
    scroller.addEventListener('scroll', hide)
  }
  function annualView() {
    holder.innerHTML = `<div class="year-instructions row"><span>Choose a date on the chart to inspect the records.</span><button class="bare gallery-link" id="gallery-link">${icon('layers')} Scroll all PNGs</button><span class="year-hatch">No usable record</span></div>
      <div class="plate-scroll" tabindex="0" role="region" aria-label="Year chart, scroll sideways when enlarged">
        <div id="plate"><img draggable="false" alt=""><i></i></div></div>
      <p id="year-error" role="status" hidden>Chart unavailable. Try the direct PNG link or reload the page.</p>
      <p id="year-summary" class="sub" aria-live="polite"></p>`
    const view = $('.plate-scroll'),
      surface = $('#plate'),
      img = $('#plate img')
    $('#gallery-link').onclick = () => {
      if (!gallery.classList.contains('stacked')) stack(true)
      const top = $('.year-index')
      top.scrollIntoView()
      toggle.focus({ preventScroll: true })
    }
    img.onerror = () => {
      $('#year-error').hidden = false
    }
    function zoom(mode) {
      surface.dataset.zoom = mode
      for (const b of $$('#plate-zoom button')) {
        b.classList.toggle('active', b.dataset.zoom === mode)
        b.setAttribute('aria-pressed', b.dataset.zoom === mode)
      }
      view.scrollLeft = 0
    }
    for (const b of $$('#plate-zoom button'))
      b.onclick = () => zoom(b.dataset.zoom)
    zoom('fit')
    interact(view, surface, (e) => {
      const box = img.getBoundingClientRect(),
        x = e.clientX - box.left
      const i = Math.floor(((x * current.width) / box.width - db.left) / db.ppd)
      const y = ((e.clientY - box.top) * current.height) / box.height
      if (
        current.inset &&
        y >= current.inset[0] &&
        y <= current.inset[1] &&
        i >= 0 &&
        i < current.days
      ) {
        const m =
          1 +
          Math.floor(
            (((x * current.width) / box.width - db.left) * 12) /
              (current.days * db.ppd),
          )
        return {
          x,
          d: current.year + '-' + String(m).padStart(2, '0') + '-01',
          inset: true,
        }
      }
      if (
        (current.year === 2022 || current.year === 2023) &&
        y > current.bounds[1] + 148 &&
        y < current.bounds[1] + 620 &&
        i >= 0 &&
        i < current.days
      )
        return {
          x,
          d: current.year === 2022 ? '2022-01-15' : '2023-09-01',
          inset: true,
        }
      return i >= 0 &&
        i < current.days &&
        y >= current.bounds[0] &&
        y <= current.bounds[1]
        ? { x, d: iso(start(current.year) + i * msDay) }
        : null
    })
    return (row, d) => {
      setYear(row)
      $('#year-error').hidden = true
      $('#open-png').href = img.src = changes?.url || asset(row)
      img.alt = `${row.year} Schumann resonance · ${row.kind} · ${row.summary}`
      img.width = row.width
      img.height = row.height
      surface.style.setProperty('--native', row.width + 'px')
      surface.style.setProperty(
        '--top',
        (row.bounds[0] / row.height) * 100 + '%',
      )
      surface.style.setProperty(
        '--bottom',
        (1 - row.bounds[1] / row.height) * 100 + '%',
      )
      $('#year-summary').textContent =
        `${row.kind} · ${row.summary} · ${row.width} × ${row.height} px`
      const samples = records[row.year]
      const dates =
        samples.fchuH || samples.sample || samples.NCKEz || samples.HRNEW
      const firstReading = samples.fchuH
        ? dates.findLastIndex((x) => x != null)
        : dates?.findIndex((x) => x != null)
      const index = firstReading >= 0 ? firstReading : Math.floor(row.days / 2)
      dateField.value = d || iso(start(row.year) + index * msDay)
      view.scrollLeft = 0
    }
  }
  const go = continuous ? timelineView() : annualView()
  go(initial)

  function timelineView() {
    const tracks = Object.values(db.tracks)
    const height = tracks.reduce((s, [, , h]) => s + h + 3, 0)
    holder.innerHTML = `<div class="row year-instructions"><span>Scroll sideways or drag to travel through the archive. Select a day for details.</span>
        <output id="span-dates"></output></div>
      <div class="time-jump"><button class="bare" id="time-first" title="Beginning of archive">${first}</button>
        <input type="range" id="time-position" aria-label="Position in the archive" min="0" max="${duration - 1}" step="1">
        <button class="bare" id="time-last" title="End of archive">${last}</button></div>
      <div class="time-mosaic"><div class="time-labels"><div>Station</div>
        ${tracks.map(([label, units, h]) => `<div style="height:${h}px" title="${label} · ${units}">${label}${h >= 36 ? '<span>' + units + '</span>' : ''}</div>`).join('')}</div>
        <div id="time-scroll" role="region" tabindex="0" aria-label="Continuous timeline. Use arrows, Page Up, Page Down, Home and End to scroll.">
          <div id="time-film" style="height:${height + 32}px"><div id="time-ruler"></div>
            ${all.map((row) => `<img loading="lazy" height="${height}" draggable="false" alt="${row.year} · ${row.kind}" data-tile="${row.year}">`).join('')}
            <i></i></div>
        </div></div>
      <div class="time-note"><span class="year-hatch">No record</span>
        <span><b>NS</b> north–south &nbsp; <em>EW</em> east–west</span>
        <span>Low <span class="ramp"></span> High · relative</span>
        <span>GCI &nbsp;<b>24 rows</b> / <em>0 rows</em></span></div>
      <p class="sub">VER is Vernadsky and SOU is SOUSY. Lines show first-mode frequency, Nagycenk (NCK) template correlations or Hornsund peaks. The NCK pattern compares January (teal) and July (amber) templates. Its profile shows monthly averages. Fort Churchill shows three minutes per sampled day (00:00–00:03 UTC), fixed from −25 to 0 dB re 1 pT²/Hz. The four listing rows refer to the UK, Finland, Sweden and Canada. Tomsk and GCI track archive availability. The amber Tomsk marker identifies the March 2026 sample.</p>`
    const view = $('#time-scroll'),
      film = $('#time-film'),
      slider = $('#time-position'),
      span = $('#span-picker')
    const tiles = $$('[data-tile]')
    let px = 1,
      focus =
        (start(initial.year) - begin) / msDay + Math.floor(initial.days / 2),
      pending,
      ignoreScroll,
      lastWidth
    function sync() {
      const startDay = view.scrollLeft / px,
        stopDay = (view.scrollLeft + view.clientWidth) / px
      $('#span-dates').textContent =
        day(asDate(startDay)) + ' – ' + day(asDate(stopDay - 0.001))
      slider.value = focus
      const d = asDate(focus)
      film.style.setProperty('--cursor', (focus + 0.5) * px + 'px')
      slider.setAttribute('aria-valuetext', day(d))
      if (document.activeElement !== dateField) dateField.value = d
      if (current.year !== +d.slice(0, 4)) setYear(at(+d.slice(0, 4)))
    }
    function center(index) {
      focus = clamp(index, 0, duration - 1)
      view.scrollLeft = (focus + 0.5) * px - view.clientWidth / 2
      ignoreScroll = view.scrollLeft
      sync()
    }
    function layout() {
      lastWidth = view.clientWidth
      const width = Math.round((lastWidth * duration) / Number(span.value))
      px = width / duration
      film.style.width = width + 'px'
      const ruler = []
      const tick = (index, label, major = false) => {
        const x = Math.round(index * px)
        ruler.push(
          `<span style="left:${x}px" class="${major ? 'major' : ''}">${label}</span>`,
        )
      }
      all.forEach(({ year, days }, i) => {
        const offset = (start(year) - begin) / msDay
        const x = Math.round(offset * px),
          right = Math.round((offset + days) * px)
        const tile = tiles[i]
        tile.style.left = x + 'px'
        tile.style.width = right - x + 'px'
        if (!tile.hasAttribute('src')) {
          tile.onerror = () => tile.classList.add('failed-tile')
          tile.src = asset(all[i], 'strip-' + year + '.png')
        }
        const stride = Math.ceil(58 / (365 * px))
        if (i % stride === 0 && (width - x >= 48 || i === 0))
          tick(offset, year, true)
      })
      // Only the visible part needs sub-year labels at close zoom.
      $('#time-ruler').innerHTML = ruler.join('') + '<div></div>'
      center(focus)
      ticks()
    }
    function ticks() {
      const output = []
      const lo = clamp(Math.floor(view.scrollLeft / px) - 35, 0, duration - 1)
      const hi = Math.min(
        duration,
        Math.ceil((view.scrollLeft + view.clientWidth) / px) + 35,
      )
      const spacing = 55 / px
      const step = spacing <= 1 ? 1 : spacing <= 5 ? 5 : spacing <= 10 ? 10 : 31
      const monthStep =
        spacing <= 28 ? 1 : spacing <= 85 ? 3 : spacing <= 175 ? 6 : 12
      if (monthStep < 12)
        for (let i = lo; i < hi; i++) {
          const t = new Date(begin + msDay * i)
          const m = t.getUTCMonth(),
            d = t.getUTCDate()
          const month = d === 1 && m !== 0 && m % monthStep === 0
          if (
            !month &&
            !(d !== 1 && (d - 1) % step === 0 && (step === 1 || d <= 26))
          )
            continue
          const label = month ? d3.utcFormat('%b')(t) : d
          output.push(
            `<span style="left:${Math.round(i * px)}px">${label}</span>`,
          )
        }
      $('#time-ruler div').innerHTML = output.join('')
    }
    view.onscroll = () => {
      if (view.scrollLeft === ignoreScroll) return
      cancelAnimationFrame(pending)
      pending = requestAnimationFrame(() => {
        if (!film.isConnected || view.scrollLeft === ignoreScroll) return
        ignoreScroll = null
        focus = clamp(
          Math.floor((view.scrollLeft + view.clientWidth / 2) / px),
          0,
          duration - 1,
        )
        sync()
        ticks()
      })
    }
    function move(to) {
      center(to)
      ticks()
    }
    slider.oninput = () => move(+slider.value)
    $('#time-first').onclick = () => move(0)
    $('#time-last').onclick = () => move(duration - 1)
    span.onchange = layout
    view.onkeydown = (e) => {
      const shifts = {
        ArrowLeft: -1,
        ArrowRight: 1,
        PageDown: +span.value,
        PageUp: -span.value,
        Home: -duration,
        End: duration,
      }
      if (e.key in shifts) {
        e.preventDefault()
        move(focus + shifts[e.key])
      }
      if (e.key === 'Enter') {
        e.preventDefault()
        inspect(asDate(focus))
      }
    }
    interact(view, film, (e) => {
      const x = e.clientX - film.getBoundingClientRect().left
      // Use the displayed, pixel-rounded year boundaries for picking dates.
      const tile = tiles.find(
        (t) => x >= t.offsetLeft && x < t.offsetLeft + t.offsetWidth,
      )
      if (!tile) return null
      const row = at(+tile.dataset.tile)
      const i = Math.floor(
        ((x - tile.offsetLeft) * row.days) / tile.offsetWidth,
      )
      return { x, d: iso(start(row.year) + i * msDay) }
    })
    resize(view, (w) => {
      if (w !== lastWidth) layout()
    })
    layout()
    return (row, d) => {
      setYear(row)
      move(
        d
          ? dayIndex(d)
          : (start(row.year) - begin) / msDay + Math.floor(row.days / 2),
      )
    }
  }
}
