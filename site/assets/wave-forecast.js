// Draws the three-day wave forecast from assets/wave-forecast.json and keeps the table honest about the time:
// "next 24 hours" starts now, an old forecast says how old it is, and one with under a day left is not shown as current.
const HOUR = 3600e3, FEET = 3.28084, OLD = 36, PAST = 48;  // hours since the forecast's start
const PARTS = {shelf: 'Along the coast', ocean: 'Open ocean'};
const zone = {timeZone: 'America/Los_Angeles'};
const format = options => new Intl.DateTimeFormat('en-US', {...zone, ...options});
const localHour = format({hour: 'numeric', hourCycle: 'h23'});
const pieces = format({weekday: 'long', day: 'numeric', month: 'long', hour: 'numeric', minute: '2-digit', hourCycle: 'h23'});

// Thursday 10 a.m., in Pacific time (the same words as clock in scripts/sync_wave_forecast.py).
export function clock(t, days = 'long') {
  const p = Object.fromEntries(pieces.formatToParts(t).map(part => [part.type, part.value]));
  const h = Number(p.hour) % 24, m = Number(p.minute);
  const hour = m === 0 && h === 0 ? 'midnight' : m === 0 && h === 12 ? 'noon' : `${h % 12 || 12}${m ? `:${p.minute}` : ''} ${h < 12 ? 'a.m.' : 'p.m.'}`;
  if (days === 'day') return `${p.weekday.slice(0, 3)} ${p.day}`;
  return days === 'date' ? `${hour} on ${p.weekday}, ${p.day} ${p.month}` : `${days === 'short' ? p.weekday.slice(0, 3) : p.weekday} ${hour}`;
}
const hourText = {format: t => clock(t)}, shortHour = {format: t => clock(t, 'short')}, dayText = {format: t => clock(t, 'date')};

// no-break spaces, so that a narrow column never splits a value from its error or its unit
export const say = (metres, error) => `${metres.toFixed(1)}${error === undefined ? '' : `\u00a0±\u00a0${error.toFixed(1)}`}\u00a0m`;
const stop = text => text.endsWith('.') ? text : text + '.';
const feet = metres => `(${Math.round(metres * FEET)}\u00a0ft)`;

// The forecast's age and the part of it that is still ahead. now and start in milliseconds.
export function state(start, now, step = 3, steps = 25) {
  const age = (now - start) / HOUR;
  const first = Math.max(0, Math.ceil(age / step - 1e-9));
  const kind = age < 0 ? 'early' : age >= PAST ? 'past' : age >= OLD ? 'old' : 'current';
  return {age, kind, first, last24: Math.min(steps - 1, Math.floor((Math.max(age, 0) + 24) / step + 1e-9)), last: steps - 1};
}

// The step from..to with the highest forecast.
export function highest(values, from, to) {
  let best = from;
  for (let k = from; k <= to; k++) if (values[k] > values[best]) best = k;
  return best;
}

function element(name, attributes = {}, ...children) {
  const svg = ['svg', 'path', 'line', 'circle', 'text', 'g'].includes(name);
  const node = svg ? document.createElementNS('http://www.w3.org/2000/svg', name) : document.createElement(name);
  for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
  node.append(...children);
  return node;
}

function statusText(data, s) {
  const start = Date.parse(data.start), made = dayText.format(start), hours = Math.round(s.age);
  if (s.kind === 'past') return `There is no current forecast. The last one started from ${made}, Pacific time, ${hours} hours ago. The charts below show it as it was.`;
  if (s.kind === 'old') return `This forecast is ${hours} hours old: it starts from ${made}, Pacific time, and has not been renewed. Its errors will be larger than for a fresh one.`;
  return `Forecast from ${made}${hours < 1 ? '' : `, ${hours} hour${hours === 1 ? '' : 's'} ago`}. All times are Pacific time.`;
}

