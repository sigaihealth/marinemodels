// All observations and precomputed comparisons are in the article, including the initial chart states.
(() => {
  const get = id => document.getElementById(id);
  const show = (el, text) => { el.textContent = text; };

  function scrub(input, plot, format) {
    const dots = Array.from(plot.querySelectorAll('i'));
    function update() {
      const selected = dots[input.valueAsNumber - Number(input.min)];
      dots.forEach(dot => dot.classList.toggle('life-now', dot === selected));
      input.setAttribute('aria-valuetext', format(selected.dataset, input.value));
    }
    input.parentElement.hidden = false;
    input.addEventListener('input', update);
    // Sample intervals can differ. A tap on the chart selects the closest real measurement.
    plot.style.cursor = 'crosshair';
    plot.addEventListener('click', event => {
      const x = event.clientX - plot.getBoundingClientRect().left;
      const distance = dot => Math.abs(x - dot.offsetLeft);
      const nearest = dots.reduce((best, dot) => distance(dot) < distance(best) ? dot : best);
      input.value = Number(input.min) + dots.indexOf(nearest);
      update();
    });
    update();
  }
  scrub(get('storm-sample'), get('storm-data'), ({time, count}, index) => {
    show(get('storm-time'), time);
    show(get('storm-count'), count);
    show(get('storm-index'), index);
    return time + ', ' + count + ' image regions per milliliter';
  });
  scrub(get('salmon-year'), get('salmon-data'), ({rate}, year) => {
    const reading = year + ' · ' + Number(rate).toFixed(2) + '%';
    show(get('salmon-value'), reading);
    return reading;
  });

  const lead = get('lead');
  const bars = Array.from(document.querySelectorAll('.life-bars > div'));
  function updateLead() {
    const {error, gain} = bars[lead.selectedIndex].dataset;
    const corrected = (Number(error) * (1 - Number(gain) / 100)).toFixed(2);
    bars.forEach((bar, i) => bar.classList.toggle('chosen', i === lead.selectedIndex));
    show(get('wave-result'), 'At ' + lead.value + ' hours, the buoy correction cut NOAA’s wave height error from ' +
      error + ' m to about ' + corrected + ' m.');
  }
  lead.parentElement.hidden = false;
  lead.addEventListener('change', updateLead);
  bars.forEach((bar, i) => {
    bar.style.cursor = 'pointer';
    bar.addEventListener('click', () => { lead.selectedIndex = i; updateLead(); });
  });
  updateLead();

  const bottom = get('bottom');
  const fullResult = get('whale-result').textContent;
  function updateWhales() {
    const rate = bottom.checked ? 3.3 : 4.6;
    show(get('whale-rate'), rate + '%');
    get('whale-bar').style.setProperty('--value', rate / 6 * 100 + '%');
    show(get('whale-result'), bottom.checked ? fullResult :
      'Without bottom temperature, the refitted model predicted 4.6%, close to the earlier survey rate of 5.0%. The observed rate stayed at 2.4%.');
  }
  bottom.parentElement.hidden = false;
  bottom.addEventListener('change', updateWhales);
  updateWhales();

  // Copy the permanent public URL even when the reader is in a chapter or a preview.
  const url = document.querySelector('link[rel=canonical]').href;
  for (const button of document.querySelectorAll('.life-copy')) {
    button.hidden = false;
    const label = button.querySelector('span');
    let timeout;
    button.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(url);
        show(label, 'Link copied');
        clearTimeout(timeout);
        timeout = setTimeout(() => show(label, 'Copy link'), 2800);
      } catch {
        const field = document.createElement('input');
        field.className = 'life-copy-url';
        field.value = url;
        field.readOnly = true;
        field.setAttribute('aria-label', 'Story link to copy');
        button.replaceWith(field);
        field.focus();
        field.select();
      }
    });
  }

  const menu = document.querySelector('.life-sections');
  const links = Array.from(menu.querySelectorAll('a'));
  const chapters = links.map(link => get(link.hash.slice(1)));
  const progress = menu.querySelector('.life-progress');
  let frame = 0;
  function position() {
    frame = 0;
    const start = menu.offsetHeight + 18;
    const first = chapters[0].getBoundingClientRect().top;
    const last = chapters[chapters.length - 1].getBoundingClientRect().bottom;
    const fraction = (start - first) / Math.max(1, last - first - innerHeight + start);
    const active = chapters.filter(section => section.getBoundingClientRect().top <= start).length - 1;
    progress.style.transform = 'scaleX(' + Math.min(1, Math.max(0, fraction)) + ')';
    links.forEach((link, i) => {
      if (i === active) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    });
  }
  const onScroll = () => { if (!frame) frame = requestAnimationFrame(position); };
  window.addEventListener('scroll', onScroll, {passive:true});
  window.addEventListener('resize', onScroll);
  window.addEventListener('load', onScroll);
  position();
})();
