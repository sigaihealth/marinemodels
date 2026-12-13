// Canvas coordinates follow the original 1400 × 539 coastal illustration.
// Path lengths, particle density and animation time are illustrative.
(() => {
  'use strict';
  const root = document.getElementById('sig-ocean-section');
  const find = id => root.querySelector('#wm-' + id);
  const processes = JSON.parse(find('pathways').textContent);
  const canvas = find('canvas');
  const c = canvas.getContext('2d');
  const W = 1400, H = 539, TAU = Math.PI * 2;
  const {sin, cos, PI} = Math;
  const menu = find('process'), motion = find('motion'), tour = find('tour');
  const progress = root.querySelector('.wm-progress');
  const preference = matchMedia('(prefers-reduced-motion: reduce)');
  let paused = preference.matches, visible = true, guided = false;
  let t = 0, leg = 0, last = 0, frame = 0, active = 'overview';
  const secondsPerStop = 10;
  const clamp = v => Math.min(1, Math.max(0,v));

  // Stable sampling keeps every organism in place when a visitor pauses or resizes.
  let seed = 576;
  function rand() {
    seed = (1664525 * seed + 1013904223) >>> 0;
    return seed / 4294967296;
  }
  const water = new Path2D('M0 94 Q150 87 290 96 T570 93 T900 95 T1400 96 L1400 413 Q1190 450 1080 451 Q920 465 730 411 L480 365 L310 343 Q90 325 0 273Z');
  const grains = Array.from({length: 470}, (_,i) => ({
    phase: rand(), offset: rand() * TAU, x: i % 2 ? rand() * W : 842 + rand() * 370,
    rate: .018 + rand() * .051, radius: .52 + rand() ** 3 * 1.8,
  }));
  const streaks = Array.from({length: 84}, () => ({
    phase: rand(), lane: rand(), rate: .034 + rand() * .062, length: 22 + rand() * 106
  }));
  const cells = Array.from({length: 42}, () => ({
    x: rand(), y: rand(), radius: rand() * 7 + 3, phase: rand() * TAU
  }));
  function disc(x,y,r,color) {
    c.beginPath(); c.arc(x,y,r,0,TAU); c.fillStyle=color; c.fill();
  }
  function stroke(color,width) {
    c.strokeStyle=color; c.lineWidth=width; c.stroke();
  }

  function sunlight() {
    c.save();
    c.globalCompositeOperation='screen';
    for (let i=0;i<14;i++) {
      const x=131 + i*72 + 32*sin(i*6.78 + .32*t);
      const w=13 + 34*(.5 + .5*sin(3*i));
      const spread=82 + 39*sin(.41*t + i);
      const light=c.createLinearGradient(x,95,x-100,355);
      light.addColorStop(0,'#baffee38');
      light.addColorStop(1,'#94f9ff00');
      c.fillStyle=light;
      c.globalAlpha=(.54+.34*sin(t*.67 + i))*(active==='plankton'?1.5:.82);
      c.beginPath(); c.moveTo(x,89); c.lineTo(x+w,89);
      c.lineTo(x+w-spread,366); c.lineTo(x-1.65*spread,366); c.fill();
    }
    c.restore();
    for (let i=0;i<55;i++) {
      const x=(i*172.6+t*(12+i%7))%1450-50;
      const y=95+4*sin(x*.036-t*1.2)+3*sin(x*.123+t*1.13)+(i%4);
      c.beginPath(); c.moveTo(x,y); c.quadraticCurveTo(x+10,y-3,x+29,y+sin(i+t)*3);
      stroke('rgba(221,255,246,'+(.28+.23*cos(i+t*1.14))+')',.8+i%3*.48);
    }
  }

  // Horizontal ribbons advect particles along a gently curving shelf current.
  function currentY(x,lane) {
    return 196+lane*106+54*sin(x*.0038-.82)+9*sin(lane*5+x*.012+t*.4)+11*sin(t*.41+x*.006);
  }
  function currents() {
    const focus=active==='transport';
    const count=focus?streaks.length:36;
    c.save(); c.lineCap='round';
    for (let i=0;i<count;i++) {
      const a=streaks[i], x=(a.phase+t*a.rate)%1*1580-55;
      const len=a.length*(focus?1.55:.92);
      const y=currentY(x,a.lane);
      const ink=c.createLinearGradient(x-len,0,x,0);
      ink.addColorStop(0,'#70fbff00');
      ink.addColorStop(1,focus&&i%4===0?'#ffe7a0':'#9cf6fa');
      c.globalAlpha=(focus ? .7 : .34)*(.77+.22*cos(t+i));
      c.beginPath();
      for (let j=0;j<=8;j++) {
        const u=x-len*(1-j/8);
        c.lineTo(u,currentY(u,a.lane));
      }
      stroke(ink,focus?2.1:1.3);
      disc(x,y,focus?2.9:1.85,'#e0ffff');
    }
    c.restore();
  }

  function mooring() {
    // The instrument stays at a fixed station as different particles move past.
    c.save();
    const bob=4*sin(t*1.6);
    c.translate(864,95+bob);
    c.beginPath();
    c.moveTo(0,0); c.quadraticCurveTo(29,200,0,332-bob);
    stroke('#0a364b',3.8); stroke('#c1e4df',1.4);
    c.fillStyle='#1b4150'; c.fillRect(-19,325-bob,38,9);
    c.fillStyle='#fab949'; c.fillRect(-21,-9,42,11);
    c.fillRect(-3,-44,6,36); c.fillRect(-12,-36,24,4);
    disc(0,-46,5,'#fff0b6');
    c.fillStyle='#082d46'; c.fillRect(-16,1,32,5);
    const y=139-bob;
    c.fillRect(4,y-16,19,32);
    c.fillStyle='#ffbf48'; c.fillRect(6,y-13,15,26);
    disc(13,y,6,'#123750');
    const pulse=(t*.8)%1;
    c.beginPath(); c.arc(13,y,12+24*pulse,0,TAU);
    c.globalAlpha=1-pulse;
    stroke('#fff3ad',2);
    c.restore();
  }

  function snow() {
    const focus=active==='export';
    c.save();
    for (const [i,a] of grains.entries()) {
      const v=(a.phase + t*a.rate)%1;
      const y=98+v*370, x=a.x+22*sin(4*v+a.offset)+9*cos(t*.6+a.offset);
      const highlighted=focus && x>805 && x<1200;
      const r=a.radius*(highlighted?1.6:1);
      c.globalAlpha=(highlighted ? .98 : .54)*(.8+.19*sin(3*t+a.offset))*clamp(v*20);
      if (highlighted&&i%4===0) {
        c.beginPath(); c.moveTo(x-2,y-16); c.lineTo(x,y);
        stroke('#ffedb067',r);
      }
      if (r>1.7) disc(x,y,r*2.7,'#b0ffff28');
      disc(x,y,r,highlighted?'#fff4bc':'#e6fcff');
    }
    c.restore();
  }

  function plankton() {
    const focus=active==='plankton';
    c.save();
    for(const [i,a] of cells.entries()) {
      const v=(a.x+t*.021)%1;
      const x=70+v*514, y=128+93*a.y+14*cos(t*.8+a.phase)+9*sin(v*9);
      const r=a.radius*(focus?1.5:.62);
      c.save(); c.translate(x,y); c.rotate(t*.22+a.phase);
      c.globalAlpha=clamp(8*v)*clamp(8*(1-v))*(focus ? .9 : .63);
      if(i%3===0) {
        c.beginPath(); c.ellipse(0,0,r*1.6,r*.38,0,0,TAU);
        c.fillStyle='#abd6768a'; c.fill(); stroke('#e3ffb2',1.2);
        c.beginPath(); c.moveTo(-r,0); c.lineTo(r,0); stroke('#8f6a2b',1.6);
      } else {
        disc(0,0,r,'#bddc5363');
        stroke('#f4ffbe',1);
        if (r>5) {
          c.beginPath();
          for (let j=0;j<12;j++) {
            const angle=j*PI/6;
            c.moveTo(.35*r*cos(angle),.35*r*sin(angle));
            c.lineTo(r*cos(angle),r*sin(angle));
          }
          stroke('#f7ffd092',1);
        }
        disc(0,0,.32*r,'#ffd974');
      }
      c.restore();
    }
    c.restore();
  }

  function turbulence() {
    c.save(); c.lineCap='round';
    // Eddies form at the surface and extend into the upper layer.
    for(let i=0;i<53;i++) {
      const side=i%2===0?1:-1;
      const turn=(i*.371+t*.46)%1;
      const a=turn*TAU*1.22;
      c.beginPath();
      for(let j=0;j<11;j++) {
        const theta=a+j*.082;
        const radius=1-.54*turn;
        const x=(side>0?795:624)+side*(69+i%7*6)*radius*sin(theta);
        const y=162+turn*30-(63+i%8*4)*radius*cos(theta);
        c.lineTo(x,y);
      }
      c.globalAlpha=.85*sin(PI*turn);
      stroke(i%4===0?'#fff1a9':'#acf7ff',1.7);
    }
    c.restore();
  }
  function wind() {
    c.save();
    const cloud=c.createLinearGradient(0,0,0,112);
    cloud.addColorStop(0,'#06253fcc'); cloud.addColorStop(1,'#354d5c42');
    c.fillStyle=cloud; c.fillRect(0,0,W,109);
    c.lineCap='round';
    for (let i=0;i<110;i++) {
      const y=(i*7.28+t*129)%100;
      const x=(i*85.41+t*91)%1420;
      c.beginPath(); c.moveTo(x,y-12); c.lineTo(x+8,y);
      stroke('#d9f6ff8c',1.4);
    }
    for (let i=0;i<13;i++) {
      const x=(i*108+t*189)%1610-180, y=19+61*(i*.317%1);
      c.beginPath(); c.moveTo(x,y); c.quadraticCurveTo(x+90,y-13,x+147,y+5);
      stroke('#ecfffe99',1.8);
    }
    c.restore();
  }

  function whalesAndFish() {
    c.save();
    // The return pass sits further away. Turns happen beyond the illustration.
    const pass = (t+24.7)/50, right = Math.floor(pass)%2===0;
    const travel=pass%1, x=right ? -165+travel*1730 : 1565-travel*1730;
    const y=217+22*cos(x*.008)+13*sin(.45*t)+27*clamp(1-x/560)+(right?0:46);
    c.translate(x,y);
    if(!right) c.scale(-1,1);
    c.rotate(.07*cos(t*.45)-.09*sin(.008*x)*(right?1:-1));
    c.globalAlpha=(right ? .98 : .74)*(active==='overview'?1:.54);
    drawHumpback(c,t,right?274:207);
    c.restore();

    c.save();
    for(let i=0;i<22;i++) {
      const phase=i*.762*TAU;
      const x=(t*52+840+164*cos(phase)+49*sin(phase*2+t*.8))%1730-160;
      const y=264+18*sin(phase*3)+26*cos(t*.46+x*.008)+15*cos(phase);
      c.save(); c.translate(x,y); c.rotate(.14*cos(x*.008+t*.46));
      const size=(.43+.3*(i%6)/5)*(active==='plankton'?1.28:1);
      c.scale(size,size);
      const flick=sin(t*8+phase)*4;
      c.globalAlpha=.72;
      c.beginPath(); c.moveTo(-12,0); c.lineTo(-21,flick-5); c.lineTo(-18,flick);
      c.lineTo(-21,flick+5); c.closePath(); c.fillStyle='#9dbeca'; c.fill();
      c.beginPath(); c.moveTo(-14,0); c.quadraticCurveTo(6,-10,15,0);
      c.quadraticCurveTo(5,8,-14,0);
      c.fillStyle='#b3d7e4'; c.fill(); stroke('#154a60',1.1);
      c.beginPath(); c.moveTo(-12,-1); c.quadraticCurveTo(3,-5,12,-1);
      stroke('#185572',2.2); disc(9,-1,1.3,'#0d3447');
      c.restore();
    }
    c.restore();
  }

  // A survey camera and two overlapping light cones skim the slope.
  function transect() {
    c.save();
    const x=978+132*sin(t*.38), y=312+6*sin(t*1.6);
    c.translate(x,y); c.rotate(.05*sin(t*.87));
    for(const dx of [-14,16]) {
      const beam=c.createLinearGradient(dx,0,90+dx,139);
      beam.addColorStop(0,'#fffbcebd'); beam.addColorStop(1,'#abf9ff09');
      c.fillStyle=beam;
      c.beginPath(); c.moveTo(dx,9); c.lineTo(dx+26,148);
      c.lineTo(dx+169,119); c.closePath(); c.fill();
      disc(dx,10,4,'#fffee3');
    }
    c.fillStyle='#0a2730'; c.fillRect(-28,-9,56,18);
    c.fillStyle='#eeb850'; c.fillRect(-32,-12,64,8);
    c.fillStyle='#0b2f40'; c.fillRect(-19,-17,34,6);
    for (const i of [-19,15]) {
      disc(i,0,9,'#8ba6b0'); disc(i,0,6,'#142d43');
    }
    disc(32,3,9,'#162b35'); disc(34,3,6,'#61bec7'); disc(36,1,2,'#defaff');
    c.restore();
  }

  function draw() {
    if(!c) return;
    c.setTransform(canvas.width/W,0,0,canvas.height/H,0,0);
    c.clearRect(0,0,W,H);
    if(active==='mixing') wind();
    c.save();
    c.clip(water);
    sunlight();
    currents();
    whalesAndFish();
    if(active==='mixing') turbulence();
    plankton();
    if(active==='benthos') transect();
    snow();
    c.restore();
    if(active==='transport') mooring();
  }

  function choose(id, remember=false) {
    const p=processes.find(item=>item.id===id) || processes[0];
    menu.value=active=root.dataset.active=p.id;
    for(const key of ['layer','explain','test','line']) find(key).textContent=p[key];
    find('count').textContent=p.id==='overview' ? '' : '0'+processes.indexOf(p)+' / 05';
    find('name').textContent=p.title;
    find('source').textContent=p.credit;
    find('source').href=p.source;
    find('chain').replaceChildren(...p.chain.map(value=>{
      const li=document.createElement('li');
      li.textContent=value;
      return li;
    }));
    for(const b of root.querySelectorAll('[data-process]')) {
      b.setAttribute('aria-pressed', String(p.id===b.dataset.process));
    }
    draw();
    if(remember&&typeof window.openai?.setWidgetState==='function') {
      window.openai.setWidgetState({modelContent:{process:menu.value}, privateContent:null})?.catch(()=>{});
    }
  }

  function buttons() {
    motion.setAttribute('aria-pressed',String(paused));
    motion.querySelector('span').textContent=paused?'Play motion':'Pause motion';
    tour.setAttribute('aria-pressed',String(guided));
    tour.querySelector('span').textContent=guided?'End tour':'Take the tour';
    if(!guided) progress.style.transform='scaleX(0)';
  }
  function select(id) {
    guided=false;
    buttons();
    choose(id,true);
  }

  // A single clock drives the illustration and the optional five-stop tour.
  // Resume at the same instant after the page or scene goes out of view.
  function tick(now) {
    frame=requestAnimationFrame(tick);
    if(now-last < 1000/32) return;
    const elapsed=last ? Math.min(.1,(now-last)/1000) : 0;
    last=now;
    t+=elapsed;
    if(guided) {
      leg+=elapsed;
      if(leg>=secondsPerStop) {
        leg=0;
        if(menu.selectedIndex===processes.length-1) {
          guided=false;
          buttons();
        } else choose(processes[menu.selectedIndex+1].id);
      }
      if(guided) progress.style.transform='scaleX('+leg/secondsPerStop+')';
    }
    draw();
  }
  function sync() {
    cancelAnimationFrame(frame);
    last=0;
    if(c && !paused && visible && !document.hidden) frame=requestAnimationFrame(tick);
    buttons();
  }
  function resize() {
    const width=Math.round(Math.min(2240, canvas.clientWidth * Math.min(2,devicePixelRatio)));
    if(width>0 && canvas.width!==width) {
      canvas.width=width;
      canvas.height=Math.round(width*H/W);
    }
    draw();
  }
  motion.addEventListener('click',()=>{paused=!paused;sync()});
  tour.addEventListener('click',()=>{
    guided=!guided;
    if(guided) {
      leg=0;
      paused=false;
      choose(processes[1].id);
    }
    sync();
  });
  for(const [id,step] of [['back',-1],['next',1]]) {
    find(id).addEventListener('click',()=>select(processes[(menu.selectedIndex+step+processes.length)%processes.length].id));
  }
  menu.addEventListener('change',()=>select(menu.value));
  root.querySelectorAll('[data-process]').forEach(b=>b.addEventListener('click',()=>{
    select(b.dataset.process===active?'overview':b.dataset.process);
  }));
  window.addEventListener('openai:set_globals',e=>{
    const saved=e.detail?.globals?.widgetState?.modelContent?.process;
    if(saved && !guided) choose(saved);
  });
  document.addEventListener('visibilitychange',sync);
  preference.addEventListener('change',()=>{paused=preference.matches;sync()});
  if ('ResizeObserver' in window) new ResizeObserver(resize).observe(canvas);
  else window.addEventListener('resize',resize);
  if('IntersectionObserver' in window) {
    new IntersectionObserver(([entry])=>{
      visible=entry.isIntersecting;
      sync();
    }).observe(canvas);
  }
  choose(window.openai?.widgetState?.modelContent?.process || 'overview');
  root.classList.add('wm-ready');
  if(!c) motion.hidden=tour.hidden=true;
  resize();
  sync();

  function drawHumpback(ctx, t, length) {
    // Side elevation with a slight bank, in thousandths of the nose-to-fluke length.
    const c = ctx;
    const beat = t * 1.27;
    const hip = 14 * Math.sin(beat + .92);
    const stock = 62 * Math.sin(beat);
    const pitch = -.28 * Math.sin(beat - .82);
    const paths = drawHumpback.paths || (drawHumpback.paths = new Map());
    function paint(path, fill, stroke, width = 1) {
      if (typeof path === 'string') {
        if (!paths.has(path)) paths.set(path, new Path2D(path));
        path = paths.get(path);
      }
      if (fill) { c.fillStyle = fill; c.fill(path); }
      if (stroke) { c.strokeStyle = stroke; c.lineWidth = width; c.stroke(path); }
    }
    function wash(x, y, u, v, ...stops) {
      const g = c.createLinearGradient(x, y, u, v);
      for (let i = 0; i < stops.length; i++) g.addColorStop(i / (stops.length - 1), stops[i]);
      return g;
    }
    function fleck(x, y, r, color) {
      c.beginPath();
      c.ellipse(x, y, r, r * .68, -.1, 0, 2 * Math.PI);
      c.fillStyle = color;
      c.fill();
    }
    c.save();
    c.scale(length / 1000, length / 1000);
    c.lineJoin = 'round';
    c.lineCap = 'round';

    // The far flipper is foreshortened in the water behind the animal.
    c.save();
    c.translate(211, 47);
    c.rotate(.09 * Math.cos(beat * .56 + .7));
    paint('M-37 0 Q-24 60 -46 95 C-58 115 -81 131 -99 156 Q-103 164 -93 161 C-43 147 -14 122 2 96 Q12 92 13 80 Q25 75 23 63 Q33 56 30 46 Q37 39 33 32 L27 0Z',
      wash(5, 28, -35, 150, '#0a253d', '#204b65', '#598495'), '#183e54', 2);
    paint('M18 55 Q-7 128 -92 157 Q-33 127 -14 98 Q4 72 18 55Z', '#92b9c27a');
    c.restore();

    // The two flukes follow the motion of the peduncle with a delay.
    c.save();
    c.translate(-348, stock);
    c.rotate(pitch);
    c.scale(1, .83 + .1 * Math.cos(beat - .45));
    paint('M10 -8 C-13 -51 -56 -84 -124 -84 Q-132 -83 -123 -79 Q-84 -58 -79 -34 L-75 -33 Q-74 -24 -68 -22 Q-67 -11 -57 -4 L-53 5Z',
      wash(-71, -85, -60, 0, '#94b8c5', '#456779', '#19374c', '#0e293e'), '#17364c', 2);
    paint('M0 -21 Q-38 -77 -124 -83 Q-51 -72 -20 -30Z', '#bbe6e48a');
    paint('M14 -13 Q-18 -20 -52 -4 L-46 2 Q-62 2 -70 12 L-76 14 Q-79 21 -90 23 Q-97 31 -108 32 Q-118 41 -148 46 Q-157 49 -145 52 C-91 63 -34 55 -7 31 Q9 20 19 8Z',
      wash(-58, -8, -50, 57, '#122e42', '#1d4259', '#426779', '#819fa9'), '#143349', 2.3);
    paint('M-139 50 Q-45 55 4 7 Q-16 52 -139 50Z', '#b6d2d356');
    paint('M-25 8 Q-74 33 -138 47 M-68 36 L-95 41 M-94 -66 Q-66 -55 -41 -33', null, '#a7d6d362', 2.4);
    c.restore();

    // Smoothly blend the oscillating tail stock into the rigid rib cage.
    const back = new Path2D();
    back.moveTo(-395, stock - 2);
    back.bezierCurveTo(-327, stock - 14, -253, hip - 20, -191, hip - 45);
    back.bezierCurveTo(-171, hip - 52, -173, hip - 70, -185, hip - 84);
    back.bezierCurveTo(-166, hip - 87, -154, hip - 79, -137, hip - 72);
    back.bezierCurveTo(-114, hip - 64, -99, -70, -75, -74);
    back.bezierCurveTo(24, -95, 133, -102, 213, -86);
    back.bezierCurveTo(241, -82, 254, -83, 267, -87);
    back.quadraticCurveTo(279, -90, 294, -83);
    back.bezierCurveTo(325, -71, 350, -68, 382, -64);
    back.bezierCurveTo(426, -60, 463, -52, 487, -39);
    back.quadraticCurveTo(502, -32, 493, -24);
    back.quadraticCurveTo(503, -21, 498, -10);
    back.bezierCurveTo(489, 8, 475, 18, 449, 28);
    back.bezierCurveTo(362, 65, 258, 94, 129, 90);
    back.bezierCurveTo(26, 89, -30, 66, -99, 50);
    back.bezierCurveTo(-157, 36, -183, hip + 30, -235, hip + 23);
    back.bezierCurveTo(-275, hip + 18, -321, stock + 12, -395, stock - 2);
    back.closePath();
    paint(back, wash(141, -95, 154, 92, '#8cabb5', '#385568', '#172f42', '#10283c', '#1f4055', '#708e9a'));
    c.save();
    c.clip(back);
    const ridge = new Path2D();
    ridge.moveTo(-378, stock + 1);
    ridge.bezierCurveTo(-321, stock - 3, -225, hip - 24, -149, hip - 47);
    ridge.bezierCurveTo(-18, -83, 102, -102, 284, -73);
    ridge.lineTo(337, -92);
    ridge.lineTo(-384, -134);
    ridge.closePath();
    paint(ridge, wash(-380, 0, 310, -40, '#a3c6ca00', '#a3c6ca96', '#b6dce130', '#c5f1ee80', '#c5f1ee00'));
    const keel = new Path2D();
    keel.moveTo(-368, stock + 4);
    keel.bezierCurveTo(-269, stock * .5 + 13, -151, 12 + hip, 29, 40);
    keel.bezierCurveTo(-168, hip + 31, -233, hip + 47, -356, stock + 18);
    paint(keel, wash(-386, 0, -31, 0, '#7199a600', '#7199a64f', '#7199a628'));

    // Cool refracted light, broken along the curved back.
    paint('M-123 -58 Q3 -95 96 -86 Q42 -84 11 -72 Q47 -77 87 -77 C21 -70 -12 -46 -95 -44 L-40 -60Z M103 -92 C182 -90 180 -71 278 -79 Q222 -67 190 -71 L214 -64 Q148 -81 132 -75 L104 -67 L126 -81Z M288 -81 Q353 -65 447 -60 L459 -46 Q405 -53 377 -48 L395 -55 Q336 -57 288 -81Z', '#a1d6de3b');
    paint('M-84 -64 Q-13 -84 65 -88 M97 -86 Q154 -95 210 -82 M226 -78 L259 -79 M293 -76 Q312 -67 354 -63 M387 -58 L420 -53', null, '#bcdfdd9e', 3);
    paint('M-118 -22 Q-13 -36 54 -58 M-53 -14 Q18 -31 69 -32 M-12 8 L19 4 M49 -15 L89 -21 M-130 -5 L-66 -16 M207 -44 L246 -56 M219 -38 L236 -45 M317 -39 L363 -47', null, '#89b4bf35', 2.5);

    // Pleated throat, with the jaw line turning up towards the rostrum.
    paint('M-120 60 C11 69 95 63 185 47 Q229 38 267 15 C311 -11 405 14 502 -25 L513 100 L-140 108Z',
      wash(296, 8, 315, 99, '#4c6d7b', '#bdd2d1', '#9bb9bd', '#457086'));
    paint('M-96 52 C52 63 110 66 179 45 Q150 61 127 66 L149 69 Q104 78 78 68 L90 77 Q-19 74 -60 41Z M269 14 C328 0 398 6 444 -8 Q394 13 324 16 L339 19 L266 25Z', '#25465ca6');
    for (let i = 0; i < 9; i++) {
      c.beginPath();
      c.moveTo(494 - i * 1.3, -18 + i * 4.8);
      c.bezierCurveTo(416, 12 + i * 6, 303, -1 + i * 12, 191 - i * 11, 54 + i * 6);
      c.strokeStyle = '#355468ac';
      c.lineWidth = 2.3;
      c.stroke();
    }
    paint('M259 20 C275 -10 399 16 498 -26', null, '#0b2032', 5.4);
    paint('M295 1 C350 -5 407 7 488 -23', null, '#94b7bb', 2);
    paint('M269 17 Q295 10 303 14 M453 -4 L467 -8 M436 16 L455 9', null, '#d2ded3', 3);
    c.restore();

    // Low brow, a small dark eye, and tubercles on the mandible and rostrum.
    paint('M220 -3 Q231 -15 264 -6 Q247 -6 239 3 Q233 6 220 -3Z', '#0d2232');
    paint('M225 -8 Q234 -14 249 -10 M231 3 Q237 7 246 0', null, '#7294a1', 2.4);
    fleck(238, -4, 5.6, '#041422');
    fleck(240, -5, 1.8, '#fff5d8');
    for (let i = 0; i < 25; i++) {
      const row = i % 3;
      const x = 481 - Math.floor(i / 3) * 16 - row * 5;
      const y = -42 - (481 - x) * .16 + row * 11 + Math.sin(i * 2.6) * 3;
      const r = 2.9 + Math.sin(i * 7);
      fleck(x, y + 1, r + 1, '#122b41');
      fleck(x - .5, y - 1, r, row ? '#75969d' : '#b6cfd0');
    }
    for (let i = 0; i < 20; i++) {
      const x = 492 - 38 * Math.abs(Math.sin(i * 4.6));
      const y = -14 + (492 - x) * .55 + 8 * Math.sin(i * 2.8);
      fleck(x, y, 1.5 + (i % 3), i % 2 ? '#cad5c3' : '#526d77');
    }

    // Near pectoral, with scalloped leading edge and pale distal markings.
    c.save();
    c.translate(174, 19);
    c.rotate(.095 * Math.sin(beat * .56 + .4));
    paint('M-54 2 Q-83 52 -162 89 Q-57 74 15 23Z', '#091f317a');
    paint('M-58 3 C-83 70 -155 84 -195 141 Q-212 161 -247 177 Q-272 192 -234 189 C-210 187 -180 176 -167 164 Q-149 166 -134 151 Q-116 151 -103 137 Q-86 139 -69 116 Q-54 117 -43 94 Q-25 96 -18 75 Q-1 72 0 58 Q16 55 16 36 Q29 23 17 4 Q2 -17 -29 -9Z',
      wash(-125, 86, -79, 151, '#122c41', '#33576b', '#87aab5', '#dae5da'), '#15354c', 2.6);
    paint('M11 32 C-18 91 -80 121 -132 144 Q-199 180 -251 185 Q-213 191 -168 160 L-153 160 L-134 148 Q-115 149 -104 134 Q-84 135 -71 113 Q-55 116 -46 91 Q-27 93 -20 72 Q-3 69 -2 56Z', '#c0d6d5');
    paint('M-206 165 Q-156 116 -107 101 Q-171 139 -206 165 M-94 101 Q-47 57 -34 59 Q-68 92 -94 101', '#809faa9e');
    paint('M-49 2 Q-17 -16 10 5 M-31 44 L-55 65 M-79 87 L-99 101 M-167 134 L-198 158', null, '#7094a27f', 3.4);
    for (let i = 0; i < 16; i++) {
      const x = 3 - i * 13;
      fleck(x, 51 - .96 * x - .0019 * x * x + Math.sin(i * 4) * 5, i % 3 + 1.8, '#274c65b3');
    }
    c.restore();
    c.restore();
  }
})();
