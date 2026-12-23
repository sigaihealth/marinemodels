(() => {
  'use strict'
  const story = document.getElementById('wave-power')
  if (!story) return

  // 0.2-degree squares, 48.4 to 42.0 N by 138.0 to 123.6 W, north first. "-" is land, "." is sheltered water.
  // Source: WAVERYS corrected to wave buoys, 2012-2025; see waves.html. One character a square:
  // output = 12 + n / 2, average output of Reference Model 3 as % of its 286 kW rating;
  // calm = n, % chance in October-March that waves stay under 2.5 m for the next 48 hours;
  // land = distance from land, 5n km up to 150 km, then 150 + 30(n - 30) km.
  const output = [
    'zzzyyyyxxxxxwwwwvvvuuuutttsssrrrqqqpppoonnnmmllkkjjihhgffedcaYXVUQG....--',
    'zzzyyyyxxxxwwwwvvvvuuuttttsssrrrqqqpppooonnmmllkkjjiihhgfeedbaYXWSN---...',
    'zzyyyyyxxxxwwwwvvvuuuutttssssrrrqqqpppoonnnmmllkkkjjiihggfedcbaYXUNI-----',
    'zzyyyyxxxxwwwwvvvvuuuutttsssrrrqqqpppooonnnmmllkkkjjiihhgfeedcbZYWRO-----',
    'zzyyyyxxxxwwwwvvvvuuuutttsssrrrqqqpppooonnnmmllkkkjjiihhggfedcbaZXUPO----',
    'zyyyyyxxxxwwwwvvvuuuutttssssrrrqqqpppooonnmmmllkkkjjiihhggfeddcaZYVSO----',
    'zyyyyxxxxwwwwvvvvuuuutttssssrrrqqqpppooonnmmmllkkkjjiiihggfeedcbaYXUR----',
    'yyyyxxxxxwwwwvvvuuuutttssssrrrqqqpppooonnnmmmllkkkjjiihhggfeedcbaZYVS9.--',
    'yyyyxxxxwwwwvvvvuuuttttssssrrrqqqpppooonnnmmmllkkkjjiihhggfeedcbaZYWRK---',
    'yyyxxxxxwwwwvvvuuuuttttsssrrrqqqqpppooonnnmmlllkkkjjiihhggfeedcbaZYXTN..-',
    'yyxxxxxwwwwvvvvuuuutttsssrrrrqqqppppoonnnmmmlllkkkjjiihhggfeedcbbaYWUJ.--',
    'yxxxxxwwwwvvvvuuuutttssssrrrqqqqpppooonnnmmmlllkkjjjiihhggfeedcbbaYXUN...',
    'xxxxxwwwwvvvvuuuutttssssrrrqqqqpppoooonnnmmmlllkkjjjiihhggffedccbaZXVQ.--',
    'xxxxwwwwvvvvuuuuttttsssrrrrqqqqpppooonnnnmmlllkkkjjjiihhggfeedccbaZXWS.--',
    'xxxwwwwvvvvvuuuttttssssrrrqqqqppppooonnnmmmlllkkkjjiihhhgffeedccbaZXWR.--',
    'xwwwwwvvvvuuuuttttssssrrrqqqqppppooonnnnmmlllkkkjjjiihhggffeedccbaZXWR..-',
    'wwwwvvvvvuuuuttttssssrrrrqqqqpppoooonnnmmmlllkkkjjjiihhggffeedccbaZXWP.--',
    'wwwvvvvvuuuuttttssssrrrrqqqqppppooonnnmmmmlllkkjjjiiihhggffeedcbbaZZWQ.--',
    'wvvvvvuuuuttttsssssrrrrqqqqppppooonnnnmmmlllkkkjjjiihhhggffeedcbbaZYWS---',
    'vvvvuuuuuttttssssrrrrrqqqqppppooonnnnmmmlllkkkjjjiiihhggffeeddcbbaYYVO.--',
    'vvvuuuuuttttssssrrrrqqqqqppppoooonnnmmmmlllkkkjjjiiihhggffeeddcbaZYXUK.--',
    'vuuuuuttttsssssrrrrqqqqpppppoooonnnnmmmlllkkkjjjjiihhhggffeedccbaZYXTM---',
    'uuuutttttssssrrrrrqqqqppppooooonnnnmmmmlllkkkjjjiiihhhggffeedccbaZYXSL---',
    'uuttttssssssrrrrqqqqqppppooooonnnnmmmmlllkkkkjjjiiihhggfffeddccbaZXXSR---',
    'tttttsssssrrrrrqqqqppppppoooonnnnmmmmllllkkkjjjiiiihhggfffeddccbaZZWQJ---',
    'tttsssssrrrrrqqqqqpppppooooonnnnmmmmllllkkkkjjjiiihhhggffeeedccbabZVQ----',
    'tsssssrrrrrqqqqqppppppoooonnnnnmmmmllllkkkkjjjjiiihhhggffeeddccbabZU-----',
    'ssssrrrrrqqqqqqpppppooooonnnnnmmmmllllkkkkkjjjiiihhhgggffeeddccbabYPI----',
    'ssrrrrrqqqqqppppppooooonnnnnnmmmmlllllkkkkjjjiiiihhhggfffeeddccbaZXMA----',
    'rrrrrqqqqqppppppoooooonnnnnmmmmmllllkkkkkjjjjiiihhhhggfffeeddccbaZXQ9----',
    'rrrqqqqqppppppoooooonnnnnnmmmmmllllkkkkkjjjjjiiihhhhgggffeeddccbaZZRM----',
    'rqqqqqppppppoooooonnnnnnmmmmmmllllkkkkkjjjjjiiiihhhhgggfffeeddccbaaTJ----',
    'qqqqppppppoooooonnnnnnmmmmmmllllllkkkkkjjjjjiiiiihhhhgggfffeeddccbcWLF---'
  ].join('')
  const calm = [
    '7777788888888899999999AAAAAAAAAAABBBBBBCCCCCCCDDDDDEEEFFFGHIJKMNORa....--',
    '77777888888888999999A9AAAAAAAAABAAABBBCCCCCCCCCDDDDDDEEFFGGHIJKLNQT---...',
    '777778888888899999999999AAAAAAAAAABBBBCCCCCCCCCDDDDDEEEFFGGHIJJKMOTX-----',
    '77788888888889999999999AAAAAAABABBBBBBCCCCCCCCCDDDDEEEFFGGGHHIJJLNQS-----',
    '77778888888999999999999AAAAAAAAABBBBBBCCCCCCCCCDDDDDEEFFFFGGHIIJKMORS----',
    '77788888888999999999999AAAAAAAAABBBBBBCCCCCCCCDDDDDEEEFFFGGGHHIJKKMPS----',
    '78888888888889999999999AAAAAABBABBBBBCCCCCCCCCDDDEEEEEFFFGGGHHIJJKMOR----',
    '8888888888888899999999AAAAAAABBBBBBBBCCCCCCCCDDDDEEEEFFFFGGGHHIIJKLNOl.--',
    '8888888888888999999999AAAAAAAABBBBBBBCCCCCCDDDDDDEEEEEFFFGGGHHIIJKLNQW---',
    '888888888888899999999AAAAAAAAAABBBBBCCCCCCCDDDDDDEEEEEFFFFGGHHIIJKKMOS..-',
    '88888888888889999999AAAAAAAAAAABBBBBBCCCCCCDDDDDEEEEEFFFFFGGHHIIIJKLNW.--',
    '88888888888999999999AAAAAAAAAAABBBBBCCCCCCDDDDDDDDEEEEFFFGGGHHIIJJKLNT...',
    '88888888888999999999AAAAAAAAAABBBBBBBCCCCCCDDDDDDEEEEEFFFGGHHHIIIJKLNQ.--',
    '888888888889999999999AAAAAAAAABBBBBCCCCCCDDDDDDEEEEEEFFFFFGHHHIIJJKLMP.--',
    '8888888888999999999999AAAAAAAABBBBCCCCCCCDDDDDEEEEEEEFFFFGGHHHIIJJKLMQ.--',
    '88888888899999999999AAAAAAAAABBBBBCCCCCDDDDDDDEEEEEEFFFGGGGHHHIIJJKLMP..-',
    '88888888999999999999AAAAAAAAABBBBBCCCCCDDDDDDDEEEEEFFFFGGGGHHHIIJJKKMR.--',
    '8888888999999999999AAAAAAAAABBBBBCCCCCCDDDDDEEEEEEFFFFFFGGGHHIIIJJKLMQ.--',
    '88888899999999999AAAAAAAABBBBBBBBCCCCCCDDDDDEEEEEEFFFFFFGGGHHIIJJJKLNP---',
    '88888999999999999AAAAAAABBBBBBBBCCCCCCDDDDDDEEEEEEFFFFFFGGGHHIIJJKKMOS.--',
    '8888899999999AAAAAAAAAAABBBBBBBCCCCCCDDDDDDEEEEEFEFFFFFFGGGHHIIJJKKMPY.--',
    '88898999999AAAAAAAAAAABBBBBBBCCCCCCCDDDDDDEEEEEEFFFFFFFGGGGHHIIIJKLMPU---',
    '898999999A9AAAAAAAAABABBBBBBBCCCCCCDDDDDDEEEEEEEEFFFFFGGGGHHHIIIJKLMQW---',
    '9999999999AAAAAAAAABBBBBBBCCCCCCCCDDDDDDEEEEEEEEEEFFFFFGGGHHHIIIJKLMPQ---',
    '9999999999AAAAAAAABBBBBBBCCCCCCCDDDDDDDDDDEEEEEEEEFFFFFGGGGHHIIIJKKNRW---',
    '9999999999AAAAAAAABBBBBCCCCCCCCDDDDDDDDDDDDDEEEEEEFFFFFGGGGHHIIIJKLNR----',
    '99999999AAAAAAAABBBBBBCCCCCCCCCDDDDDDDDDDDEEEEEEEEFFFFFGGGGHHHIIJKLO-----',
    '9999999AAAAAAAABBBBCBCCCCCCCCCDDDDDDDDDDDEEEEEEEEEFFFFFFGGGGHHIIJKMSX----',
    '999999AAAAAAAABBBBBBCCCCCCCCCDDDDDDDDDDDEEEEEEEEEEEFFFFGGGGGGHHIIJMWk----',
    '99999AAAAAAAABBBBBBCCCCCCDDDDDDDDDDDDDDEEEEEEEEEEEEEFFFFFGGGGGHHIKMSl----',
    '99AAAAAAAAAAABBBBBBCCCCCDDDDDDDDDDDDDDEEEEEEEEEEEEEEEEFFFGFGGGGHIJLSV----',
    'AAAAAAAAAAAABBBBBCCCCCCDDDDDDDDDDDDDDDEEEEEEEEEEEEEEEEFFFFFGGGGGHIKQY----',
    'AAAAAAAAABBBBBBCCCCCCCDDDDDDDDDDDDDEDEEEEEEEEEEEEEEEEEEFFFFFFFFGGIJOXd---'
  ].join('')
  const land = [
    'srrqqppoonnmmllkkjjjiihhggffeeddccbbaaaZZYYXXWWWVVUUSQOMKHFDCBBA853....--',
    'srrqqppooonnmmllkkjjiihhggffeeeddccbbaaZZYYYXXWWWVVUUTRPMKJHGGDA741---...',
    'ssrrqqppoonnmmllkkjjiihhhggffeeddccbbbaaZZYYYXXWWWVVVUUSQONLJGEB8531-----',
    'ssrrqqppoonnmmmllkkjjiihhggffeeeddccbbaaaZZYYYXXXWWWVVVUTSQNKIFCA741-----',
    'ssrrrqqppoonnmmllkkjjiiihhggffeedddccbbaaaZZZYYXXXWWWVVVVUSPMKHEB8531----',
    'tssrrqqppoonnmmmllkkjjiihhgggffeedddccbbbaaZZZYYYXXXWWWVVUTQNLIFCA852----',
    'tssrrrqqppoonnmmllkkkjjiihhggfffeedddccbbbaaaZZZYYXXXWWWVVUSPMKHEB852----',
    'ttssrrqqppooonnmmllkkjjjiihhggfffeedddccbbbaaaZZZYYYXXWWVVUTQNKHEB8532.--',
    'ttsssrrqqppoonnmmmllkkjjiiihhggfffeedddcccbbbaaaZZYYXXWWVVUUROLIFDA852---',
    'uttssrrqqqppoonnmmlllkkjjiiihhgggffeeedddcccbbbaaZZYYXXWWVVUSPNKHEB853..-',
    'uuttssrrqqppooonnmmlllkkjjiiihhgggfffeedddcccbbaaZZYYXXWWVVUUROLIFDA85.--',
    'uuttsssrrqqppooonnmmlllkkjjiiihhgggfffeeeddccbbaaZZZYYXXWWVVUSQNKHEB85...',
    'vuuttssrrrqqppoonnnmmlllkkjjjiihhhgggfffeeddccbbaaZZYYXXWWVVUTQNKHEB85.--',
    'vvuuttssrrqqqppoonnnmmlllkkjjjiiihhhggffeeddccbbbaaZZYYXWWVVUTQNKHEB85.--',
    'vvuuuttssrrqqqppoonnnmmlllkkkjjiiihhhggffeeddccbbaaZZYYXXWVVUUQNKHEB85.--',
    'wvvuutttssrrqqqppooonnmmmllkkkjjjiihhggffeedccbbaaZZYYXXWWVVUTQNKHEB85..-',
    'wwvvuutttssrrqqqppooonnmmmlllkkjjiihhggffeddccbbaaZZYYXXWWVVUSPMJGDA85.--',
    'xwwvvuutttssrrrqqppooonnnmmllkkjjiihhggfeeddccbbaaZZYYXXWWVVUROLHEB853.--',
    'xwwwvvuutttssrrrqqpppoonnmmllkkjjiihhggffeddccbbaaZZYYXXWWVVUROLHEB852---',
    'xxwwwvvuutttssrrrqqppoonnmmllkkjjiihhgffeeddccbbaaZZYYXXWWVVUROLIEB853.--',
    'yxxwwwvvuuuttssrrqqppoonnmmllkjjiihhggffeeddccbbaaZZYYXXWWVVUROLIEB853.--',
    'yyxxxwwvvuuttssrrqqppoonnmllkkjjiihhggffeeddccbaaZZYYXXWWWVVUROLIEB852---',
    'zyyxxxwwvvuttssrrqqppoonmmllkkjjiihhggffeddccbbaaZZYYXXWWVVUTQOLIEB852---',
    'zzyyxxwwvvuttssrrqqppoonmmllkkjjiihhggfeeddccbbaaZZYYXWWVVUUROLIGDA852---',
    'zzyyxxwwvvuttssrrqqppoonmmllkkjjiihhgffeeddccbbaaZYYXXWWVVUSPMJGDA8532---',
    'zzyyxxwwvvuttssrrqqppoonmmllkkjjiihhgffeeddccbbaaZYYXXWWVVUSOLIFC8532----',
    'zzyyxxwwvvuutssrrqqppoonnmllkkjjiihhgffeeddccbbaaZYYXXWWVVUSOLIFB852-----',
    'zzyyxxwwvvuuttsrrqqppoonnmllkkjjiihhggfeeddccbbaaZYYXXWWVVUSOLIFC8532----',
    'zzzyxxwwvvuuttsrrqqppoonnmmlkkjjiihhggfeeddccbbaaZZYXXWWVVUSPMJGDB852----',
    'zzzyyxwwvvuuttssrqqppoonnmmllkjjiihhggffeedccbbaaZZYYXXWWVUUROLIFB852----',
    'zzzyyxxwvvuuttssrrqqpoonnmmllkkjiihhggffeeddccbaaZZYYXXWWVVUSPLIFB852----',
    'zzzyyxxwwvvuttssrrqqpponnmmllkkjjiihggffeeddccbbaaZZYYXWWVVUSPLIFC852----',
    'zzzyyxxwwvvuutssrrqqppoonnmllkkjjiihhggffeedccbbaaZZYYXWWVVUSPMIFC9532---'
  ].join('')
  // Squares with at least 10 km2 of sea 40-100 m deep over soft sea floor, about 0.8 km clear of charted cables, outside the Olympic Coast
  // sanctuary and the fish-habitat areas of 50 CFR 660.77-660.78. Depth: NOAA ETOPO 2022, 15 arc-seconds. Cables: MarineCadastre.
  // Sea floor: PMEP West Coast substrate map, read at 20 or more points a square; every cell where the answer was close. Numbers count squares from the north-west corner.
  const room = new Set([
    505, 506, 578, 579, 651, 652, 653, 725, 726, 798, 799, 872, 945, 1018, 1091, 1164,
    1237, 1310, 1382, 1383, 1455, 1456, 1527, 1528, 1529, 1601, 1602, 1674, 1675, 1748, 1820, 1821,
    1893, 1965, 2038, 2039, 2111, 2184, 2185, 2257, 2258, 2331, 2404,
  ])
  const COLS = 73, ROWS = 33, EXTRA = 15
  const digits = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
  const squares = []
  for (let i = 0; i < output.length; i++) {
    if (output[i] === '-' || output[i] === '.') continue
    const far = digits.indexOf(land[i])
    squares.push({ i, output: 12 + digits.indexOf(output[i]) / 2, calm: digits.indexOf(calm[i]), room: room.has(i), km: far <= 30 ? far * 5 : 150 + (far - 30) * 30 })
  }
  const at = new Map(squares.map(s => [s.i, s]))
  const stops = [25, 50, 75, 100, 150, 200, 300, 500, 800, Infinity]
  const ramp = [[25, '#7bbac2'], [30, '#55a0ab'], [35, '#2f8795'], [40, '#166b7a'], [Infinity, '#07505d']]
  const colour = value => ramp.find(step => value < step[0])[1]
  const presets = [
    { name: 'Most power', calm: 0, reach: 9, depth: false,
      note: 'No limits, so the pin goes to the highest output. But the water there is far too deep for this machine, any port is a long way off and calm seas are rare.' },
    { name: 'Right sea floor', calm: 0, reach: 9, depth: true,
      note: 'Only a strip of shelf is left, and the pin sits in a soft gap between two rocky, protected banks. The machine makes about 14 points less there, but the chance of calm is about three times as high.' },
    { name: 'Easier repairs', calm: 25, reach: 9, depth: true,
      note: 'Now ask for a one-in-four chance of calm as well. The pin moves in to about 25 km from land and gives up only about 2 points of output.' },
  ]
  const places = [['Astoria', 46.19, -123.83], ['Newport', 44.63, -124.05], ['Coos Bay', 43.37, -124.22]]
  const left = lon => 100 * (lon + 138.1) / (.2 * (COLS + EXTRA))
  const top = lat => 100 * (48.5 - lat) / (.2 * ROWS)

  const root = story.querySelector('.story-interactive')
  root.classList.add('wp-panel')
  root.innerHTML = `
    <h3>Where would you put it?</h3>
    <div class="si-options" role="group" aria-label="What matters most">
      ${presets.map(p => `<button type="button">${p.name}</button>`).join('')}
    </div>
    <div class="wp-map" tabindex="0" role="application" aria-label="Map of the sea off Oregon and Washington. Arrow keys move the pin.">
      <canvas width="${COLS + EXTRA}" height="${ROWS}" aria-hidden="true"></canvas>
      ${places.map(([name, lat, lon]) => `<span class="wp-place" style="left:${left(lon)}%;top:${top(lat)}%">${name}</span>`).join('')}
      <span class="wp-scale" style="width:${100 * 200 / (111.2 * Math.cos(45.2 * Math.PI / 180) * .2 * (COLS + EXTRA))}%">200 km</span>
      <span class="wp-pin" hidden></span>
    </div>
    <div class="wp-key"><span>Average output of Reference Model 3, % of rated power</span>
      <ol>${['under 25', '25', '30', '35', '40+'].map((label, i) => `<li style="--c:${ramp[i][1]}">${label}</li>`).join('')}<li style="--c:#dfe6e2">ruled out</li></ol>
    </div>
    <dl class="wp-facts"><div><dt>Average output</dt><dd></dd></div><div><dt>Chance of calm</dt><dd></dd></div><div><dt>From land</dt><dd></dd></div></dl>
    <p class="wp-note">Chance of calm: from a random moment in October–March, waves stay under 2.5 m for two days.</p>
    <label class="wp-depth"><input type="checkbox"> <span>Only water 40–100 m deep, with a soft sea floor outside protected areas</span></label>
    <label class="wp-limit"><span>Chance of calm, at least <b></b></span><input type="range" min="0" max="35" step="1"></label>
    <label class="wp-limit"><span>Distance from land <b></b></span><input type="range" min="0" max="9" step="1"></label>
    <p class="wp-count"></p>
    <p class="si-caption" role="status"></p>`
  const find = selector => root.querySelector(selector)
  const map = find('.wp-map'), pin = find('.wp-pin'), context = find('canvas').getContext('2d')
  const [need, reach] = root.querySelectorAll('input[type=range]')
  const deep = find('.wp-depth input')
  const [needText, reachText] = root.querySelectorAll('.wp-limit b')
  const facts = root.querySelectorAll('.wp-facts dd')
  const buttons = root.querySelectorAll('.si-options button')
  const passes = square => square.calm >= need.valueAsNumber && square.km <= stops[reach.valueAsNumber] && (square.room || !deep.checked)
  let current

  function place(square) {
    current = square
    pin.hidden = !square
    facts[0].textContent = square ? Math.round(square.output) + '%' : '–'
    facts[1].textContent = square ? square.calm + '%' : '–'
    facts[2].textContent = square ? '~' + square.km + ' km' : '–'
    if (!square) return
    pin.style.left = `max(.6rem, ${100 * (square.i % COLS + .5) / (COLS + EXTRA)}%)`
    pin.style.top = `clamp(.6rem, ${100 * (Math.floor(square.i / COLS) + .5) / ROWS}%, 100% - .6rem)`
  }

  function update(note) {
    const open = squares.filter(passes)
    context.fillStyle = '#cfd3c2'
    context.fillRect(0, 0, COLS + EXTRA, ROWS)
    for (let i = 0; i < output.length; i++) {
      if (output[i] === '-') continue
      const square = at.get(i)
      context.fillStyle = square && passes(square) ? colour(square.output) : '#dfe6e2'
      context.fillRect(i % COLS, Math.floor(i / COLS), 1, 1)
    }
    const best = open.reduce((a, b) => !a || b.output > a.output || (b.output === a.output && (b.calm > a.calm || (b.calm === a.calm && b.km < a.km))) ? b : a, null)
    place(best)
    needText.textContent = need.value + '%'
    need.setAttribute('aria-valuetext', need.value + ' percent')
    const limit = stops[reach.valueAsNumber]
    reachText.textContent = limit === Infinity ? 'any' : 'up to ' + limit + ' km'
    reach.setAttribute('aria-valuetext', reachText.textContent)
    buttons.forEach((button, i) => button.setAttribute('aria-pressed', String(presets[i].calm === need.valueAsNumber && presets[i].reach === reach.valueAsNumber && presets[i].depth === deep.checked)))
    find('.wp-count').textContent = `${open.length.toLocaleString('en-US')} of ${squares.length.toLocaleString('en-US')} squares of sea left`
    find('.si-caption').textContent = note || (best ? 'The pin marks the highest output left. Tap the map to try another square.' : 'Nowhere is left. Loosen one of the limits.')
  }

  function choose(square) {
    if (!square) return
    place(square)
    find('.si-caption').textContent = passes(square) ? 'Your square passes the limits.' :
      deep.checked && !square.room ? 'Your square is ruled out: too little water 40–100 m deep with a soft sea floor, clear of cables and protected areas.' :
      square.calm < need.valueAsNumber ? 'Your square is ruled out: too little chance of calm.' : 'Your square is ruled out: too far from land.'
  }

  buttons.forEach((button, i) => button.addEventListener('click', () => {
    need.value = presets[i].calm
    reach.value = presets[i].reach
    deep.checked = presets[i].depth
    update(presets[i].note)
  }))
  for (const limit of [need, reach, deep]) limit.addEventListener('input', () => update())
  map.addEventListener('click', event => {
    const box = map.getBoundingClientRect()
    const x = Math.floor((event.clientX - box.left) / box.width * (COLS + EXTRA)), y = Math.floor((event.clientY - box.top) / box.height * ROWS)
    if (x < COLS) choose(at.get(y * COLS + x))
  })
  map.addEventListener('keydown', event => {
    const step = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -COLS, ArrowDown: COLS }[event.key]
    if (!step) return
    event.preventDefault()
    if (!current) return choose(squares[0])
    const next = current.i + step
    if (Math.abs(step) > 1 || Math.floor(next / COLS) === Math.floor(current.i / COLS)) choose(at.get(next))
  })
  buttons[0].click()
  root.hidden = false
})()