function updateTable(box, data, s, buoys) {
  const status = box.querySelector('.wf-status');
  status.textContent = statusText(data, s);
  status.classList.toggle('wf-old', s.kind === 'old' || s.kind === 'past');
  const scroll = box.querySelector('.table-scroll'), note = box.querySelector('.wf-note');
  if (!scroll) return;
  if (s.kind === 'past') { scroll.remove(); note?.remove(); return; }
  const heads = scroll.querySelectorAll('thead th');
  heads[2].textContent = 'Next 24 hours';
  heads[3].textContent = `Until ${hourText.format(Date.parse(data.start) + 72 * HOUR)}`;
  let marked = false;
  const rows = [...scroll.querySelectorAll('tbody tr:not(.wf-part)')];
  buoys.forEach((b, i) => {
    const cells = rows[i].querySelectorAll('td');
    const cell = k => {
      const dagger = b.beyond.includes(k * data.step_hours);
      marked ||= dagger;
      const parts = [say(b.hs[k], b.hs_error[k]) + ' ', element('span', {}, feet(b.hs[k]))];
      return dagger ? [...parts, element('sup', {}, '†')] : parts;
    };
    const day = highest(b.hs, s.first, s.last24), all = highest(b.hs, s.first, s.last);
    cells[1].replaceChildren(...cell(day));
    cells[2].replaceChildren(...cell(all));
    cells[3].textContent = hourText.format(Date.parse(data.start) + all * data.step_hours * HOUR);
  });
  if (note) note.hidden = !marked;
}

function chart(b, data, s, top, name) {
  const W = 420, H = 210, L = 30, R = 8, T = 10, B = 24, start = Date.parse(data.start), step = data.step_hours;
  const x = h => L + (h + 24) / 96 * (W - L - R), y = v => H - B - v / top * (H - T - B);
  const path = values => values.map((v, k) => `${k ? 'L' : 'M'}${x(k * step).toFixed(1)},${y(v).toFixed(1)}`).join('');
  const svg = element('svg', {viewBox: `0 0 ${W} ${H}`, role: 'img', tabindex: '0'});
  for (let v = 0; v <= top; v += top > 10 ? 4 : 2) {
    svg.append(element('line', {class: 'wf-grid-line', x1: L, x2: W - R, y1: y(v), y2: y(v)}), element('text', {x: L - 5, y: y(v) + 4, 'text-anchor': 'end'}, v ? String(v) : '0 m'));
  }
  for (let h = -24; h <= 72; h++) {
    const t = start + h * HOUR, local = Number(localHour.format(t));
    if (local === 0) svg.append(element('line', {class: 'wf-day', x1: x(h), x2: x(h), y1: T, y2: H - B}));
    if (local === 12 && h > -22 && h < 70) svg.append(element('text', {x: x(h), y: H - 7, 'text-anchor': 'middle'}, clock(t, 'day')));
  }
  const upper = b.hs.map((v, k) => v + b.hs_error[k]), lower = b.hs.map((v, k) => Math.max(0, v - b.hs_error[k]));
  const back = lower.map((v, k) => `L${x(k * step).toFixed(1)},${y(v).toFixed(1)}`).reverse().join('');
  svg.append(element('path', {class: 'wf-band', d: path(upper) + back + 'Z'}), element('path', {class: 'wf-raw', d: path(b.noaa_hs)}), element('path', {class: 'wf-line', d: path(b.hs)}));
  for (const [h, v] of b.measured) svg.append(element('circle', {class: 'wf-measured', cx: x(h), cy: y(v), r: 3}));
  if (s.age >= 0 && s.age <= 72) svg.append(element('line', {class: 'wf-nowline', x1: x(s.age), x2: x(s.age), y1: T, y2: H - B}), element('text', {x: x(s.age) + 4, y: T + 10}, 'now'));
  const cursor = element('line', {class: 'wf-cursor', y1: T, y2: H - B, visibility: 'hidden'});
  svg.append(cursor);

  const read = element('p', {class: 'wf-read', 'aria-live': 'off'});
  const all = highest(b.hs, 0, s.last), peak = s.kind === 'past' ? all : highest(b.hs, s.first, s.last);
  svg.setAttribute('aria-label', `${name}: forecast wave height, highest ${say(b.hs[peak], b.hs_error[peak])} on ${stop(hourText.format(start + peak * step * HOUR))} Use the arrow keys to read each time.`);
  const show = k => {
    const t = start + k * step * HOUR;
    read.textContent = `${shortHour.format(t)}: ${say(b.hs[k], b.hs_error[k])} ${feet(b.hs[k])}, period ${b.te[k].toFixed(1)} ± ${b.te_error[k].toFixed(1)} s. NOAA: ${say(b.noaa_hs[k])}.`;
    cursor.setAttribute('x1', x(k * step)); cursor.setAttribute('x2', x(k * step)); cursor.setAttribute('visibility', 'visible');
  };
  const rest = () => {
    cursor.setAttribute('visibility', 'hidden');
    const last = b.latest ? stop(`Last measured ${say(b.latest.hs)} ${feet(b.latest.hs)}, period ${b.latest.te.toFixed(1)} s, ${shortHour.format(Date.parse(b.latest.time))}`) : 'No reading arrived in time, so this is close to NOAA’s own forecast.';
    read.textContent = stop(`${last} Highest ahead ${say(b.hs[peak], b.hs_error[peak])}, ${shortHour.format(start + peak * step * HOUR)}`);
    if (s.kind === 'past') read.textContent = stop(`${last} Highest forecast ${say(b.hs[all], b.hs_error[all])}, ${shortHour.format(start + all * step * HOUR)}`);
  };
  let at = Math.min(s.first, s.last);
  const nearest = event => {
    const box = svg.getBoundingClientRect(), h = ((event.clientX - box.left) / box.width * W - L) / (W - L - R) * 96 - 24;
    return Math.max(0, Math.min(s.last, Math.round(h / step)));
  };
  svg.addEventListener('pointermove', event => show(at = nearest(event)));
  svg.addEventListener('pointerdown', event => show(at = nearest(event)));
  svg.addEventListener('pointerleave', rest);
  svg.addEventListener('blur', () => { read.setAttribute('aria-live', 'off'); rest(); });
  svg.addEventListener('keydown', event => {
    const move = {ArrowRight: 1, ArrowLeft: -1}[event.key];
    if (!move) return;
    event.preventDefault();
    read.setAttribute('aria-live', 'polite');
    show(at = Math.max(0, Math.min(s.last, at + move)));
  });
  rest();
  return [read, svg];
}

