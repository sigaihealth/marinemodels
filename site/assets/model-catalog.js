// All records, task links and evaluation notes are in the original HTML.
const catalog = document.querySelector('.catalog-main');
const lanes = [...catalog.querySelectorAll('.catalog-lane')];
const links = [...catalog.querySelectorAll('#lanes a')];
const select = document.querySelector('#lane-select');
const sorter = document.querySelector('#sort-control');
const byName = new Intl.Collator('en', { numeric: true, sensitivity: 'base' });
const dialog = document.querySelector('#compare-models');
const pickers = [...dialog.querySelectorAll('select')];
const all = [];

function element(tag, text, css) {
  const node = document.createElement(tag);
  if (text) node.textContent = text;
  if (css) node.className = css;
  return node;
}

// Build the comparison directly from the two published records, including access caveats.
function compareModels(records) {
  const output = dialog.querySelector('.compare-data');
  function update() {
    const pair = pickers.map((picker, i) => {
      for (const option of picker.options) option.disabled = option.value === pickers[1-i].value;
      return records[picker.value];
    });
    const row = (label, cells) => {
      const columns = element('div', null, 'compare-pair');
      columns.append(...cells);
      output.append(element('h3', label), columns);
    };
    output.replaceChildren();
    row('Record', pair.map(r => element('strong', r.name)));
    const fields = pair.map(r => new Map([...r.card.querySelectorAll('dt')].map(dt =>
      [dt.textContent, dt.nextElementSibling.textContent])));
    const labels = new Set(fields.flatMap(field => [...field.keys()]));
    for (const label of labels) {
      row(label, fields.map(field => element('p', field.get(label) || 'Not listed')));
    }
    row('Sources and tools', pair.map(r => r.card.querySelector('.catalog-links').cloneNode(true)));
  }
  pickers.forEach((picker, i) => {
    picker.replaceChildren(...records.map((r, index) => new Option(r.name, index)));
    picker.selectedIndex = i;
    picker.onchange = update;
  });
  update();
  dialog.showModal();
  dialog.scrollTop = 0;
}

for (const link of links) {
  const lane = document.getElementById(link.hash.slice(1));
  const list = lane.querySelector('.model-list');
  const records = Array.from(list.children, card => {
    const name = card.querySelector('summary strong').textContent;
    const task = card.querySelector('summary small').textContent;
    const accessGroup = card.dataset.access;
    card.querySelector('summary').append(element('span', accessGroup, 'access-tag'));
    return { card, name, accessGroup, lane, taskName: link.textContent,
      search: [name, task, accessGroup, link.textContent].join(' ').toLowerCase() };
  });
  all.push(...records);
  link.dataset.count = records.length;
  select.add(new Option(link.textContent, lane.id));

  const notes = element('details', null, 'catalog-methods');
  const tools = lane.querySelector('.list-tools');
  notes.append(element('summary', 'Inputs, evaluation and sources'), lane.querySelector('.lane-description'));
  const atlas = lane.querySelector('.lane-atlas');
  if (atlas) notes.append(atlas);
  notes.append(lane.querySelector('.comparison'));
  tools.before(notes);

  if (records.length > 1 && dialog.showModal) {
    const button = element('button', 'Compare', 'open-compare');
    button.setAttribute('aria-haspopup', 'dialog');
    button.addEventListener('click', () => compareModels(records));
    tools.append(button);
  }
  const controls = sorter.content.cloneNode(true);
  const order = controls.querySelector('select');
  order.addEventListener('change', () => {
    const sorted = records.slice();
    if (order.value !== 'default') {
      sorted.sort((a,b) => byName.compare(a[order.value],b[order.value]) || byName.compare(a.name,b.name));
    }
    list.replaceChildren(...sorted.map(record => record.card));
  });
  tools.append(controls);
}

