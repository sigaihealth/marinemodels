import { oc3m, wavelengths } from './oc3m.mjs'
import { samples } from './plankton-examples.mjs'

// The native buttons stay mounted as the readouts change, including on keyboard activation.
function choices(group, options, select, initial = 0) {
  const buttons = options.map((label, i) => {
    const button = document.createElement('button')
    button.type = 'button'
    button.textContent = label
    button.addEventListener('click', () => activate(i))
    group.append(button)
    return button
  })
  function activate(index) {
    buttons.forEach((button, i) => button.setAttribute('aria-pressed', String(index === i)))
    select(index)
  }
  activate(initial)
  return buttons
}

async function physics(panel) {
  const response = await fetch('assets/glonet-midatlantic-2024.json')
  if (!response.ok) throw new Error('Forecast archive unavailable')
  const archive = await response.json()
  const run = archive.forecasts.find(item => item.referenceDate === '2024-07-02')
  const site = archive.sites.find(item => item.id === 'central')
  const profiles = archive.depths.map(depth => run.profiles[site.id][depth].thetao)
  const values = profiles.flatMap(p => [...p.forecast, p.persistence])
  if (!values.every(Number.isFinite)) throw new Error('Incomplete forecast')
  // Use one temperature scale for every depth so the controls never rescale the change.
  const low = Math.floor(Math.min(...values))
  const high = Math.ceil(Math.max(...values))
  const x = i => 100 * i / (run.dates.length - 1)
  const y = value => 100 * (high - value) / (high - low)
  const temp = value => value.toFixed(2) + ' °C'
  panel.innerHTML = `
    <div class="cs-graphic cs-forecast">
      <div class="cs-legend"><span>GLONET</span><span>GLO12 persistence</span></div>
      <div class="cs-plot" role="img"></div>
      <label class="cs-day">Day <output>10</output><input type="range" min="1" max="10" value="10" aria-label="Forecast day"></label>
    </div>
    <div class="cs-details">
      <div class="cs-kicker">GLONET archive · July 2024</div>
      <h3>Potential temperature</h3>
      <p>${site.latitude}°N, ${Math.abs(site.longitude)}°W · Daily means, UTC</p>
      <div class="cs-options" role="group" aria-label="Depth in metres"></div>
      <p class="cs-result" aria-live="polite"></p>
    </div>`
  const plot = panel.querySelector('.cs-plot')
  const summary = panel.querySelector('.cs-result')
  const slider = panel.querySelector('.cs-day input')
  const day = panel.querySelector('.cs-day output')
  plot.addEventListener('pointerdown', event => {
    const {left, width} = plot.getBoundingClientRect()
    slider.value = 1 + Math.round((event.clientX - left) / width * (run.dates.length - 1))
    slider.dispatchEvent(new Event('input'))
  })
  choices(panel.querySelector('.cs-options'), archive.depths.map(d => d.toFixed(2) + ' m'), i => {
    const { forecast, persistence } = profiles[i]
    const points = forecast.map((v, j) => x(j) + ',' + y(v)).join(' ')
    plot.innerHTML = `
      ${[high, (low + high) / 2, low].map(v =>
        `<span class="cs-tick" style="top:${y(v)}%">${v}°</span>`).join('')}
      ${run.dates.map((date, j) => j % 3 === 0
        ? `<span class="cs-date" style="left:${x(j)}%">Jul ${Number(date.slice(-2))}</span>` : '').join('')}
      <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
        <polygon points="0,100 ${points} 100,100" fill="#137b7217"/>
        <line x1="0" x2="100" y1="${y(persistence)}" y2="${y(persistence)}" vector-effect="non-scaling-stroke" stroke="#a96717" stroke-width="2" stroke-dasharray="5 4"/>
        <polyline points="${points}" vector-effect="non-scaling-stroke" fill="none" stroke="#10776f" stroke-width="2.5" stroke-linejoin="round"/>
      </svg>
      ${forecast.map((v, j) => `<i style="left:${x(j)}%;top:${y(v)}%" title="${run.dates[j]} · ${temp(v)}"></i>`).join('')}`
    plot.setAttribute('aria-label', `Daily GLONET forecast at ${archive.depths[i].toFixed(2)} m from ${run.dates[0]} to ${run.dates.at(-1)} in °C. ${forecast.map(v => v.toFixed(2)).join(', ')}. GLO12 persistence holds at ${temp(persistence)}.`)
    const markers = plot.querySelectorAll('i')
    function showDay() {
      const j = slider.valueAsNumber - 1
      markers.forEach((mark, index) => mark.classList.toggle('cs-active', index === j))
      day.textContent = slider.value
      slider.setAttribute('aria-valuetext', 'Day ' + slider.value + ', ' + run.dates[j])
      summary.textContent = `Jul ${Number(run.dates[j].slice(-2))} · GLONET ${temp(forecast[j])} · GLO12 ${temp(persistence)}`
    }
    slider.oninput = showDay
    showDay()
  }, 1)
}

