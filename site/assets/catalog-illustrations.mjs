// Schematic drawings for catalog tasks. None of the marks are model outputs.
const repeat = (n, draw) => Array.from({ length:n }, (_, i) => draw(i)).join("");

function sea(id, surface = "#228b88") {
  return `<defs>
    <linearGradient id="ci-water-${id}" x2="0" y2="1">
      <stop stop-color="${surface}"/><stop offset="1" stop-color="#093e4b"/>
    </linearGradient>
    <linearGradient id="ci-rays-${id}" x2="0" y2="1">
      <stop stop-color="#c5ffe0" stop-opacity=".25"/><stop offset="1" stop-color="#c5ffe0" stop-opacity="0"/>
    </linearGradient>
  </defs>
  <rect width="420" height="168" fill="url(#ci-water-${id})"/>
  <path fill="url(#ci-rays-${id})" d="M50 0H94L0 137V92ZM108 0H121L39 150H12ZM164 0H246L188 147H81ZM260 0H280L226 144H195ZM342 0H354L337 113H311Z"/>
  <g fill="#e8ffe5" opacity=".42">
    ${repeat(64, i => `<circle cx="${(i * 379) % 421}" cy="${(i * i * 19) % 161}" r="${[.55, .7, .95][i%3]}"/>`)}
  </g>`;
}

function waves() {
  // Scale around the first marked crest. Height stays fixed.
  const wave = "M-92 59 " + "c40 0 42 55 84 55s44 -55 84 -55 ".repeat(4);
  return `<defs>
    <linearGradient id="ci-sky" x2="0" y2="1">
      <stop stop-color="#aedbd6"/><stop offset="1" stop-color="#f7eed0"/>
    </linearGradient>
    <linearGradient id="ci-swell" x2="0" y2="1">
      <stop stop-color="#19a299"/><stop offset="1" stop-color="#0b4150"/>
    </linearGradient>
  </defs>
  <rect width="420" height="168" fill="url(#ci-sky)"/>
  <circle cx="379" cy="46" r="20" fill="#ffcf81"/>
  <path fill="#6ca4a0" d="M420 46Q389 38 367 59L334 65 300 83H420Z"/>
  <path fill="#41847e" d="M420 59 395 61 372 75 347 81H420Z"/>
  <path d="M17 27q6 -2 9 3 2 -6 9 -6m-3 12q5 -1 8 2 2 -4 6 -4" stroke="#2f6566" stroke-width="1.6" fill="none"/>
  <path fill="#7cbbb4" d="M0 78Q95 66 170 76T320 74T420 77V168H0Z"/>
  <g class="ci-swell">
    <path d="${wave}V168H-92Z" fill="url(#ci-swell)"/>
    <path d="${wave}" fill="none" stroke="#f6ffea" stroke-width="3"/>
    ${repeat(4,i=>`<path d="${wave}" fill="none" transform="translate(0 ${9 + i*16})" opacity="${.55-i*.1}" stroke="#8ce5ce" stroke-width="1.2"/>`)}
    <path d="M76 50V26H244V50M76 26l7 -4m-7 4 7 4m161 -4 -7 -4m7 4 -7 4" stroke="#154f50" stroke-width="1.6" fill="none" vector-effect="non-scaling-stroke"/>
  </g>
  <g fill="#ffcc78" stroke="#0b5254" stroke-width="2">
    <circle cx="76" cy="59" r="5.5"/><circle class="ci-crest" cx="244" cy="59" r="5.5"/>
  </g>`;
}