function numbers(b, data) {
  const start = Date.parse(data.start), body = element('tbody');
  for (let k = 0; k < b.hs.length; k += 2) {
    body.append(element('tr', {}, element('th', {scope: 'row'}, shortHour.format(start + k * data.step_hours * HOUR)), element('td', {}, say(b.hs[k], b.hs_error[k])),
      element('td', {}, `${b.te[k].toFixed(1)}\u00a0±\u00a0${b.te_error[k].toFixed(1)}\u00a0s`), element('td', {}, say(b.noaa_hs[k]))));
  }
  const head = element('tr', {}, ...['Time', 'Height', 'Energy period', 'NOAA’s height'].map(label => element('th', {scope: 'col'}, label)));
  return element('details', {}, element('summary', {}, 'Numbers every 6 hours'), element('table', {}, element('thead', {}, head), body));
}

export function draw(data, now) {
  const s = state(Date.parse(data.start), now, data.step_hours, data.buoys[0].hs.length);
  const box = document.getElementById('wf-now'), charts = document.getElementById('wf-charts');
  // The table's rows, written by scripts/sync_wave_forecast.py, give the order, the names and the parts of the page.
  const order = JSON.parse(box.dataset.buoys);
  const byId = new Map(data.buoys.map(b => [b.id, b])), shown = order.filter(o => byId.has(o.id));
  if (box.dataset.start === data.start) updateTable(box, data, s, shown.map(o => byId.get(o.id)));
  else box.querySelector('.wf-status').textContent = 'The table is from an older page. Reload to see the newest forecast.';
  const top = Math.max(4, Math.ceil(Math.max(...shown.flatMap(o => { const b = byId.get(o.id); return [...b.hs.map((v, k) => v + b.hs_error[k]), ...b.measured.map(m => m[1])]; })) / 2) * 2);
  charts.replaceChildren();
  for (const [part, title] of Object.entries(PARTS)) {
    const grid = element('div', {class: 'wf-grid'});
    for (const o of shown.filter(q => q.part === part)) {
      const b = byId.get(o.id), label = o.id.startsWith('cdip') ? `CDIP ${o.id.slice(4)}` : `NDBC ${o.id}`;
      grid.append(element('article', {class: 'wf-card'}, element('h4', {}, `${o.name} `, element('span', {}, label)), ...chart(b, data, s, top, o.name), numbers(b, data)));
    }
    if (grid.children.length) charts.append(element('h3', {class: 'wf-charts-part'}, title), grid);
  }
}

if (typeof document !== 'undefined') {
  const charts = document.getElementById('wf-charts');
  fetch(charts.dataset.source, {cache: 'no-cache'}).then(answer => {
    if (!answer.ok) throw new Error(String(answer.status));
    return answer.json();
  }).then(data => {
    draw(data, Date.now());
    setInterval(() => { if (!charts.contains(document.activeElement) && !charts.querySelector('details[open]')) draw(data, Date.now()); }, 15 * 60e3);
  }).catch(() => {
    charts.replaceChildren(element('p', {}, 'The forecast could not be loaded. Please reload the page.'));
  });
}