function satellite(panel) {
  // Illustrative reflectances match the full OC3M workspace. This slider stays inside its ratio domain.
  const bands = [0.006, 0.0045, 0.003]
  const ceiling = 0.008
  panel.innerHTML = `
    <div class="cs-graphic cs-spectrum">
      <div>Reflectance (sr⁻¹)</div>
      ${wavelengths.map(nm => `<div class="cs-band"><span>${nm} nm</span><i></i><b></b></div>`).join('')}
    </div>
    <div class="cs-details">
      <div class="cs-kicker">MODIS OC3M · Example pixel</div>
      <h3>Near-surface chlorophyll-a</h3>
      <output aria-live="polite"></output>
      <label>Adjust green reflectance at 547 nm
        <input type="range" min="0.001" max="${ceiling}" step="0.0001" value="${bands[2]}">
      </label>
    </div>`
  const slider = panel.querySelector('input')
  const output = panel.querySelector('output')
  const rows = panel.querySelectorAll('.cs-band')
  function calculate() {
    bands[2] = slider.valueAsNumber
    const { record } = oc3m(bands)
    slider.setAttribute('aria-valuetext', bands[2].toFixed(4) + ' per steradian')
    rows.forEach((row, i) => {
      row.style.setProperty('--cs-fill', 100 * bands[i] / ceiling + '%')
      row.querySelector('b').textContent = bands[i].toFixed(4)
    })
    output.innerHTML = `<strong>${record.chlorophyll_a_mg_m3.toPrecision(4)} mg/m³</strong> · Blue / green ratio ${record.max_blue_to_green_ratio.toFixed(2)}`
  }
  slider.addEventListener('input', calculate)
  calculate()
}

function plankton(panel) {
  const entries = [
    { sample: samples.whoi, instrument: 'WHOI · IFCB', place: 'Northeast U.S. Shelf', credit: 'Sosik et al.', label: 'Coscinodiscus' },
    { sample: samples.pelgas, instrument: 'PELGAS · ZooScan', place: 'Bay of Biscay', credit: 'Grandrémy et al.', label: samples.pelgas.annotation },
  ]
  panel.innerHTML = `
    <div class="cs-graphic cs-options cs-slides" role="group" aria-label="Choose a reference image"></div>
    <div class="cs-details">
      <div class="cs-kicker">Reference label · Select an image</div>
      <div class="cs-record" aria-live="polite" aria-atomic="true"></div>
    </div>`
  const details = panel.querySelector('.cs-record')
  const buttons = choices(panel.querySelector('.cs-slides'), entries.map(item => item.instrument), index => {
    const { sample, place, credit, label } = entries[index]
    details.innerHTML = `
      <h3>${label}</h3>
      <p>${place} · ${sample.roi}</p>
      <p class="cs-result">${credit} · CC BY 4.0 · <a href="assets/${sample.id}.json">Image source</a></p>`
  })
  buttons.forEach((button, i) => {
    const img = document.createElement('img')
    img.src = 'assets/' + entries[i].sample.id + '.png'
    img.alt = entries[i].label
    button.prepend(img)
  })
}

export async function mountSample(container, slug) {
  const render = { 'ocean-physics': physics, satellite, plankton }
  if (!Object.hasOwn(render, slug) || container.querySelector('.cs-panel')) return
  container.classList.add('cs-sample')
  const panel = document.createElement('div')
  panel.className = 'cs-panel'
  container.append(panel)
  try {
    await render[slug](panel)
  } catch {
    // Keep model links usable if a sample cannot load.
    panel.remove()
  }
}