function sample() {
  return `${sea("sample", "#74b894")}
    <path fill="#c5e8db" d="M0 0H420V38Q353 34 286 38T139 37T0 39Z"/>
    <path d="M0 39 Q64 34 139 37T286 38T420 38" stroke="#f5ffec" stroke-width="2.5" fill="none"/>
    <g fill="#f3eeda">
      <path d="M78 20H167V35H78ZM121 11H155V21H121Z"/>
      <path d="M61 28 150 29 186 22 176 37Q116 41 60 36Z" fill="#153f47"/>
      <path d="M62 35H178L172 40H64Z" fill="#cb6547"/>
      <path d="M125 13H137V18H125ZM140 13H151V18H140Z" fill="#16625e"/>
      <path d="M71 28V11H40V28M113 20V5M108 10H118" stroke="#214b4e" stroke-width="2.5" fill="none"/>
      <path d="M40 15H77L81 20H65" stroke="#c18a37" stroke-width="3" fill="none"/>
    </g>
    <path d="M0 143 Q95 123 173 147T326 142Q385 125 420 116V168H0Z" fill="#205958"/>
    <path d="M0 149 Q137 135 229 158T420 132V168H0Z" fill="#0b383f"/>
    <g transform="translate(328 27)">
      <path d="M-47 106Q-36 76 0 69 L71 13 94 11V135Z" fill="#255a50"/>
      <path d="M30 114q20 -29 33 -31L92 63v67Z" fill="#103f42"/>
    </g>
    <clipPath id="ci-below-boom"><rect y="13" width="420" height="155"/></clipPath>
    <g clip-path="url(#ci-below-boom)">
      <g class="ci-bottle">
        <rect x="0" y="50" width="420" height="29" fill="#eaffb8" opacity=".14"/>
        <path d="M0 64H420" stroke="#ffedac" stroke-width="1.5" stroke-dasharray="5 5"/>
        <path d="M40 -48V41L30 49H50L40 41" fill="none" stroke="#143e48" stroke-width="2"/>
        <rect x="28" y="48" width="24" height="33" rx="5" fill="#ffcc72" stroke="#184848" stroke-width="2"/>
        <path d="M32 54V75 M48 54V75 M40 54V75" stroke="#1a595e" stroke-width="4"/>
        <path d="M29 53H51 M29 76H51" stroke="#fff4d1" stroke-width="2"/>
      </g>
    </g>
    <circle cx="40" cy="13" r="3.2" fill="#ffd786" stroke="#143e48" stroke-width="1.5"/>
    <g fill="#bbe39d">${repeat(46,i=>`<ellipse cx="${74 + i*213%337}" cy="${43 + (i*i*41 + 5*i)%29}" rx="1.7" ry="1.1"/>`)}</g>`;
}

function fish() {
  const school = [[16,42,.72],[97,76,1.05],[192,25,.78],[301,62,.9],[232,109,.62]];
  return `${sea("fish")}
    <defs>
      <linearGradient id="ci-silver" x2="0" y2="1">
        <stop stop-color="#1b4856"/><stop offset=".42" stop-color="#aacbc2"/>
        <stop offset=".68" stop-color="#ebeee0"/><stop offset="1" stop-color="#89b6b6"/>
      </linearGradient>
      <g id="ci-fish">
        <path fill="#eba352" d="M20 16Q7 8 0 7L5 18 0 30 19 22M40 11 44 1 61 10M36 27 45 33 51 29Z"/>
        <path fill="url(#ci-silver)" d="M13 17Q22 16 32 11C52 2 76 7 84 18Q79 30 55 30C34 30 26 21 13 22Z"/>
        <path d="M19 19Q51 14 66 18M65 10Q58 18 65 26M78 20H83" fill="none" stroke="#225659"/>
        <path d="M60 19 41 22 48 25Z" fill="#d89143"/>
        <circle cx="72" cy="16" r="3.3" fill="#143b40" stroke="#ffe9ba"/>
        <path d="M32 13H53" stroke="#21454c" stroke-width="2" stroke-dasharray="1.8 4"/>
      </g>
    </defs>
    <path d="M0 120Q40 107 66 135T164 152T263 151T420 115V168H0Z" fill="#17575b"/>
    <path d="M0 136 Q28 125 70 153T161 164T264 162 Q355 161 420 112V168H0Z" fill="#092f3c"/>
    <g stroke="#d1986c" stroke-width="2" fill="none">
      <path d="M38 156q8 -30 -2 -55m5 36q-19 -4 -22 -21m23 13 13 -11 2 -14m-22 13 -11 -11m28 17 13 -5m-40 12 -13 -5"/>
      <path d="M69 160 83 135 79 124M78 146 67 137M83 135 90 129"/>
    </g>
    <g class="ci-school">
      ${school.map(([x,y,s])=>`<g transform="translate(${x} ${y}) scale(${s})">
        <use href="#ci-fish"/>
        <rect class="ci-a" x="-4" y="-4" width="92" height="41" rx="2" fill="none" stroke="#ffe19a" stroke-width="1.6" vector-effect="non-scaling-stroke"/>
      </g>`).join("")}
    </g>
    <path class="ci-b" d="M-4 -4H424V172H-4Z M58 16H362V152H58Z" fill="#082e36" fill-opacity=".78" stroke="#ffdd92" stroke-width="2" fill-rule="evenodd"/>`;
}