document.querySelector('#catalog-stats').textContent = all.length + ' records · ' + lanes.length + ' research tasks';
catalog.querySelector('aside').prepend(document.querySelector('#model-search').content.cloneNode(true));
const search = catalog.querySelector('#search-models');
const content = catalog.querySelector('#lane-content');
const filterPrompt = new Option('All tasks', '');
filterPrompt.disabled = true;
const results = element('section', null, 'search-results');
results.hidden = true;
const resultTitle = element('h2');
resultTitle.setAttribute('role', 'status');
const resultList = element('div');
results.append(resultTitle, resultList);
content.append(results);

// Load the graphics only as needed. The archive and the catalog stay independently usable.
async function preview(lane) {
  if (lane.querySelector('.preview')) return;
  const slot = element('div', null, 'preview');
  lane.querySelector('h2').after(slot);
  try {
    if (['ocean-physics','satellite','plankton'].includes(lane.id)) {
      const {mountSample} = await import('./catalog-samples.mjs');
      await mountSample(slot, lane.id);
    } else {
      const {mountIllustration} = await import('./catalog-illustrations.mjs');
      mountIllustration(slot, lane.id);
    }
  } catch {
    slot.remove();
  }
}

function showLane(lane) {
  search.value = '';
  results.hidden = true;
  for (const item of lanes) item.hidden = item !== lane;
  for (const link of links) {
    if (link.hash === '#' + lane.id) link.setAttribute('aria-current','true');
    else link.removeAttribute('aria-current');
  }
  filterPrompt.remove();
  select.value = lane.id;
  preview(lane);
}
function currentLane() {
  return lanes.find(lane => '#' + lane.id === location.hash) || lanes[0];
}
function navigate(lane) {
  if (location.hash !== '#' + lane.id) history.pushState(null, '', '#' + lane.id);
  showLane(lane);
}

search.addEventListener('input', () => {
  const query = search.value.trim().toLowerCase();
  if (!query) return showLane(currentLane());
  const terms = query.split(/\s+/);
  const matches = all.filter(r => terms.every(term => r.search.includes(term)));
  lanes.forEach(lane => lane.hidden = true);
  links.forEach(link => link.removeAttribute('aria-current'));
  if (!filterPrompt.isConnected) select.prepend(filterPrompt);
  select.value = '';
  results.hidden = false;
  resultTitle.textContent = matches.length + (matches.length === 1 ? ' result' : ' results');
  resultList.replaceChildren();
  if (!matches.length) resultList.append(element('p','Try a model name, a task or an access type.'));
  for (const record of matches) {
    const result = element('button', null, 'result-link');
    result.append(element('strong',record.name),element('small',record.taskName + ' · ' + record.accessGroup));
    result.addEventListener('click', () => {
      navigate(record.lane);
      record.card.open = true;
      const summary = record.card.querySelector('summary');
      summary.focus({preventScroll:true});
      record.card.scrollIntoView({block:'start'});
    });
    resultList.append(result);
  }
});
search.addEventListener('keydown', e => {
  if (e.key === 'Escape') showLane(currentLane());
  if (e.key === 'Enter' && !results.hidden) {
    // Keep this keystroke from closing the summary as it receives focus.
    e.preventDefault();
    resultList.querySelector('button')?.click();
  }
});

for (const link of [...links,...document.querySelectorAll('.catalog-scene a')]) {
  link.addEventListener('click', event => {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button) return;
    event.preventDefault();
    const lane = document.getElementById(link.hash.slice(1));
    navigate(lane);
    if (link.closest('.catalog-scene')) {
      catalog.focus({preventScroll:true});
      catalog.scrollIntoView();
    } else if (content.getBoundingClientRect().top < 0) {
      content.scrollIntoView({block:'start'});
    }
  });
}
select.addEventListener('change', () => navigate(document.getElementById(select.value)));
window.addEventListener('hashchange', () => showLane(currentLane()));
showLane(currentLane());
select.hidden = false;
catalog.classList.add('catalog-enhanced');
