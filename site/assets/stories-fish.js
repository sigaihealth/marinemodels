// Read the printed values in the published figures, never the rounded SVG geometry.
(() => {
  const labels = (svg, selector) => Array.from(svg.querySelectorAll(selector), el => el.textContent.trim())
  const number = text => {
    const value = parseFloat(text)
    if (!Number.isFinite(value)) throw new Error('Missing figure value')
    return value
  }

  function chart(id, title, choices, setup) {
    const story = document.getElementById(id)
    const svg = story?.querySelector('.story-figure svg')
    const panel = story?.querySelector('.story-interactive[hidden]')
    if (!svg || !panel) return
    try {
      const root = document.createElement('div')
      root.className = 'sf-chart'
      root.innerHTML = '<h3></h3><div class="si-options" role="group"></div><div class="sf-plot"></div><p class="si-caption" aria-live="polite" aria-atomic="true"></p>'
      root.querySelector('h3').textContent = title
      const controls = root.querySelector('.si-options')
      controls.setAttribute('aria-label', title)
      const update = setup(svg, root.querySelector('.sf-plot'))
      const buttons = choices.map((choice, index) => {
        const button = document.createElement('button')
        button.type = 'button'
        button.textContent = choice
        button.addEventListener('click', () => select(index))
        controls.append(button)
        return button
      })
      function select(index) {
        buttons.forEach((button, i) => button.setAttribute('aria-pressed', String(index === i)))
        root.querySelector('.si-caption').textContent = update(index)
      }
      select(0)
      panel.replaceChildren(root)
      panel.hidden = false
    } catch {
      // A changed or incomplete source should leave the original figure visible.
    }
  }

  function makeRows(plot, names) {
    if (!names.length) throw new Error('Missing row labels')
    return names.map((name, i) => {
      const row = document.createElement('div')
      row.className = 'sf-row'
      row.style.setProperty('--sf-i', i)
      row.innerHTML = '<span></span><strong></strong><div class="sf-track" aria-hidden="true"><i></i></div>'
      row.firstChild.textContent = name
      plot.append(row)
      return row
    })
  }

  chart('fish', 'Autumn catch shifts', ['Survey', 'Model'], (svg, plot) => {
    const names = labels(svg, '.tl')
    const series = ['.tv', '.tm'].map(selector => labels(svg, selector).map(text =>
      number(text) * (text.endsWith('south') ? -1 : 1)))
    if (series.some(values => values.length !== names.length)) throw new Error('Incomplete shifts')
    // One fixed axis across both views. The origin is the 1970s catch centre.
    const values = series.flat()
    const min = Math.min(0, ...values)
    const range = Math.max(0, ...values) - min
    if (!range) throw new Error('Empty range')
    plot.classList.add('sf-shifts')
    plot.style.setProperty('--sf-origin', -100 * min / range + '%')
    plot.innerHTML = '<div class="sf-axis" aria-hidden="true">−' + Math.abs(min) + ' <span>0</span> +' + Math.max(...values) + ' km</div>'
    const rows = makeRows(plot, names)
    return index => {
      plot.classList.toggle('sf-model', index === 1)
      rows.forEach((row, i) => {
        const km = series[index][i]
        row.querySelector('strong').textContent = Math.abs(km) + ' km ' + (km < 0 ? 'south' : 'north')
        row.style.setProperty('--sf-start', 100 * (Math.min(0, km) - min) / range + '%')
        row.style.setProperty('--sf-length', 100 * Math.abs(km) / range + '%')
        row.classList.toggle('sf-south', km < 0)
      })
      return index === 0
        ? 'NOAA’s survey compares the centre of each autumn catch in the 1970s and 2010s. Only haddock shifted south.'
        : 'The model placed every catch centre farther north. Compare haddock with the survey to see where it missed the direction.'
    }
  })

  // Small field-guide drawings share a frame, independent of the temperature scale.
  const drawings = [
    `<g transform="translate(0 30)">
      <path d="M14 -3 Q2 -15 5 0 Q2 15 14 3 L27 4 L41 6 Q59 10 61 0 Q59 -10 41 -6 L27 -4Z"/>
      <path d="M14 -3V3 M19 -3V3 M25 -4V4 M31 -4V4 M37 -5V5 M44 -6Q50 0 44 6 M57 -5Q61 -1 57 5" fill="none"/>
      ${[1,-1].map(sign => `<g transform="scale(1 ${sign})">
        <path d="M55 4L65 14Q69 25 84 23L75 18L87 17Q75 7 66 12L57 2Z"/>
        <path d="M42 5L30 12L25 20 M45 6L38 14L36 23 M49 6L47 15L50 25 M52 5L56 13L61 20 M59 2Q79 1 98 13 M60 1L75 4" fill="none"/>
        <circle cx="59" cy="4" r="1.35" fill="currentColor"/>
      </g>`).join('')}
    </g>`,
    `<path d="M14 27L4 19L6 30L3 41L16 34Q41 44 63 43Q89 42 97 30Q76 9 57 17L60 5L44 19L39 20L40 13L28 23L26 23L26 18Z"/>
     <path d="M15 30Q42 28 77 26 M75 21Q68 31 76 40 M70 32L51 39L59 32 M44 41L35 46L27 38 M82 40L82 44 M89 32L95 31" fill="none"/>
     <circle cx="65" cy="23" r="3" fill="currentColor"/><circle cx="84" cy="26" r="2.2" fill="currentColor"/>`,
    `<path d="M19 28L3 16L10 30L3 44L19 33Q66 48 96 29Q79 18 55 21L45 11L39 23Z"/>
     <path d="M19 30H77 M78 24Q73 30 78 36 M70 31L60 35L62 31 M31 36L23 40L22 34 M86 31L94 30" fill="none"/>
     <circle cx="84" cy="27" r="2.2" fill="currentColor"/>`,
  ]

  chart('lobster', 'Bottom temperature', ['Lobster', 'Haddock', 'Herring'], (svg, plot) => {
    const [first, last, ...starts] = labels(svg, '.tl')
    const ends = labels(svg, '.tv')
    if (starts.length !== 3 || ends.length !== starts.length) throw new Error('Incomplete temperatures')
    const species = starts.map((text, i) => {
      const [name, value] = text.split(' ')
      return { name, from: number(value), to: number(ends[i]) }
    })
    // Endpoints are the two survey decades. The joining strokes only pair the readings.
    const y = temp => 100 * (12 - temp) / 6
    plot.classList.add('sf-temperatures')
    plot.innerHTML = `
      <div class="sf-epochs"><span></span><span></span></div>
      <div class="sf-slope" aria-hidden="true">
        ${[12, 10, 8, 6].map(t => `<div style="top:${y(t)}%"><span>${t}°</span></div>`).join('')}
        <svg viewBox="0 0 100 100" preserveAspectRatio="none">
          ${species.map(({ from, to }) => `<line x1="0" y1="${y(from)}" x2="100" y2="${y(to)}"/>`).join('')}
        </svg>
        <i></i><i></i>
      </div>`
    const epochs = plot.querySelectorAll('.sf-epochs span')
    const points = plot.querySelectorAll('.sf-slope i')
    return index => {
      const { name, from, to } = species[index]
      plot.querySelector('.sf-specimen')?.remove()
      epochs[0].insertAdjacentHTML('afterend', `<svg class="sf-specimen" viewBox="0 0 100 60" aria-hidden="true">${drawings[index]}</svg>`)
      plot.classList.toggle('sf-warmer', to > from)
      plot.querySelectorAll('line').forEach((line, i) => line.classList.toggle('sf-focus', index === i))
      points.forEach((point, i) => {
        const temp = i ? to : from
        epochs[i].innerHTML = '<b>' + temp.toFixed(1) + ' °C</b>'
        epochs[i].prepend(i ? last : first)
        point.style.top = y(temp) + '%'
      })
      return index === 0
        ? 'The centre of the lobster catch moved 84 km north, yet the average bottom temperature was the same in both decades.'
        : name + ' were caught in water averaging 1.8 °C warmer in the 2010s. The faint lines compare the other two species.'
    }
  })

  chart('fish-stocks', 'Stock biomass', ['All stocks', 'Above', 'Below'], (svg, plot) => {
    const names = labels(svg, '.tl')
    const values = labels(svg, '.tv').map(number)
    if (values.length !== names.length) throw new Error('Incomplete biomass data')
    const max = Math.max(100, ...values)
    plot.classList.add('sf-stocks')
    plot.style.setProperty('--sf-origin', 10000 / max + '%')
    plot.innerHTML = '<div class="sf-axis" aria-hidden="true">0 <span>100% target</span> ' + max + '%</div>'
    const rows = makeRows(plot, names)
    rows.forEach((row, i) => {
      const value = values[i]
      row.querySelector('strong').textContent = value + '%'
      row.style.setProperty('--sf-length', 100 * value / max + '%')
      if (value < 100) row.classList.add(value < 50 ? 'sf-depleted' : 'sf-below')
    })
    return index => {
      rows.forEach((row, i) => {
        row.classList.toggle('sf-muted', index === 1 && values[i] <= 100 || index === 2 && values[i] >= 100)
      })
      return [
        'The ticks mark NOAA’s target for each stock. Each bar uses that stock’s latest assessment from 2021 to 2025.',
        'Black sea bass and Gulf of Maine haddock both exceeded their targets. Each target applies to a particular stock.',
        'Gold marks stocks below target. Coral marks those below half their target, which NOAA classifies as overfished.',
      ][index]
    }
  })
})()