function reef() {
  // Reuse the same geometry for the animal and its pixel mask.
  const branch = `M116 136 Q109 109 117 76 L110 48 M115 94 Q87 94 78 73 L76 49
    M85 85 Q66 85 62 65 L49 57 M75 66 L91 55 93 37 M115 73 Q136 57 131 33
    M127 56 Q144 57 151 40 L163 34 M113 116 Q162 111 165 85 L164 66
    M152 102 Q145 97 143 81 M166 85 L184 74 188 59 M111 117 Q80 117 67 104 L45 96
    M147 48 L142 28 M113 57 L100 44`;
  return `${sea("reef", "#258991")}
    <defs>
      <g id="ci-colony" stroke-linejoin="round" stroke-linecap="round">
        <path d="${branch}" fill="none" stroke="currentColor" stroke-width="13"/>
        <path d="M208 139Q206 116 223 107 C217 91 235 77 249 81 C252 59 285 53 300 67
          Q326 58 339 86 Q364 91 360 110 Q376 114 373 134 Q299 149 208 139Z" fill="currentColor"/>
      </g>
    </defs>
    <path fill="#466f65" d="M0 100Q58 98 84 129Q164 98 235 122T420 90V168H0Z"/>
    <path fill="#a0ada0" d="M0 137Q106 113 192 135T420 120V168H0Z"/>
    <path fill="#19484a" d="M0 142 29 139 50 128 70 131 107 116 141 125 183 118 220 128 263 142 126 152 85 146 0 157ZM368 141 386 120 420 107V168H396Z"/>
    <use href="#ci-colony" color="#d87a57"/>
    <path d="${branch}" fill="none" stroke="#ffbb7e" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" transform="translate(-2 -2)"/>
    <path d="${branch}" fill="none" stroke="#ffe2aa" stroke-width="3" stroke-linecap="round" stroke-dasharray=".4 6"/>
    <g transform="translate(294 108)">
      ${repeat(6,i=>`<path fill="none" stroke="#ffb375" stroke-width="3.6" stroke-linecap="round" transform="scale(${1-i*.13})" d="M-76 19 Q-70 0 -58 1 Q-59 -20 -38 -20 Q-24 -53 10 -34 Q33 -40 40 -17 Q59 -15 61 3 Q72 5 69 21 Q38 34 -1 26 Q-54 19 -76 19Z"/>`)}
    </g>
    <g fill="#ddc9a5">${repeat(26,i=>`<ellipse cx="${i*73%385}" cy="${149+i*23%19}" rx="${1+i%4}" ry="1.5"/>`)}</g>
    <g class="ci-b">
      <rect width="420" height="168" fill="#072e39" opacity=".65"/>
      <use href="#ci-colony" color="#ffdd90"/>
    </g>`;
}

function audio() {
  const sweep = "M56 125 Q96 126 109 88 T154 47 M202 125 Q235 126 248 89 T292 47";
  const clicks = "M169 43V132 M179 22V132 M189 37V132 M317 33V132 M329 18V132 M341 36V132 M353 17V132 M365 28V132 M377 38V132";
  return `<defs>
    <linearGradient id="ci-noise" x2="0" y2="1">
      <stop stop-color="#0b323e"/><stop offset=".8" stop-color="#0e545b"/><stop offset="1" stop-color="#177779"/>
    </linearGradient>
  </defs>
  <rect width="420" height="168" fill="#0b323e"/>
  <rect x="39" y="12" width="363" height="124" fill="url(#ci-noise)"/>
  <path d="M39 44H402M39 74H402M39 105H402M111 12V136M183 12V136M255 12V136M327 12V136" stroke="#a0e6d2" opacity=".19"/>
  <g opacity=".23" stroke="#a9edd1" stroke-width="1">
    ${repeat(117,i=>`<path d="M${42+i*3} 135v-${i*19%106}" stroke-dasharray="${i%8+1} ${4+i%7}"/>`)}
  </g>
  <g stroke="#ffe298" fill="none" stroke-linecap="round">
    ${[sweep, clicks].map((line,i)=>`<g class="${i ? "ci-clicks" : "ci-sweeps"}">
      <path d="${line}" opacity=".12" stroke-width="12"/>
      <path d="${line}" opacity=".35" stroke-width="6"/>
      <path d="${line}" stroke-width="2.5"/>
    </g>`).join("")}
  </g>
  <path d="M39 12V136H402M35 18L39 12 43 18M396 132 402 136 396 140" stroke="#daefdd" stroke-width="1.5" fill="none"/>
  <g fill="#e1f5e8" font-size="15" text-anchor="middle">
    <text transform="translate(23 74) rotate(-90)">Frequency</text><text x="219" y="157">Time</text>
  </g>`;
}

