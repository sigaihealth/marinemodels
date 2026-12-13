// Keep the published numbers and the table's native row and column headers.
(() => {
  function drawBars(table) {
    const headers = table.tHead?.rows[0]?.cells
    const rows = Array.from(table.tBodies[0]?.rows || [])
    // Only these tables compare forecasts down a column. The generated
    // outlook tables compare leads and can include counts and signed values.
    if (headers?.[0]?.textContent.trim() !== 'Forecast' ||
        !/\b(?:mean absolute error|RMSE)\b/i.test(table.caption?.textContent) ||
        rows.length < 2) return false

    let highlighted = false
    for (let i = 1; i < headers.length; i++) {
      const cells = rows.map(row => row.cells[i]).filter(cell =>
        cell && /^\d+(?:\.\d+)?$/.test(cell.textContent.trim()))
      const values = cells.map(cell => Number(cell.textContent))
      const low = Math.min(...values)
      const high = Math.max(...values)
      if (low >= high || !Number.isFinite(high)) continue

      cells.forEach((cell, index) => {
        cell.classList.add('wm-score-value')
        cell.style.setProperty('--wm-score-fill', (100 * values[index] / high) + '%')
        if (values[index] === low) {
          cell.classList.add('wm-score-best')
          cell.setAttribute('aria-label', cell.textContent.trim() + ', lowest error in this column')
        }
      })
      highlighted = true
    }
    return highlighted
  }

  function fit(frame) {
    if (frame.scrollWidth > frame.clientWidth + 1) {
      frame.tabIndex = 0
      frame.setAttribute('role', 'region')
      frame.setAttribute('aria-label', frame.querySelector('caption').textContent + '. Scroll horizontally.')
    } else {
      frame.removeAttribute('tabindex')
      frame.removeAttribute('role')
      frame.removeAttribute('aria-label')
    }
  }

  function enhance() {
    const observer = window.ResizeObserver && new ResizeObserver(entries => {
      for (const entry of entries) fit(entry.target)
    })
    for (const table of document.querySelectorAll('.pioneer-scores table')) {
      if (!table.caption || table.closest('.wm-score-scroll')) continue
      const frame = document.createElement('div')
      frame.className = 'wm-score-scroll'
      table.before(frame)
      frame.append(table)
      if (drawBars(table)) {
        table.classList.add('wm-score-comparison')
        const key = document.createElement('div')
        key.className = 'wm-score-key'
        key.textContent = 'Gold marks the lowest error. Bars run from zero to the largest error in each column.'
        frame.after(key)
      }
      fit(frame)
      observer?.observe(frame)
    }
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', enhance)
  else enhance()
})()
