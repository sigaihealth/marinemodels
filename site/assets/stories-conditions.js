(() => {
  'use strict'

  // Source: world-model.html #wme-data, Pioneer samples matched to buoy records.
  // Seconds from Jan 29 2026 00:00 UTC, image regions/mL, PSS-78, air pressure (mbar).
  const samples = [
    [1547, 193.6199955416, 35.3436059553, 1017.98],
    [12346, 215.671919691, 35.3341599111, 1017.36],
    [23144, 243.9515197297, 35.6108061466, 1016.19],
    [33945, 170.6975467309, 35.6627198662, 1017.22],
    [55563, 223.0325949131, 35.4349508016, 1022.87],
    [66345, 231.4883896008, 35.4999088136, 1021.77],
    [77145, 252.2748906684, 35.5408963443, 1021.7],
    [87945, 263.3699246099, 35.4664298949, 1022.87],
    [98744, 241.9716071849, 35.4181647106, 1023.01],
    [109546, 374.2911136215, 35.2216896622, 1022.11],
    [120345, 402.6180424608, 35.1029449179, 1022.32],
    [131145, 375.3001105069, 35.0308485319, 1022.94],
    [152765, 371.6570183586, 35.125440704, 1022.74],
    [163546, 337.2808851848, 35.1585994256, 1021.84],
    [174344, 364.6690460362, 35.1582289676, 1021.63],
    [185145, 334.0630169666, 35.1352398324, 1021.7],
    [195944, 318.6501341965, 35.0921362956, 1019.84],
    [206744, 377.3105044746, 35.0699431569, 1018.12],
    [217546, 367.3561089525, 35.0828038608, 1016.81],
    [228344, 333.4785968418, 35.0710938558, 1015.22],
    [249965, 178.7527790581, 35.1287622752, 1007.29],
    [260746, 230.7608156613, 35.0608479364, 1004.26],
    [271546, 471.2338598945, 35.1036846677, 1000.46],
    [282343, 675.8630193379, 35.1250374247, 999.36],
    [293144, 703.4588829711, 35.0992758591, 998.05],
    [303943, 789.2186179264, 35.0392270381, 1001.5],
    [314745, 1718.208970513, 34.5822686363, 1006.74],
    [325545, 2335.9071456336, 34.3935860498, 1007.43],
    [347162, 1879.5877622814, 34.5372015668, 1013.01],
    [357942, 1739.5482328956, 34.6185785793, 1015.5],
    [368743, 1708.8510812128, 34.6306054896, 1015.98],
    [390348, 1839.2120775244, 34.5930382555, 1019.22],
    [401145, 1700.9979315645, 34.6072578773, 1020.74],
    [411943, 1601.4880413327, 34.4886269365, 1020.67],
    [422743, 1930.9838861782, 34.4634553077, 1020.74],
    [444362, 1610.4525206758, 34.448297497, 1023.15],
    [455144, 1667.5685071453, 34.4595594796, 1023.01],
    [465945, 2379.4132545904, 34.4110788101, 1023.36],
    [476744, 2295.6087162843, 34.4317559307, 1024.050078125],
    [487543, 2442.8638741567, 34.3873240826, 1024.73],
    [498343, 2833.6293253657, 34.282575297, 1023.08],
    [509145, 2599.2786427175, 34.3317415729, 1022.11],
  ]

  function options(label, choices) {
    return '<div class="si-options" role="group" aria-label="' + label + '">' +
      choices.map((name, i) => '<button type="button" data-choice="' + i + '">' + name + '</button>').join('') + '</div>'
  }

  function connect(root, update, initial) {
    const buttons = root.querySelectorAll('[data-choice]')
    function select(i) {
      buttons.forEach((button, j) => button.setAttribute('aria-pressed', String(i === j)))
      update(i)
    }
    buttons.forEach((button, i) => button.addEventListener('click', () => select(i)))
    select(initial)
  }

  function weather(root) {
    const measures = [
      { name: 'Particles', unit: 'per mL', low: 0, high: 3000, digits: 0,
        note: 'On 1 Feb, counts rose from 231 to 1,718 per mL in 15 hours. The microscope also picks up debris.' },
      { name: 'Salinity', unit: 'PSS-78', low: 34, high: 36, digits: 2,
        note: 'Fresher water reached Pioneer as particle counts rose. The samples alone cannot tell us where it came from.' },
      { name: 'Pressure', unit: 'mbar', low: 990, high: 1030, digits: 2,
        note: 'The buoy recorded 995.02 mbar at 08:34 UTC on 1 Feb, between microscope samples.' },
    ]
    root.innerHTML = `
      <h3>Gianna at the mooring</h3>
      ${options('Pioneer measurement', measures.map(m => m.name))}
      <div class="sc-value"><span><strong></strong> <small></small></span><time></time></div>
      <svg class="sc-plot" role="img" aria-label="Pioneer observations"></svg>
      <div class="sc-controls">
        <button type="button" class="sc-play">Play</button>
        <input type="range" min="0" max="${samples.length - 1}" step="1" value="26" aria-label="Pioneer sample">
      </div>
      <p class="si-caption"></p>`
    const get = sel => root.querySelector(sel)
    const svg = get('.sc-plot')
    const slider = get('input')
    const play = get('.sc-play')
    const format = new Intl.DateTimeFormat('en-GB', { timeZone: 'UTC', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })
    const day = 86400
    // The station's minute-resolution pressure minimum is independent of the 42 samples.
    const lowTime = 3 * day + 8 * 3600 + 34 * 60
    let metric, points, width, timer
    let preview = true
    function show(index) {
      const row = samples[index]
      const m = measures[metric]
      const date = new Date(Date.UTC(2026, 0, 29) + row[0] * 1000)
      const when = format.format(date) + ' UTC'
      const amount = row[metric + 1].toLocaleString('en-US', { minimumFractionDigits: m.digits, maximumFractionDigits: m.digits })
      slider.value = index
      slider.setAttribute('aria-valuetext', `${when}, ${m.name} ${amount} ${m.unit}, sample ${index + 1} of ${samples.length}`)
      get('time').dateTime = date.toISOString()
      get('time').textContent = when
      get('strong').textContent = amount
      get('small').textContent = m.unit
      const [x, y] = points[index]
      get('.sc-cursor').setAttribute('transform', `translate(${x} ${y})`)
      get('.sc-marker').setAttribute('d', `M${x} ${y}V138`)
    }

    function plot() {
      const m = measures[metric]
      width = Math.max(210, Math.round(svg.getBoundingClientRect().width) || 340)
      const x = time => 38 + (width - 48) * time / (day * 6)
      const y = n => 138 - (n - m.low) * 108 / (m.high - m.low)
      points = samples.map(row => [x(row[0]), y(row[metric + 1])])
      const line = points.map(point => point.join(',')).join(' ')
      const low = x(lowTime)
      svg.setAttribute('viewBox', `0 0 ${width} 164`)
      svg.setAttribute('aria-label', `${m.name} at 42 Pioneer sample times, 29 January to 3 February 2026. The dashed line marks the pressure minimum on 1 February.`)
      svg.innerHTML = `
        <defs><linearGradient id="sc-wash" x1="0" x2="0" y1="0" y2="1">
          <stop stop-color="#10776f" stop-opacity=".34"/><stop offset="1" stop-color="#a9e0cb" stop-opacity=".08"/>
        </linearGradient></defs>
        ${[m.low, (m.low + m.high) / 2, m.high].map(n => `
          <path d="M38 ${y(n)}H${width - 10}" stroke="#d5e5e2"/>
          <text x="32" y="${y(n) + 4}" text-anchor="end">${n.toLocaleString('en-US')}</text>`).join('')}
        <polygon points="${points[0][0]},138 ${line} ${points.at(-1)[0]},138" fill="url(#sc-wash)"/>
        <polyline class="sc-trace" points="${line}" pathLength="1" fill="none" stroke="#10776f" stroke-width="2" stroke-linejoin="round"/>
        ${points.map(([a,b]) => `<circle cx="${a}" cy="${b}" r="2.3" fill="#10776f"/>`).join('')}
        <path d="M${low} 20V138" stroke="#b95640" stroke-dasharray="3 3"/>
        <text x="${low}" y="13" text-anchor="middle" class="sc-low">Pressure low</text>
        <path class="sc-marker" stroke="#0b3438"/>
        <g class="sc-cursor"><circle r="10" fill="#0b3438" opacity=".14"/><circle r="5.5" stroke="white" stroke-width="2" fill="#0b3438"/></g>
        <text x="38" y="157">29 Jan</text><text x="${x(day * 3)}" y="157" text-anchor="middle">1 Feb</text>
        <text x="${width - 10}" y="157" text-anchor="end">3 Feb</text>`
      show(slider.valueAsNumber)
    }

    function pause() {
      clearInterval(timer)
      timer = null
      play.textContent = 'Play'
      play.removeAttribute('data-playing')
    }
    connect(root, i => {
      metric = i
      get('.si-caption').textContent = measures[i].note
      plot()
    }, 0)
    slider.addEventListener('input', () => {
      preview = false
      pause()
      show(slider.valueAsNumber)
    })
    svg.addEventListener('click', event => {
      const bounds = svg.getBoundingClientRect()
      const x = (event.clientX - bounds.left) * width / bounds.width
      preview = false
      pause()
      show(points.reduce((best, pt, i) => Math.abs(pt[0] - x) < Math.abs(points[best][0] - x) ? i : best, 0))
    })
    play.addEventListener('click', () => {
      if (timer) return pause()
      if (preview || slider.valueAsNumber === samples.length - 1) show(0)
      preview = false
      play.textContent = 'Pause'
      play.setAttribute('data-playing', '')
      timer = setInterval(() => {
        const step = Math.min(slider.valueAsNumber + 1, samples.length - 1)
        show(step)
        if (step === samples.length - 1) pause()
      }, 500)
    })
    document.addEventListener('visibilitychange', () => { if (document.hidden) pause() })
    if (window.IntersectionObserver) {
      new IntersectionObserver(([entry]) => { if (!entry.isIntersecting) pause() }).observe(root)
    }
    if (window.ResizeObserver) {
      new ResizeObserver(([entry]) => {
        if (entry.contentRect.width && Math.round(entry.contentRect.width) !== width) plot()
      }).observe(svg)
    }
  }

  function forecasts(root) {
    // Shelf-wide bottom temperature RMSE, in °C. Only these three leads were plotted.
    const days = [7, 30, 90]
    const methods = [
      ['Fading warm or cold spell', [0.50, 0.76, 0.86]],
      ['AI model alone', [0.51, 0.96, 1.44]],
      ['Average for the date', [0.91, 0.92, 0.91]],
    ]
    const notes = [
      'At one week the fading spell and AI model are nearly tied. Both beat the seasonal average.',
      'At 30 days, letting the warm or cold spell fade beats the AI model by 0.20 °C.',
      'Even at 90 days, the fading spell beats the average for the date by 0.05 °C.',
    ]
    root.innerHTML = `
      <h3>Which forecast holds up?</h3>
      ${options('Forecast lead time', days.map(n => n + ' days'))}
      <p class="sc-units">Sea-floor temperature error · lower is better</p>
      <div class="sc-results" aria-live="polite" aria-atomic="true">
        <div class="sc-race">
          ${methods.map(([label], i) => `
            <div class="sc-method" data-method="${i}">
              <div><span>${label}</span><strong></strong></div>
              <div class="sc-rail" aria-hidden="true"><span></span></div>
            </div>`).join('')}
        </div>
        <div class="sc-axis" aria-hidden="true"><span>0</span><span>0.5</span><span>1.0</span><span>1.5 °C</span></div>
        <p class="si-caption"></p>
      </div>`
    const rows = root.querySelectorAll('.sc-method')
    connect(root, i => {
      const values = methods.map(([, scores]) => scores[i])
      const order = [0, 1, 2].sort((a, b) => values[a] - values[b])
      rows.forEach((row, j) => {
        row.style.setProperty('--rank', order.indexOf(j))
        row.style.setProperty('--error', values[j] / 1.5)
        row.querySelector('strong').textContent = values[j].toFixed(2) + ' °C'
      })
      root.querySelector('.si-caption').textContent = notes[i] + ' The bars show root-mean-square error.'
    }, 2)
  }

  for (const [id, init] of Object.entries({ weather, forecasts })) {
    const panel = document.querySelector('#' + id + ' .story-interactive')
    if (!panel || !panel.hidden) continue
    try {
      init(panel)
      panel.classList.add('sc-panel')
      panel.hidden = false
    } catch (error) {
      panel.replaceChildren()
      console.warn('Could not load the ' + id + ' graphic.', error)
    }
  }
})()
