// Reads the newest three-day wave forecast (live/wave-forecast.json, published by scripts/publish_wave_forecast.sh without
// a site release; the copy stored with the page if that one cannot be read), draws it, and is honest about the time:
// "next 24 hours" starts now, an old forecast says how old it is, and one with under a day left is not shown as current.
const HOUR = 3600e3, FEET = 3.28084, OLD = 36, PAST = 48;  // hours since the forecast's start
const STEPS = 25, STEP = 3;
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

// Whether a file may be shown: the limits of check in scripts/sync_wave_forecast.py, for the buoys this page knows.
export function usable(data, ids) {
  const within = (x, high) => typeof x === 'number' && x > 0 && x < high;
  const series = (values, high) => Array.isArray(values) && values.length === STEPS && values.every(x => within(x, high));
  const time = text => Number.isFinite(Date.parse(text));
  const buoy = b => ['hs', 'hs_error', 'noaa_hs'].every(k => series(b[k], 25)) && ['te', 'te_error', 'noaa_te'].every(k => series(b[k], 30))
    && Array.isArray(b.beyond) && Array.isArray(b.measured) && b.measured.every(m => m[0] >= -24 && m[0] <= 0 && within(m[1], 25))
    && (b.latest === null || (time(b.latest?.time) && within(b.latest.hs, 25) && within(b.latest.te, 30)));
  if (data?.schema !== 1 || data.step_hours !== STEP || !time(data.start) || !Array.isArray(data.buoys)) return false;
  const known = data.buoys.filter(b => ids.includes(b?.id)), r = data.record;
  return known.length >= 8 && known.every(buoy)
    && (r === null || (time(r?.from) && time(r.to) && Array.isArray(r.rows) && r.rows.every(x => ['from', 'to', 'values', 'noaa', 'ours', 'stated'].every(k => Number.isFinite(x[k])))));
}

// The forecast with the latest start among those that may be shown.
export function newest(files, ids) {
  return files.filter(data => usable(data, ids)).sort((a, b) => Date.parse(b.start) - Date.parse(a.start))[0];
}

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

function updateTable(box, data, s, shown, byId) {
  const status = box.querySelector('.wf-status');
  status.textContent = statusText(data, s);
  status.classList.toggle('wf-old', s.kind === 'old' || s.kind === 'past');
  const scroll = box.querySelector('.table-scroll'), note = box.querySelector('.wf-note');
  scroll.hidden = s.kind === 'past';
  note.hidden = true;
  if (s.kind === 'past') return;
  const heads = scroll.querySelectorAll('thead th');
  heads[2].textContent = 'Next 24 hours';
  heads[3].textContent = `Until ${hourText.format(Date.parse(data.start) + 72 * HOUR)}`;
  let marked = false;
  const row = o => {
    const b = byId.get(o.id);
    const cell = k => {
      const dagger = b.beyond.includes(k * data.step_hours);
      marked ||= dagger;
      const parts = [say(b.hs[k], b.hs_error[k]) + ' ', element('span', {}, feet(b.hs[k]))];
      return dagger ? [...parts, element('sup', {}, '†')] : parts;
    };
    const day = highest(b.hs, s.first, s.last24), all = highest(b.hs, s.first, s.last);
    const latest = b.latest ? [say(b.latest.hs) + ' ', element('span', {}, feet(b.latest.hs))] : ['none in time'];
    return element('tr', {}, element('th', {scope: 'row'}, `${o.name} `, element('span', {}, o.where)), ...[latest, cell(day), cell(all),
      [hourText.format(Date.parse(data.start) + all * data.step_hours * HOUR)]].map(children => element('td', {}, ...children)));
  };
  const bodies = Object.entries(PARTS).map(([part, title]) => {
    const rows = shown.filter(o => o.part === part).map(row);
    return rows.length ? element('tbody', {}, element('tr', {class: 'wf-part'}, element('th', {scope: 'rowgroup', colspan: '5'}, title)), ...rows) : '';
  });
  scroll.querySelectorAll('tbody').forEach(body => body.remove());
  scroll.querySelector('table').append(...bodies);
  note.hidden = !marked;
}

// How the issued forecasts have done, in the words of block in scripts/sync_wave_forecast.py.
export function recordCaption(record) {
  const day = t => Object.fromEntries(pieces.formatToParts(Date.parse(t)).map(part => [part.type, part.value]));
  const a = day(record.from), z = day(record.to), year = format({year: 'numeric'}).format(Date.parse(record.to));
  return `Typical height error of the ${record.forecasts} forecasts scored so far, ${a.day} ${a.month} to ${z.day} ${z.month} ${year}`;
}

function updateRecord(record) {
  const box = document.getElementById('wf-record');
  if (!box || !record?.rows.length) return;
  box.querySelector('caption').textContent = recordCaption(record);
  box.querySelector('tbody').replaceChildren(...record.rows.map(x => element('tr', {}, element('th', {scope: 'row'}, `${x.from}–${x.to}`),
    element('td', {}, x.values.toLocaleString('en-US')), ...[x.noaa, x.ours, x.stated].map(v => element('td', {}, `${v.toFixed(2)} m`)))));
  document.getElementById('wf-record-note').hidden = Date.parse(record.to) - Date.parse(record.from) >= 30 * 24 * HOUR;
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
  // The page, written by scripts/sync_wave_forecast.py, gives the order, the names and the places of the buoys.
  const order = JSON.parse(box.dataset.buoys);
  const byId = new Map(data.buoys.map(b => [b.id, b])), shown = order.filter(o => byId.has(o.id));
  updateTable(box, data, s, shown, byId);
  updateRecord(data.record);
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

async function read(address) {
  try {
    const answer = await fetch(address, {cache: 'no-cache', signal: AbortSignal.timeout(10e3)});
    return answer.ok ? await answer.json() : null;
  } catch { return null; }
}

if (typeof document !== 'undefined') {
  const charts = document.getElementById('wf-charts'), box = document.getElementById('wf-now');
  const ids = JSON.parse(box.dataset.buoys).map(o => o.id);
  let shown;  // the forecast on the page
  const refresh = async () => {
    const live = await read(charts.dataset.source);
    const files = usable(live, ids) && live.start >= box.dataset.start ? [live] : [live, await read(charts.dataset.stored)];
    const data = newest([...files, shown].filter(Boolean), ids);
    if (data && !(shown && (charts.contains(document.activeElement) || charts.querySelector('details[open]')))) draw(shown = data, Date.now());
    return data;
  };
  // A stored table that is no longer current is not shown while the newest forecast is on its way.
  if (state(Date.parse(box.dataset.start), Date.now()).kind !== 'current') {
    box.querySelector('.wf-status').textContent = 'Loading the newest forecast…';
    box.querySelector('.table-scroll').hidden = box.querySelector('.wf-note').hidden = true;
  }
  refresh().then(data => {
    if (data) return;
    charts.replaceChildren(element('p', {}, 'The forecast could not be loaded. Please reload the page.'));
    box.querySelector('.wf-status').textContent = 'The newest forecast could not be loaded. Please reload the page.';
    box.querySelector('.table-scroll').hidden = box.querySelector('.wf-note').hidden = true;
  });
  setInterval(refresh, 15 * 60e3);
}
