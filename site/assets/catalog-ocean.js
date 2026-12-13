// An illustrative water column. The task links stay in HTML, independent of the animation.
(() => {
  'use strict';
  const scene = document.querySelector('.catalog-scene');
  const canvas = scene.querySelector('canvas');
  const ctx = canvas.getContext('2d');
  if (!ctx) return;
  const motion = scene.querySelector('#ocean-motion');
  const preference = matchMedia('(prefers-reduced-motion: reduce)');
  const {sin, cos, PI, pow} = Math;
  const tau = 2 * PI;
  const W = 760, H = 490;
  let paused = preference.matches, visible = false, frame = 0, last = 0, time = 0;
  let seed = 73;
  const random = () => (seed = seed * 16807 % 2147483647) / 2147483647;
  const dust = Array.from({length: 540}, () => [random()*W, random()*H, random(), random()*tau]);
  const fish = Array.from({length: 35}, () => [random()*180, random()*58, random()]);
  const cells = Array.from({length: 33}, () => [random()*210-105, random()*110-55, random(), random()*tau]);
  const colors = ['#36cbd0','#99fff2','#e4ffeb','#ffdc89'];
  const active = {x:0, y:0, tx:0, ty:0};
  const dots = new Path2D();
  for (let x=4; x<W; x+=28) for (let y=9; y<H; y+=28) dots.rect(x,y,1.1,1.1);

  function line(color, width = 1) {
    ctx.strokeStyle = color;
    ctx.lineWidth = width;
    ctx.stroke();
  }
  function ellipse(x, y, rx, ry, color) {
    ctx.beginPath();
    ctx.ellipse(x,y,rx,ry,0,0,tau);
    ctx.fillStyle = color;
    ctx.fill();
  }
  function glow(x,y,r,color) {
    const g = ctx.createRadialGradient(x,y,0,x,y,r);
    g.addColorStop(0,color);
    g.addColorStop(1,'rgba(0,60,70,0)');
    ctx.fillStyle = g;
    ctx.fillRect(x-r,y-r,r*2,r*2);
  }
  function depth(t) {
    ctx.fillStyle = '#78bfb95c';
    ctx.fill(dots);
    glow(425,195,360,'#008b9a9e');
    glow(606,248,190,'#009ca0a6');
    ctx.save();
    ctx.globalCompositeOperation='lighter';
    const rays=ctx.createLinearGradient(0,153,0,435);
    rays.addColorStop(0,'#55e9e927'); rays.addColorStop(1,'#339ea000');
    ctx.fillStyle=rays;
    for(let i=0;i<25;i++) {
      const x=157+i*21+sin(t*.2+i)*8;
      const w=2+20*pow(sin(i*71),6);
      ctx.globalAlpha=.17+.52*pow(cos(i+t*.35),2);
      ctx.beginPath();
      ctx.moveTo(x,158);
      ctx.lineTo(x+w,158);
      ctx.lineTo(x-94+w*1.7,435);
      ctx.lineTo(x-104,435);
      ctx.fill();
    }
    for(const [x,y,z,phase] of dust) {
      const a = (x+t*(4+z*5))%W, b = y+sin(t*.65+phase)*5;
      ctx.globalAlpha = (.14+.7*z)*Math.min(1,b/220);
      const r = .45+z*z;
      ctx.fillStyle = colors[Math.floor(phase*.56)];
      ctx.fillRect(a,b,r,r);
    }
    ctx.restore();
  }

  // A moving mesh of intersecting swell trains. Back rows are compressed in perspective.
  const rows=82, cols=181;
  const heights = new Float32Array(rows*cols);
  function sea(t) {
    const step = W/(cols-1);
    ctx.save();
    const veil = ctx.createLinearGradient(0,110,0,320);
    veil.addColorStop(0,'#002233');
    veil.addColorStop(.55,'#00283b94');
    veil.addColorStop(1,'#00283b00');
    ctx.fillStyle=veil;
    for(let j=0;j<rows;j++){
      const v=j/(rows-1);
      const d=v*v*.65+v*.35;
      const skew=d*94+active.x*(d-.5)*12;
      const start=j*cols;
      for(let i=0;i<cols;i++){
        const x=i*step;
        const phase=(x+skew)*.014-t*.72;
        const swell=sin(phase+.5*cos(d*5-t*.5));
        const ridge=sin((x-skew)*.023+t*.53+sin(d*8+.008*x));
        const ripples=sin(d*39+x*.04+t*.78)*cos(x*.033+t*.8+d*9);
        const crest=38*pow(.5+.5*swell,2)+17*ridge+4*ripples;
        const slope=sin(x*.009+1.28+d*1.4)*20;
        heights[start+i]=143+112*d+slope-crest+active.y*9*(1-d);
      }
      // A few translucent layers give the surface depth without filling every mesh row.
      if(j%4) continue;
      ctx.beginPath();
      for(let i=0;i<cols;i++)ctx.lineTo(i*step,heights[start+i]);
      ctx.lineTo(W,350);ctx.lineTo(0,350);ctx.closePath();
      ctx.globalAlpha=.26*(1-v);
      ctx.fill();
    }
    ctx.globalCompositeOperation='lighter';
    for(let j=0;j<rows;j++){
      const start=j*cols, v=j/(rows-1);
      ctx.beginPath();
      for(let i=0;i<cols;i++)ctx.lineTo(i*step,heights[start+i]);
      ctx.globalAlpha=.11+.22*v;
      line(j%6===0?'#80ffe4':'#2bcada',j%6===0?1.25:.68);
      // Broken bright lines trace the swells, with a glancing highlight on each crest.
      const a=heights[start+9];
      for(let k=0;k<9;k++){
        const i0=Math.floor((t*(5+2*sin(j*.07))+k*37+j*7+12*sin(j*.29))%(cols-4));
        const length=2+Math.floor(12*pow(cos(j*.125+k*2),4));
        ctx.beginPath();
        for(let i=i0;i<Math.min(i0+length,cols);i++)ctx.lineTo(i*step,heights[start+i]);
        ctx.globalAlpha=.26+.51*pow(sin(a*.014+k*3+t*.4),4);
        line(k===2 && j%3 ? '#ddb661' : colors[j%3], k%3===0?1.2:.8);
      }
    }
    ctx.globalAlpha=.19;
    ctx.beginPath();
    for(let i=5;i<cols;i+=4){
      for(let j=0;j<rows;j++){
        const k=i+Math.floor((j/rows-.5)*12);
        if (k<0 || k>=cols) continue;
        if(!j) ctx.moveTo(k*step,heights[j*cols+k]);
        else ctx.lineTo(k*step,heights[j*cols+k]);
      }
    }
    line('#89ebdc',.67);
    // Streamlines at successive depths bend around a slow eddy.
    for(let n=0;n<27;n++){
      ctx.beginPath();
      for(let x=0;x<=W;x+=5) {
        const f=x*.011+t*.42+n*.07;
        const y=256+n*3.7+19*cos(f)+5*sin(x*.018+n*.22-t*.6);
        ctx.lineTo(x,y);
      }
      ctx.setLineDash([6+n%6*4,80+n*3]);
      ctx.lineDashOffset=-t*(26+n%6*3)-n*41;
      ctx.globalAlpha=.13+.35*pow(sin(n*.87),2);
      line(n%5===1?'#ffcb68':'#2bdfd3',n%5===1?1.4:.85);
    }
    ctx.restore();
  }

  function organisms(t) {
    ctx.save();
    ctx.translate(178+sin(t*.24)*30,273+cos(t*.53)*10);
    for(const [x,y,z] of fish) {
      ctx.save();
      ctx.translate(x+cos(t+z*10)*5,y+sin(t*1.1+x*.035)*8);
      ctx.rotate(.04+.24*sin(t*.8+x*.032));
      ctx.scale(.35+z*.75,.35+z*.75);
      ctx.globalAlpha=.3+z*.62;
      ctx.fillStyle='#032c3e';
      ctx.beginPath();
      ctx.moveTo(10,0);ctx.quadraticCurveTo(3,-5,-7,-.5);ctx.lineTo(-12,-4);
      ctx.lineTo(-11+sin(t*6+z*3),0);ctx.lineTo(-12,4);ctx.lineTo(-7,.5);
      ctx.quadraticCurveTo(0,4,10,0);ctx.fill();
      ctx.restore();
    }
    ctx.translate(370,52);
    ctx.globalCompositeOperation='lighter';
    for(const [u,v,z,p] of cells){
      const x=u+sin(t*.48+p)*9,y=v+cos(t*.64+p)*6;
      ctx.save();ctx.translate(x,y);ctx.rotate(p+t*.13);
      const r=1.15+z*z*4.5;
      ctx.globalAlpha=.38+.45*z;
      glow(0,0,r*3,'#b1c55d70');
      ctx.beginPath();
      if(z>.69){
        ctx.ellipse(0,0,r*1.8,r*.67,0,0,tau);
        for(let i=-3;i<=3;i++){
          ctx.moveTo(i*.4*r,-r*.48);ctx.lineTo(i*.4*r,r*.48);
        }
      }else {
        ctx.arc(0,0,r,0,tau);
        for(let a=0;a<tau;a+=tau/12){
          ctx.moveTo(cos(a)*r*.6,sin(a)*r*.6);
          ctx.lineTo(cos(a)*r*1.6,sin(a)*r*1.6);
        }
      }
      line('#f8db75',.72);
      ellipse(0,0,r*.46,r*.46,'#fff7ad');
      ctx.restore();
    }
    ctx.restore();
  }

  function whale(t) {
    ctx.save();
    ctx.translate(334+sin(t*.3)*8,373+sin(t*.62)*5);
    ctx.rotate(-.14+sin(t*.71)*.045);
    // A diving humpback, dorsal fin, trailing pectoral fin and flukes.
    const lift=sin(t*.92)*14;
    const body = new Path2D();
    body.moveTo(57,-6);
    body.bezierCurveTo(40,-20,11,-19,-12,-13);
    body.quadraticCurveTo(-17,-13,-21,-17);
    body.quadraticCurveTo(-20,-13,-25,-10);
    body.quadraticCurveTo(-47,-1,-69,lift-4);
    body.lineTo(-67,lift);
    body.bezierCurveTo(-32,3,-15,13,17,12);
    body.bezierCurveTo(41,12,59,5,57,-6);
    const skin=ctx.createLinearGradient(0,-18,0,12);
    skin.addColorStop(0,'#59a3a2');skin.addColorStop(.24,'#246376');
    skin.addColorStop(.73,'#042238');skin.addColorStop(1,'#72b2be');
    ctx.fillStyle=skin; ctx.fill(body);
    ctx.lineWidth=.9;ctx.strokeStyle='#8bdad4a6';ctx.stroke(body);
    ctx.beginPath();ctx.moveTo(20,-1);ctx.quadraticCurveTo(41,1,56,-4);line('#a6e6d794',.8);
    ellipse(26,-3,1.3,1.1,'#002335');
    ctx.fillStyle='#5b9ea8';
    ctx.fill(new Path2D('M13 1 Q -1 20 -38 29 Q -19 31 1 20 Q18 12 18 3Z'));
    ctx.translate(-67,lift-2);
    ctx.rotate(-lift*.02);
    ctx.fillStyle='#30657a';
    ctx.fill(new Path2D('M1 3 Q-10 2 -24 8 Q-21 -2 -10 -3 Q-20 -8 -20 -18 Q-7 -12 1 -2Z'));
    ctx.restore();
    ctx.save();
    ctx.globalCompositeOperation='lighter';
    for(let n=0;n<5;n++){
      const f=(t*.22+n/5)%1;
      ctx.globalAlpha=(1-f)*.58;
      ctx.beginPath();
      ctx.arc(388+sin(t*.3)*8,361+sin(t*.62)*5,9+f*121,-.48,.69);
      line('#6fe5ed',1.6);
    }
    ctx.restore();
  }

  function render() {
    active.x+=(active.tx-active.x)*.07; active.y+=(active.ty-active.y)*.07;
    ctx.clearRect(0,0,W,H);
    depth(time);
    ctx.save();
    ctx.translate(active.x*5,active.y*4);
    sea(time);
    organisms(time);
    whale(time);
    ctx.restore();
  }
  function tick(now) {
    if (now-last>=32) {
      if(last) time+=Math.min(.08,(now-last)/1000);
      last=now;
      render();
    }
    frame=requestAnimationFrame(tick);
  }
  function update() {
    cancelAnimationFrame(frame);
    last=0;
    motion.setAttribute('aria-label',paused?'Play ocean animation':'Pause ocean animation');
    motion.classList.toggle('stopped',paused);
    if(!paused && visible && !document.hidden)frame=requestAnimationFrame(tick);
  }
  function resize() {
    const scale=Math.min(2,(devicePixelRatio||1)*canvas.clientWidth/W);
    canvas.width=Math.max(1,Math.round(scale*W));
    canvas.height=Math.max(1,Math.round(scale*H));
    ctx.setTransform(canvas.width/W,0,0,canvas.height/H,0,0);
    render();
  }
  motion.addEventListener('click',()=>{paused=!paused;update()});
  preference.addEventListener('change',()=>{paused=preference.matches;update()});
  scene.addEventListener('pointermove',e=>{
    if(paused||e.pointerType!=='mouse')return;
    const r=scene.getBoundingClientRect();
    active.tx=2*(e.clientX-r.left)/r.width-1;
    active.ty=2*(e.clientY-r.top)/r.height-1;
  });
  scene.addEventListener('pointerleave',()=>{active.tx=active.ty=0});
  document.addEventListener('visibilitychange',update);
  scene.hidden=false;
  resize();update();
  new ResizeObserver(resize).observe(scene);
  new IntersectionObserver(([entry])=>{visible=entry.isIntersecting;update()}).observe(scene);
})();
