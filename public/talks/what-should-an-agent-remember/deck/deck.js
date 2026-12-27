/* Wraps slides, draws diagram dots and footers, starts reveal.js. Open index.html?check to list layout problems. */
(function () {
  const root = document.documentElement;
  const layout = root.dataset.layout || (root.dataset.layout = 'night');
  const params = new URLSearchParams(location.search);
  const designed = root.dataset.theme === 'dark' ? 'dark' : 'light';
  const asked = params.get('theme');
  root.dataset.theme = asked === 'dark' || asked === 'light' ? asked : designed;
  const slides = [...document.querySelectorAll('.reveal .slides > section')];
  const NS = 'http://www.w3.org/2000/svg';
  document.body.insertAdjacentHTML('beforeend', `<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>
    <pattern id="dots" width="20" height="20" patternUnits="userSpaceOnUse"><circle cx="10" cy="10" r="5.5" class="dot"/></pattern>
    <marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto"><path d="M0 0L10 5L0 10Z" class="tip"/></marker></defs></svg>`);
  const labelTheme = () => document.querySelectorAll('.theme').forEach(b => { b.textContent = root.dataset.theme === 'dark' ? 'Light mode' : 'Dark mode'; });
  const toggleTheme = () => { root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark'; labelTheme(); };
  slides.forEach((section, i) => {
    const frame = document.createElement('div');
    frame.className = 'frame';
    [...section.children].filter(el => !el.matches('aside.notes')).forEach(el => frame.append(el));
    section.prepend(frame);
    if (layout === 'split' && !section.matches('.wide'))
      section.dataset.backgroundGradient = 'linear-gradient(90deg,var(--bg) 50%,var(--panel) 50%)';
    if (layout === 'night') frame.querySelectorAll('.emblem .shape').forEach(p => { p.style.fill = 'url(#dots)'; });
    frame.querySelectorAll('.flow .wire').forEach(wire => {
      wire.setAttribute('marker-end', 'url(#arrow)');
      if (wire.classList.contains('stop')) return;
      const run = document.createElementNS(NS, 'path');
      run.setAttribute('d', wire.getAttribute('d'));
      run.setAttribute('class', 'run');
      wire.after(run);
    });
    frame.querySelectorAll('.agenda > li, .steps > li').forEach(li => {
      const words = document.createElement('div');
      const minutes = li.matches('.agenda > li') && li.lastElementChild?.matches('span') ? li.lastElementChild : null;
      words.append(...[...li.childNodes].filter(n => n !== minutes));
      li.prepend(words);
    });
    const foot = document.createElement('div');
    foot.className = 'foot';
    const name = document.createElement('span');
    name.textContent = document.body.dataset.footer || document.title;
    const link = document.createElement('button');
    link.type = 'button';
    link.textContent = `Copy link to slide ${i + 1}`;
    link.addEventListener('click', async () => {
      const url = location.href.split(/[?#]/)[0] + (root.dataset.theme === designed ? '' : '?theme=' + root.dataset.theme) + '#/' + (i + 1);
      try { await navigator.clipboard.writeText(url); link.textContent = 'Link copied'; } catch { prompt('Copy this link', url); }
      setTimeout(() => { link.textContent = `Copy link to slide ${i + 1}`; }, 2000);
    });
    const theme = document.createElement('button');
    theme.type = 'button';
    theme.className = 'theme';
    theme.addEventListener('click', toggleTheme);
    const move = (label, to) => {
      const b = document.createElement('button');
      b.type = 'button';
      b.textContent = label;
      b.disabled = !slides[to];
      b.addEventListener('click', () => (to > i ? Reveal.next() : Reveal.prev()));
      return b;
    };
    foot.append(name, move('Back', i - 1), move('Next', i + 1), theme, link);
    frame.append(foot);
  });
  labelTheme();
  Reveal.initialize({
    width: 1920, height: 1080, margin: 0, minScale: 0.05, center: false, hash: true, hashOneBasedIndex: true,
    transition: matchMedia('(prefers-reduced-motion:reduce)').matches ? 'none' : 'fade', backgroundTransition: 'fade',
    keyboard: { 84: toggleTheme }, scrollActivationWidth: 0, controls: false, progress: true, pdfMaxPagesPerSlide: 1, pdfSeparateFragments: false,
    plugins: window.RevealNotes ? [RevealNotes] : []
  }).then(async () => {
    if (!params.has('check')) return;
    await document.fonts.ready;
    const problems = [];
    slides.forEach((section, i) => {
      Reveal.slide(i);
      const frame = section.querySelector('.frame'), box = frame.getBoundingClientRect(), scale = box.width / 1920;
      const say = (el, what) => problems.push(`slide ${i + 1}: "${el.textContent.trim().replace(/\s+/g, ' ').slice(0, 40)}" ${what}`);
      frame.querySelectorAll('h1,h2,h3,p,li,pre,text,figure,.exhibit').forEach(el => {
        const r = el.getBoundingClientRect();
        const bottom = (r.bottom - box.top) / scale, right = (r.right - box.left) / scale;
        if (bottom > 960) say(el, `runs ${Math.round(bottom - 960)}px past the bottom margin`);
        if (right > 1812 || el.scrollWidth > el.clientWidth + 4 && el.clientWidth) say(el, 'is too wide');
      });
      frame.querySelectorAll('pre').forEach(pre => {
        pre.style.whiteSpace = 'pre';
        if (pre.scrollWidth > pre.clientWidth + 1) say(pre, 'has a code line that wraps');
        pre.style.whiteSpace = '';
      });
      frame.querySelectorAll('img').forEach(img => { if (!img.naturalWidth) problems.push(`slide ${i + 1}: image ${img.getAttribute('src')} did not load`); });
    });
    const planned = slides.reduce((sum, section) => sum + (parseFloat(section.querySelector('aside.notes')?.dataset.minutes) || 0), 0);
    const length = parseFloat(root.dataset.minutes);
    if (length && Math.abs(planned - length) > length * 0.1) problems.push(`the slides plan ${planned} minutes, but the talk is ${length} minutes`);
    const out = document.createElement('pre');
    out.id = 'check';
    out.textContent = problems.length ? problems.join('\n') : `Layout check passed: ${slides.length} slides, ${planned} minutes planned, no problems.`;
    document.body.append(out);
  });
})();
