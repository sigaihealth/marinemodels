// The long-form text, sources and original figures remain readable without JavaScript.
(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const stories = [...document.querySelectorAll('article.story')];
  const links = [...document.querySelectorAll('.chapter-links a')];
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const questions = [
    $('cover-question').textContent,
    'Where would you send a survey plane? Slide between two April maps to see how the best right whale habitat shifted.',
    'Black sea bass moved 173 km north. See which fish followed the warming water and which stayed behind.',
    'How far would a lobster have to travel to stay in water at 11.4 °C? Compare three species from the same survey.',
    'Black sea bass thrived as cod stocks fell short. See how each population compares with its target.',
    'How many young salmon make it home to Maine? Watch a school of 550 fish reveal four decades of change.',
    'What happens to the spring bloom when April warms by a degree? Move the thermometer and watch the timing shift.',
    'A storm passed the Pioneer mooring. Replay six days of samples to see what changed below the waves.',
    'How long does the seafloor remember a warm spell? Compare three forecasts as you look further ahead.',
    'Where would you put a wave-power machine? Set your limits and see how much of the Pacific is left.',
    'When can a closed razor clam beach reopen? See how slowly the clams lose their toxin in winter.'
  ];
  let current=0;
  function preview(index) {
    current=(index+stories.length)%stories.length;
    const art=stories[current].querySelector('.story-illustration');
    const img=art.querySelector('img');
    const hero=$('cover-art');
    const src=img.getAttribute('src');
    const next=new Image();

    next.onload=()=>{
      if(next.src!==stories[current].querySelector('.story-illustration img').src) return;
      hero.src=src;
      if (!reduced.matches) hero.animate([{opacity:.3},{opacity:1}],{duration:520,easing:'ease-out'});
    };
    next.src=src;
    $('cover-kind').textContent=art.querySelector('.ai-badge')?'AI illustration':'Photo';
    $('cover-index').textContent=String(current+1).padStart(2,'0');
    document.querySelector('.cover-stripe').style.setProperty('--part',100*(current+1)/stories.length+'%');
    $('cover-question').textContent=questions[current];
    $('cover-link').href=links[current].href;
    $('cover-link').firstElementChild.textContent='Explore '+links[current].lastChild.textContent.toLowerCase();
  }
  $('cover-next').addEventListener('click',()=>preview(current+1));
  $('cover-prev').addEventListener('click',()=>preview(current-1));
  document.querySelector('.cover-carousel').hidden=false;

  // Small drifting organisms are drawn independently of the cover artwork.
  function coverWater() {
    const canvas=$('cover-water');
    const c=canvas.getContext('2d');
    if(!c) return;
    const button=$('cover-motion');
    let paused=reduced.matches, inView=true, last=0, time=0, frame=0;
    const particles=Array.from({length:145},(_,i)=>({
      phase:(i*.61803)%1, y:(i*.13723)%1, size:.65+1.75*(i%9)/9, rate:.009+(i%7)*.002
    }));
    function resize() {
      canvas.width=Math.round(Math.min(2200,canvas.clientWidth*devicePixelRatio));
      canvas.height=Math.round(canvas.width*canvas.clientHeight/Math.max(1,canvas.clientWidth));
      draw();
    }
    function draw() {
      const w=canvas.width,h=canvas.height;
      c.clearRect(0,0,w,h);
      for (const [i,p] of particles.entries()) {
        const x=(p.phase+time*p.rate)%1;
        const depth=p.y+.038*Math.sin(time*.74+i)+.15*Math.sin(x*4.6+.2*time);
        const r=p.size*w/1150;
        const glow=.52+.32*Math.sin(time*1.5+i);
        c.save();
        c.translate(x*w,depth*h);
        c.rotate(.4*Math.cos(time+x*6+i)-.43);
        c.globalAlpha=glow*Math.min(1,(1-x)*18,x*10);
        c.fillStyle=i%3?'#d6f5e4':'#ffbc70';
        c.beginPath();
        c.ellipse(0,0,r*1.48,r*.65,0,0,2*Math.PI);
        c.fill();
        if(i%5===0) {
          c.beginPath();
          c.moveTo(r,0); c.quadraticCurveTo(2*r,-r,3*r,-2*r);
          c.moveTo(r,0); c.quadraticCurveTo(2*r,r,3*r,2*r);
          c.strokeStyle='#ffdeb5'; c.lineWidth=.38*r; c.stroke();
        }
        c.restore();
      }
    }
    function tick(now) {
      frame=requestAnimationFrame(tick);
      if(now-last<41) return;
      time+=Math.min(.1,(now-last)/1000);
      last=now;
      draw();
    }
    function sync() {
      cancelAnimationFrame(frame);
      if(inView&&!paused&&!document.hidden) frame=requestAnimationFrame(tick);
      button.setAttribute('aria-label',paused?'Play animation':'Pause animation');
      button.setAttribute('aria-pressed',String(paused));
    }
    button.hidden=false;
    button.addEventListener('click',()=>{paused=!paused;sync()});
    reduced.addEventListener('change',()=>{paused=reduced.matches;sync()});
    document.addEventListener('visibilitychange',sync);
    if('IntersectionObserver' in window) new IntersectionObserver(([entry])=>{
      inView=entry.isIntersecting; sync();
    }).observe(canvas);
    if('ResizeObserver' in window) new ResizeObserver(resize).observe(canvas);
    else window.addEventListener('resize',resize);
    resize();sync();
  }

  // Give every chapter the same reading controls and preserve the photo credits.
  function evidence(story) {
    const media=story.querySelector('.story-media');
    const photo=media.querySelector('.story-photo');
    const art=media.querySelector('.story-illustration');
    const note=document.createElement('div');
    note.className='media-credit';
    media.after(note);
    const captions=[photo,art].map(figure=>{
      const caption=figure.querySelector('figcaption');
      caption.hidden=true;
      return caption;
    });
    const list=story.querySelector('.story-evidence');
    const panels=[...list.querySelectorAll('.ev')];
    const tabs=document.createElement('div');
    tabs.className='ev-tabs';
    tabs.setAttribute('role','tablist');
    tabs.setAttribute('aria-label','Evidence for '+story.querySelector('h2').textContent);
    const buttons=panels.map((panel,i)=>{
      const button=document.createElement('button');
      button.type='button';
      button.id=story.id+'-tab-'+i;
      button.setAttribute('role','tab');
      button.textContent=['Observations','Model','Hypothesis'][i];
      panel.id=story.id+'-panel-'+i;
      panel.setAttribute('role','tabpanel');
      panel.setAttribute('aria-labelledby',button.id);
      panel.tabIndex=0;
      panel.querySelector('dt').hidden=true;
      button.setAttribute('aria-controls',panel.id);
      button.addEventListener('click',()=>show(i));
      button.addEventListener('keydown',event=>{
        const index={ArrowLeft:(i+2)%3, ArrowRight:(i+1)%3, Home:0, End:2}[event.key];
        if(index===undefined)return;
        event.preventDefault();show(index);buttons[index].focus();
      });
      tabs.append(button);
      return button;
    });
    function show(index) {
      buttons.forEach((button,i)=>{
        button.setAttribute('aria-selected',String(index===i));
        button.tabIndex=index===i?0:-1;
        panels[i].hidden=index!==i;
      });
      const hypothesis=index===2;
      photo.hidden=hypothesis;
      art.hidden=!hypothesis;
      media.querySelector('.story-stat').hidden=hypothesis;
      note.replaceChildren(...[...captions[Number(hypothesis)].childNodes].map(n=>n.cloneNode(true)));
    }
    show(0);
    media.classList.add('live');
    list.before(tabs);
  }

  // Compare equal denominators. Squares illustrate rates, not coordinates or individuals.
  function sightings() {
    const panel=$('whales').querySelector('.story-interactive');
    const states=[
      [24,'Observed','Survey planes found whales in 2.4% of searched patches in 2011–2015, down from 5.0% in 2006–2010.'],
      [33,'Full model','Given water conditions and copepod food, the model expected 3.3%. That accounts for about two-thirds of the observed drop.'],
      [46,'Without bottom temperature','Leave out seafloor temperature and the prediction rises to 4.6%. Most of the modelled decline disappears.']
    ];
    panel.innerHTML=`
      <h3>What explains the drop?</h3>
      <div class="si-options" role="group" aria-label="View for 2011–2015">
        <button type="button">Survey</button><button type="button">Full model</button><button type="button">Omit bottom temperature</button>
      </div>
      <div class="sw-panel">
        <div class="sw-metric"><span>2006–2010 · Survey</span><strong>5.0%</strong></div>
        <div class="sw-grid" aria-hidden="true"></div>
        <div class="sw-metric"><span>2011–2015 · <b></b></span><strong></strong></div>
        <div class="sw-grid" aria-hidden="true"></div>
      </div>
      <div class="sw-key">Each grid represents 1,000 searches. Coloured squares show how often observers saw a whale or the model expected a sighting.</div>
      <p class="si-caption" role="status"></p>`;
    // A 50 × 20 grid with identical, evenly distributed cells for every comparison.
    const grids=[...panel.querySelectorAll('.sw-grid')].map(grid=>{
      const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
      svg.setAttribute('viewBox','0 0 500 130');
      svg.setAttribute('width','500');
      svg.setAttribute('height','130');
      const dots=Array.from({length:50},(_,i)=>{
        const spot=(i*137+24)%1000;
        const node=document.createElementNS(svg.namespaceURI,'rect');
        node.setAttribute('x',spot%50*10);
        node.setAttribute('y',Math.floor(spot/50)*6.5);
        node.setAttribute('width',8);
        node.setAttribute('height',5);
        node.setAttribute('rx',1.5);
        node.style.transitionDelay=(i%12)*17+'ms';
        svg.append(node);
        return node;
      });
      grid.append(svg);
      return dots;
    });
    const options=panel.querySelectorAll('button');
    function change(idx) {
      const [count,label,description]=states[idx];
      options.forEach((b,i)=>b.setAttribute('aria-pressed',String(i===idx)));
      panel.querySelector('.sw-metric b').textContent=label;
      panel.querySelector('.sw-metric:nth-child(3) strong').textContent=(count/10).toFixed(1)+'%';
      grids[1].forEach((node,i)=>node.classList.toggle('empty',i>=count));
      panel.querySelector('.sw-panel').classList.toggle('sw-model',idx!==0);
      panel.querySelector('.si-caption').textContent=description;
    }
    options.forEach((b,i)=>b.addEventListener('click',()=>change(i)));
    change(0);
    panel.hidden=false;
  }

  function habitat() {
    const story=$('right-whale-map');
    const panel=story.querySelector('.story-interactive');
    const maps=story.querySelectorAll('.map-pair img');
    panel.innerHTML=`
      <h3>Where did the habitat shift?</h3>
      <div class="si-options sw-presets" role="group" aria-label="April habitat map">
        <button type="button" data-pct="100">2015</button>
        <button type="button" data-pct="50">Compare</button>
        <button type="button" data-pct="0">2026</button>
      </div>
      <div class="sw-labels"><span>April 2015</span><span>April 2026</span></div>
      <div class="sw-map">
        <div class="sw-map-top"></div>
        <div class="sw-divider" aria-hidden="true"><span>↔</span></div>
        <input type="range" min="0" max="100" value="50" aria-label="Slide between the two habitat maps" aria-describedby="sw-instructions">
      </div>
      <div class="sw-scale"><span>Lower</span><i></i><span>7% or more</span></div>
      <p class="sw-key" id="sw-instructions">Slide across the maps to compare the chance of a sighting on a standard survey. Red dots mark 2015 sightings. Yellow shows the highest chances.</p>
      <p class="si-caption" role="status"></p>`;
    const box=panel.querySelector('.sw-map');
    box.prepend(maps[1].cloneNode());
    box.querySelector('.sw-map-top').append(maps[0].cloneNode());
    const slider=box.querySelector('input');
    const presets=panel.querySelectorAll('.sw-presets button');
    for(const preset of presets) preset.addEventListener('click',()=>{
      slider.value=preset.dataset.pct;
      move();
    });
    function move() {
      const pct=slider.valueAsNumber;
      const split=pct>0&&pct<100;
      for(const preset of presets) {
        const value=Number(preset.dataset.pct);
        preset.setAttribute('aria-pressed',String(value===50?split:value===pct));
      }
      box.style.setProperty('--split',pct+'%');
      box.classList.toggle('single',!split);
      panel.querySelector('.sw-labels').lastElementChild.style.visibility=pct===100?'hidden':'visible';
      panel.querySelector('.sw-labels').firstElementChild.style.visibility=pct===0?'hidden':'visible';
      slider.setAttribute('aria-valuetext',pct+' percent April 2015, '+(100-pct)+' percent April 2026');
      const caption=panel.querySelector('.si-caption');
      const text=pct>65?'April 2015 highlighted Cape Cod Bay, the Great South Channel and waters south of Nantucket.':
        pct<35?'In April 2026, the model favoured waters south of Rhode Island and Martha’s Vineyard, followed by Cape Cod Bay.':
        'Reveal the 2026 map. Look for the bright band south of Rhode Island and Martha’s Vineyard.';
      if(caption.textContent!==text)caption.textContent=text;
    }
    slider.addEventListener('input',move);
    panel.addEventListener('focusin',()=>box.classList.add('used'));
    panel.addEventListener('pointerdown',()=>box.classList.add('used'));
    move();panel.hidden=false;
  }

  function chapters() {
    const strip=document.querySelector('.chapter-links');
    const progress=$('reading-progress');
    let active=-1, pending=false;
    function update() {
      pending=false;
      const rects=stories.map(story=>story.getBoundingClientRect());
      const selected=rects.findIndex(r=>r.bottom>Math.min(225,innerHeight*.3));
      const index=selected<0?stories.length-1:selected;
      if(index!==active) {
        active=index;
        links.forEach((a,i)=>{
          if(i===active)a.setAttribute('aria-current','location');
          else a.removeAttribute('aria-current');
        });
        const target=links[active];
        strip.scrollTo({left:target.offsetLeft-strip.offsetLeft-(strip.clientWidth-target.clientWidth)/2,
          behavior:reduced.matches?'instant':'smooth'});
      }
      progress.style.transform='scaleX('+Math.max(0,Math.min(1,(65-rects[0].top)/(rects.at(-1).bottom-rects[0].top)))+')';
    }
    function queue(){if(!pending){pending=true;requestAnimationFrame(update)}}
    window.addEventListener('scroll',queue,{passive:true});
    window.addEventListener('resize',queue);
    window.addEventListener('load',queue);
    if('IntersectionObserver' in window) {
      const observer=new IntersectionObserver(entries=>{
        for(const e of entries)if(e.isIntersecting){
          e.target.classList.add('is-in-view');
          observer.unobserve(e.target);
        }
      });
      stories.forEach(story=>observer.observe(story));
    }else stories.forEach(story=>story.classList.add('is-in-view'));
    update();
  }

  stories.forEach(evidence);
  sightings();
  habitat();
  chapters();
  coverWater();
})();
