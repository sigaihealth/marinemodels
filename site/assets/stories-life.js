(() => {
  'use strict';

  const series = (n, draw) => Array.from({ length: n }, (_, i) => draw(i)).join('');

  // A constant school makes the two rounded ratios comparable. Positions are
  // illustrative. The bright fish face home against the outgoing school.
  function school() {
    const marks = [35, 117, 180, 288, 345, 430, 515];
    let returning = '';
    const rows = series(22, row => {
      const fish = series(25, column => {
        const index = row * 25 + column;
        const x = 15 + 15.4 * column + (row % 2) * 3;
        const y = 7 * row + 1.75 * Math.sin(column * .52 + row * .21) + 95;
        const mark = marks.indexOf(index);
        if (mark === -1) return `<use href="#sl-smolt" x="${x.toFixed(1)}" y="${y.toFixed(1)}"/>`;
        returning += `<g transform="translate(${x} ${y})" class="sl-home${mark ? ' sl-extra' : ''}">
          <ellipse rx="10.5" ry="7.6" stroke="#ffda96" fill="#0b3438"/>
          <use href="#sl-smolt"/>
        </g>`;
        return '';
      });
      return `<g class="sl-row" style="--sl-delay:${(row % 5) * 50}ms">${fish}</g>`;
    });
    return `<svg viewBox="0 0 404 256" aria-hidden="true">
      <defs>
        <path id="sl-smolt" d="M-6 -2.9 -3 -.9 Q-1 -1.5 0 -1.5 L-.4 -2.7 2 -1.6 Q4 -1.6 6 0 3 2 -1 1.2 L-3 .7 -6 2.9 -5 0Z"/>
        <linearGradient id="sl-scale" x2="0" y2="1">
          <stop stop-color="#93674c"/><stop offset=".32" stop-color="#ffbb77"/>
          <stop offset=".65" stop-color="#ffdd9c"/><stop offset="1" stop-color="#fff9de"/>
        </linearGradient>
      </defs>
      <g class="sl-adult" transform="translate(191 6)">
        <g fill="none" stroke="#88c8c0" opacity=".4">
          <path d="M-32 20h54m9 0h12m95 35h39m-21 5h49M-12 51h39m133 -37h30M-7 27h13"/>
        </g>
        <g fill="#dd935b" stroke="#ffd39a" stroke-width="1.2" stroke-linejoin="round">
          <path d="M72 19 96 5 91 11 99 7 91 21 M132 28q2 -9 11 -5l-3 7 M125 41l14 12 -25 -7 M88 45l10 13 -24 -10"/>
          <path d="M158 31 Q171 30 186 19 Q189 27 183 34 Q187 40 185 50 Q164 36 156 38"/>
          <path fill="url(#sl-scale)" d="M0 38 Q6 26 43 21 C97 6 122 30 162 31 L162 38 C127 38 81 65 29 49 Q3 44 0 38Z"/>
        </g>
        <path fill="#925336" d="M40 36 70 46 55 47 40 40Z"/>
        <path d="M2 38q14 2 16 -3 M27 26q13 10 1 21 M30 26q14 11 1 21" fill="none" stroke="#945436" stroke-width="1.4"/>
        <circle cx="16" cy="32" r="3.1" fill="#092e34" stroke="#fff3cf"/>
        <path d="M34 34Q83 28 157 34" fill="none" stroke="#fff4cc" stroke-width="1.5"/>
        <g fill="#6f4936">${series(31, i => {
          const x = 40 + i * 2.85;
          const y = 22 + (x - 60) ** 2 * .0016 + i * 31 % 9 * .62;
          return `<ellipse cx="${x}" cy="${y}" rx="1.4" ry=".95"/>`;
        })}</g>
      </g>
      <path d="M13 79H391" stroke="#80aaa0" opacity=".38"/>
      <g fill="#73a5a2">${rows}<g class="sl-row" style="--sl-delay:100ms">${returning}</g></g>
    </svg>`;
  }

  function salmon(panel) {
    panel.innerHTML = `<h3>How many salmon came home?</h3>
      <div class="si-options" role="group" aria-label="Return years">
        <button type="button" aria-pressed="false">1980s</button>
        <button type="button" aria-pressed="true">2020–2024</button>
      </div>
      <div class="sl-school">
        <div class="sl-rate"><strong></strong><span></span></div>
        ${school()}
      </div>
      <p class="si-caption" role="status"></p>`;
    const buttons = panel.querySelectorAll('button');
    const schoolView = panel.querySelector('.sl-school');
    function compare(index) {
      const early = index === 0;
      const rate = early ? '1.26%' : '0.18%';
      buttons.forEach((button, i) => button.setAttribute('aria-pressed', i === index));
      schoolView.classList.toggle('sl-early', early);
      panel.querySelector('.sl-rate strong').textContent = rate;
      panel.querySelector('.sl-rate span').textContent = early ? 'about 1 in 80' : 'about 1 in 550';
      panel.querySelector('.si-caption').textContent =
        `At the ${buttons[index].textContent} return rate of ${rate}, about ${early ? '7' : '1'} in 550 young hatchery salmon came back to Maine after two winters at sea. ${early ? 'The rings mark those returns.' : 'The ring marks that return.'}`;
    }
    buttons.forEach((button, index) => button.addEventListener('click', () => compare(index)));
    compare(1);
  }

  // The tracks encode differences from an unchanged April. They are parallel
  // fits to bloom timing, not estimates of cell counts or particular dates.
  function bloomTrack(key, label) {
    return `<div class="sl-fit sl-${key}">
      <div class="sl-fit-label"><span>${label}</span><strong></strong></div>
      <div class="sl-track" aria-hidden="true">
        <div class="sl-days">${series(25, () => '<i></i>')}</div>
        <div class="sl-distance"></div>
        <div class="sl-bloom">
          <svg viewBox="-36 -36 72 72">
            <defs>
              <radialGradient id="sl-light-${key}" cx=".3" cy=".3">
                <stop stop-color="#fcffd9"/><stop offset=".4" stop-color="currentColor" stop-opacity=".5"/>
                <stop offset="1" stop-color="currentColor"/>
              </radialGradient>
            </defs>
            <circle r="33" fill="currentColor" opacity=".08"/>
            <circle r="24" fill="currentColor" opacity=".12"/>
            <g class="sl-cells" fill="url(#sl-light-${key})" stroke="currentColor" stroke-width=".65">
              ${series(19, i => {
                const r = 12 + i * 7 % 19;
                return `<g transform="rotate(${i * 137.5}) translate(${r} 0) rotate(${i * 53}) scale(${.63 + (i % 4) * .14})">
                  <ellipse rx="4.5" ry="3.5"/>
                  ${i % 3 ? '' : '<ellipse cx="8" rx="4" ry="3.5"/>'}</g>`;
              })}
            </g>
            ${key === 'thermometer' ? '<circle r="6.5" fill="currentColor" stroke="#fff" stroke-width="2"/>' :
              '<rect x="-5" y="-5" width="10" height="10" fill="white" stroke="currentColor" stroke-width="3"/>'}
          </svg>
        </div>
      </div>
    </div>`;
  }

  function plankton(panel) {
    panel.innerHTML = `<h3>When would the bloom start?</h3>
      <label class="sl-temperature" for="sl-april">April water <strong></strong></label>
      <input id="sl-april" type="range" min="-2" max="2" step="0.1" value="1">
      <div class="sl-scale" aria-hidden="true"><span>−2 °C</span><span>Same</span><span>+2 °C</span></div>
      <div class="sl-comparison">
        ${bloomTrack('thermometer', 'Thermometer')}
        ${bloomTrack('model', 'World model')}
        <div class="sl-scale" aria-hidden="true"><span>12 days earlier</span><span>12 days later</span></div>
      </div>
      <p class="si-caption">Each tick marks one day. Both estimates use the same bloom dates off Martha’s Vineyard. They differ in how they measure April water temperature.</p>`;
    const slider = panel.querySelector('input');
    const tracks = panel.querySelectorAll('.sl-fit');
    function compare() {
      const warming = Number(slider.value);
      const temp = warming ? `${Math.abs(warming).toFixed(1)} °C ${warming > 0 ? 'warmer' : 'cooler'}` : 'Unchanged';
      const desc = [temp];
      panel.querySelector('.sl-temperature strong').textContent = temp;
      tracks.forEach((track, index) => {
        const shift = -warming * [5.6, 5.3][index];
        const amount = Math.abs(shift).toFixed(1);
        const days = shift ? `${amount} ${amount === '1.0' ? 'day' : 'days'} ${shift < 0 ? 'earlier' : 'later'}` : 'Same day';
        track.querySelector('strong').textContent = days;
        track.style.setProperty('--sl-position', (50 + shift * 100 / 24) + '%');
        desc.push(track.querySelector('span').textContent + ' ' + days);
      });
      slider.setAttribute('aria-valuetext', desc.join(', '));
    }
    slider.addEventListener('input', compare);
    compare();
  }

  for (const [name, setup] of Object.entries({ salmon, plankton })) {
    const panel = document.querySelector('#' + name + ' .story-interactive');
    if (!panel) continue;
    setup(panel);
    panel.hidden = false;
  }
})();