function evidence() {
  return `${sea("log")}
    <path d="M165 81H253M245 75 253 81 245 87" stroke="#a1cfc1" stroke-width="2" fill="none" stroke-dasharray="4 4"/>
    <path class="ci-a" d="M165 81H253M245 75 253 81 245 87" stroke="#ffda88" stroke-width="3" fill="none"/>
    <g transform="translate(30 15) rotate(-4 69 68)">
      <rect x="6" y="5" width="137" height="132" rx="6" fill="#113f48"/>
      <rect width="135" height="132" rx="5" fill="#faf4df"/>
      <rect x="10" y="-5" width="4" height="140" rx="2" fill="#b96547"/>
      <text x="76" y="25" text-anchor="middle" fill="#365959" font-size="14" font-weight="650">Sensor log</text>
      <path d="M27 36H121M27 96H121M27 108H93" stroke="#b9ccc0" stroke-width="2"/>
      <g class="ci-a">
        <path d="M27 48H121V82H27Z" fill="#f3d18f"/>
        <text x="74" y="70" fill="#153f43" font-size="16" text-anchor="middle">Hydrophone</text>
      </g>
      <path class="ci-b" d="M29 70H120" fill="none" stroke="#b35c3f" stroke-width="2" stroke-dasharray="4 4"/>
    </g>
    <g transform="translate(259 31)">
      <path d="M12 0H121Q132 0 132 12V78Q132 90 121 90H32L11 105 14 90Q0 90 0 78V12Q0 0 12 0Z" fill="#e6f5ed"/>
      <g class="ci-a">
        <circle cx="66" cy="30" r="16" fill="#0f7268"/>
        <path d="M59 30 64 35 74 25" fill="none" stroke="white" stroke-width="3" stroke-linecap="round"/>
        <text x="66" y="71" text-anchor="middle" fill="#103f3d" font-size="18">Hydrophone</text>
      </g>
      <g class="ci-b">
        <circle cx="66" cy="30" r="16" fill="#a95539"/>
        <text x="66" y="37" text-anchor="middle" font-size="21" fill="#fff">?</text>
        <text x="66" y="71" text-anchor="middle" fill="#743821" font-size="18">Unknown</text>
      </g>
    </g>`;
}

const scenes = {
  waves: {
    art:waves, title:"From crest to crest", options:["Shorter waves", "Longer waves"],
    notes:[
      "Wavelength is the distance between neighboring crests, marked here by two dots.",
      "The crests are farther apart. The height from trough to crest stays the same."
    ]
  },
  biogeochemistry: {
    art:sample, title:"Match the sampling depth", options:["Surface", "Deeper"],
    notes:[
      "To check a surface chlorophyll forecast, collect water near the surface.",
      "Compare the deeper sample with a chlorophyll forecast for that same depth."
    ]
  },
  "underwater-imagery": {
    art:fish, title:"From a frame to a fish", options:["Locate fish", "Crop one fish"],
    notes:[
      "Each box locates a fish in the camera frame. Its species is still unknown.",
      "A crop isolates one fish for a second model that can help identify the species."
    ]
  },
  "coral-reefs": {
    art:reef, title:"Which pixels are coral?", options:["Reef view", "Coral mask"],
    notes:[
      "Branching and rounded colonies share the reef with bare rock and sand.",
      "Coral cover is the share of valid pixels marked as coral, shown here in gold."
    ]
  },
  bioacoustics: {
    art:audio, title:"Read a spectrogram", options:["Sweeps", "Clicks"],
    notes:[
      "Follow each gold curve from left to right. The sound rises in frequency over time.",
      "A short click spans many frequencies at once, leaving a narrow vertical streak."
    ]
  },
  language: {
    art:evidence, title:"Which sensor recorded the sound?", options:["With source", "Missing source"],
    notes:[
      "The log identifies the sensor as a hydrophone. That record supports the answer.",
      "The log leaves the sensor field blank. A reliable answer flags that gap."
    ]
  }
};

export function mountIllustration(container, slug) {
  if (!Object.hasOwn(scenes, slug)) return;
  const { art, title, options, notes } = scenes[slug];
  container.classList.add("ci-container");
  container.innerHTML = `<figure class="ci-panel">
    <div class="ci-art" aria-hidden="true">
      <svg viewBox="0 0 420 168" xmlns="http://www.w3.org/2000/svg">${art()}</svg>
    </div>
    <figcaption class="ci-info">
      <span class="ci-kicker">Illustration</span>
      <h3 class="ci-title">${title}</h3>
      <p class="ci-note" role="status">${notes[0]}</p>
      <div class="ci-options" role="group" aria-label="${title}">
        ${options.map((name,i)=>`<button type="button" aria-pressed="${!i}">${name}</button>`).join("")}
      </div>
    </figcaption>
  </figure>`;
  const panel = container.querySelector(".ci-panel");
  const controls = panel.querySelectorAll("button");
  controls.forEach((button,index) => button.addEventListener("click", () => {
    if (button.getAttribute("aria-pressed") === "true") return;
    panel.classList.toggle("ci-alt", index === 1);
    controls.forEach((control,i) => control.setAttribute("aria-pressed", index === i));
    panel.querySelector(".ci-note").textContent = notes[index];
  }));
}
