import { tip, day, n, icon } from './ui.js'
const labels = [
  'Jan',
  'Feb',
  'Mar',
  'Apr',
  'May',
  'Jun',
  'Jul',
  'Aug',
  'Sep',
  'Oct',
  'Nov',
  'Dec',
]
const iso = (year, m) => year + '-' + String(m + 1).padStart(2, '0') + '-01'
const index = (year, m) =>
  (Date.UTC(year, m, 1) - Date.UTC(year, 0, 1)) / 86400000

// These are magnifications of individual 180 s recordings, not monthly means.
export async function months(host, years, values, days = 365) {
  host.replaceChildren()
  if (years.some((y) => !y.inset)) return
  const root = document.createElement('div')
  root.className = 'snapshot-wall'
  root.innerHTML = `<div class="row"><h3>Fort Churchill · First of each month</h3><div class="year-actions"><div class="group"><button>H</button><button>D</button></div><button class="wall-png" disabled>${icon('download')} Samples PNG</button></div></div>
    <p class="sub">00:00–00:03 UTC on each date · 0–30 Hz from bottom to top · −25 <span class="ramp"></span> 0 dB re 1 pT²/Hz</p>
    <div class="wall-scroll" tabindex="0"><div class="wall-grid">
    <div class="wall-row"><span></span>${labels.map((m) => '<b>' + m + '</b>').join('')}</div>
    ${years
      .map(
        ({ year }) =>
          `<div class="wall-row" data-yr="${year}"><a href="#years/${year}">${year}</a>${labels
            .map((m, i) => {
              const d = iso(year, i)
              const present =
                values[year].fchu?.[index(year, i)] && index(2021, i) < days
              return `<a href="#recent/${d}/FCHU" class="wall-slot" data-month="${i}" aria-label="${day(d)} · ${present ? 'Open spectrum' : 'No paired sample, inspect listings'}">${present ? '<canvas width="17" height="120"></canvas>' : ''}</a>`
            })
            .join('')}</div>`,
      )
      .join('')}</div></div>
    <p class="sub">Each panel shows one three-minute recording. Open a date for details. Hatching marks missing or out-of-range samples.</p>`
  host.append(root)
  const button = root.querySelector('.wall-png')
  const buttons = root.querySelectorAll('.group button')
  let channel = 0,
    images
  function render() {
    buttons.forEach((el, i) => {
      el.classList.toggle('active', i === channel)
      el.setAttribute('aria-pressed', String(i === channel))
    })
    for (const row of root.querySelectorAll('[data-yr]')) {
      const y = +row.dataset.yr
      const image = images.get(y)
      for (const a of row.querySelectorAll('[data-month]')) {
        const m = +a.dataset.month
        const c = a.querySelector('canvas')
        if (c)
          c.getContext('2d').drawImage(
            image,
            18 * m,
            120 * channel,
            17,
            120,
            0,
            0,
            17,
            120,
          )
        const v = values[y][channel ? 'fchuD' : 'fchuH'][index(y, m)]
        const text =
          day(iso(y, m)) +
          ' · ' +
          (index(2021, m) >= days
            ? 'Outside comparison'
            : v == null
              ? 'No band reading'
              : (channel ? 'D' : 'H') + ' · 7–9 Hz · ' + n(v, 2) + ' dB')
        a.onpointermove = (e) => tip(e, text)
        a.onpointerleave = () => tip()
        a.setAttribute('aria-label', text + '. Inspect date')
      }
    }
  }
  buttons.forEach((b, i) => {
    b.disabled = true
    b.onclick = () => {
      channel = i
      render()
    }
  })
  try {
    images = new Map(
      await Promise.all(
        years.map(async (row) => {
          const img = new Image()
          img.src =
            'data/years/months-' +
            row.year +
            '.png?v=' +
            row.sha256.slice(0, 10)
          await img.decode()
          if (img.naturalWidth !== 216 || img.naturalHeight !== 240)
            throw Error('Invalid sample image')
          return [row.year, img]
        }),
      ),
    )
    if (!root.isConnected) return
    render()
    buttons.forEach((el) => (el.disabled = false))
    button.disabled = false
    button.onclick = () => {
      const canvas = document.createElement('canvas')
      canvas.width = 2830
      canvas.height = 455 + years.length * 266
      const c = canvas.getContext('2d')
      c.fillStyle = '#0e1926'
      c.fillRect(0, 0, canvas.width, canvas.height)
      c.imageSmoothingEnabled = false
      const write = (s, x, y, size = 30, color = '#b6c8da') => {
        c.font = size + 'px sans-serif'
        c.fillStyle = color
        c.fillText(s, x, y, canvas.width - 150)
      }
      write(
        'Fort Churchill   /   ' +
          (channel ? 'D' : 'H') +
          ' coil   ·   First of each month',
        80,
        74,
        52,
        '#66e2bf',
      )
      write(
        '00:00–00:03 UTC only   ·   20-second windows   ·   10-second steps   ·   0–30 Hz upwards   ·   −25 to 0 dB re 1 pT²/Hz',
        80,
        140,
      )
      labels.forEach((m, i) => write('01 ' + m, 213 + 215 * i, 205))
      const bottom = 230 + years.length * 266
      years.forEach(({ year }, j) => {
        const y = 230 + 266 * j
        write(year, 56, y + 129, 36, '#66e2bf')
        const slots = root.querySelectorAll(
          '[data-yr="' + year + '"] .wall-slot',
        )
        slots.forEach((slot, i) => {
          const image = slot.querySelector('canvas')
          const x = 180 + 215 * i
          if (image) c.drawImage(image, x, y, 203, 240)
          else {
            c.fillStyle = '#192738'
            c.fillRect(x, y, 203, 240)
            write('No sample', x + 22, y + 122)
          }
        })
      })
      write(
        'The authors thank I.R. Mann, D.K. Milling and the rest of the CARISMA team for data.',
        80,
        bottom + 44,
      )
      write(
        'CARISMA is operated by the University of Alberta, funded by the Canadian Space Agency. Mann et al. (2008), doi:10.1007/s11214-008-9457-6',
        80,
        bottom + 91,
      )
      write(
        'Schumann Resonance Observatory   /   occult-kranti.github.io/resonance-lab/observatory/#recent',
        80,
        bottom + 151,
        30,
        '#66e2bf',
      )
      const save = document.createElement('a')
      save.href = canvas.toDataURL('image/png')
      save.download =
        'Fort-Churchill-' +
        years[0].year +
        '-' +
        years.at(-1).year +
        '-' +
        (channel ? 'D' : 'H') +
        '.png'
      save.click()
    }
  } catch {
    root.innerHTML =
      '<p>Monthly details unavailable. <button>Retry samples</button></p>'
    root.querySelector('button').onclick = () =>
      months(host, years, values, days)
  }
}
