/* Renders a project, the About page or the art page from the extracted data.
   project.html  -> window.PROJECT_PAGES, picked by ?p=<slug>
   about.html    -> window.ABOUT_PAGE  (body has data-page="about")
   art.html      -> window.ART_PAGE    (body has data-page="art")          */
(function () {
  const kind = document.body.dataset.page;               // 'about' | 'art' | undefined
  const isAbout = !!kind;                                 // a standalone page, not a project
  const pages = (window.PROJECT_PAGES || []).filter(p => !p.hidden);   // "hidden": true takes a project off the site
  const N = pages.length;
  let i = -1, page;
  if (isAbout) {
    page = kind === 'art' ? window.ART_PAGE : window.ABOUT_PAGE;
  } else {
    const slug = new URLSearchParams(location.search).get('p');
    i = Math.max(0, pages.findIndex(p => p.slug === slug));
    page = pages[i];
  }

  const content = document.getElementById('content');
  const $ = id => document.getElementById(id);
  // Squarespace URLs take a ?format=<w>w size; local media/ files are served as-is
  const img = (src, w = 1500) =>
    /squarespace-cdn\.com/.test(src) && !src.includes('?') ? `${src}?format=${w}w` : src;

  function el(tag, cls, html) {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (html != null) e.innerHTML = html;
    return e;
  }

  function render(item) {
    switch (item.type) {
      case 'text':
        return el('div', 'text', item.html);
      case 'video': {
        const ratio = item.ratio || 16 / 9;
        const wrap = el('div', 'video' + (ratio < 1 ? ' tall' : ''));
        const box = el('div', 'media');
        box.style.aspectRatio = ratio;
        if (item.hls || /\.mp4($|\?)/i.test(item.src)) {
          const v = document.createElement('video');
          v.controls = true; v.playsInline = true; v.preload = 'metadata';
          if (item.poster) v.poster = item.poster;
          if (!item.hls) v.src = item.src;   // local MP4 in media/
          // hls.js first (Chrome can claim native HLS "maybe" and then fail); native for iPhone Safari
          else if (window.Hls && Hls.isSupported()) { const h = new Hls(); h.loadSource(item.src); h.attachMedia(v); }
          else v.src = item.src;
          box.appendChild(v);
        } else {
          const f = document.createElement('iframe');
          f.src = item.src.startsWith('//') ? 'https:' + item.src : item.src;
          f.allow = 'autoplay; fullscreen; picture-in-picture';
          f.allowFullscreen = true;
          f.loading = 'lazy';
          f.title = item.caption || page.title;
          box.appendChild(f);
        }
        wrap.appendChild(box);
        if (item.caption) wrap.appendChild(el('div', 'caption')).textContent = item.caption;
        return wrap;
      }
      case 'image': {
        const fig = el('figure');
        item.images.forEach(im => {
          // former GIFs are short silent MP4s now: play them like a GIF (loop, no controls)
          if (/\.mp4$/i.test(im.src)) {
            const v = document.createElement('video');
            Object.assign(v, { src: im.src, poster: im.src.replace(/\.mp4$/i, '.jpg'),
                               muted: true, loop: true, autoplay: true, playsInline: true, preload: 'metadata' });
            v.setAttribute('aria-label', im.alt || '');
            fig.appendChild(v);
            return;
          }
          const pic = el('img');
          pic.src = img(im.src); pic.alt = im.alt || ''; pic.loading = 'lazy';
          fig.appendChild(pic);
        });
        if (item.caption) fig.appendChild(el('figcaption', 'caption')).textContent = item.caption;
        return fig;
      }
      case 'gallery': {
        const g = el('div', 'gallery');
        item.images.forEach(im => {
          const pic = el('img');
          pic.src = img(im.src, 750); pic.dataset.full = img(im.src, 2500);
          pic.alt = im.alt || ''; pic.loading = 'lazy';
          g.appendChild(pic);
        });
        return g;
      }
      case 'row': {
        const r = el('div', 'row');
        item.cols.forEach(c => {
          const col = el('div', 'col');
          col.style.setProperty('--span', c.span);
          c.items.forEach(x => col.appendChild(render(x)));
          r.appendChild(col);
        });
        return r;
      }
      case 'hr': return el('hr');
    }
    return el('div');
  }

  if (!page) {
    content.appendChild(el('p', 'missing', 'Page not found. <a href="index.html">Back to all work</a>'));
    return;
  }

  document.title = `${page.title} — Zoe Kessler`;
  $('title').textContent = page.title;
  page.content.forEach(it => content.appendChild(render(it)));

  if (!isAbout) {
    $('count').textContent = `${String(i + 1).padStart(2, '0')} / ${String(N).padStart(2, '0')}`;
    // Back to the cover flow with this project centred; About / art remember it too
    ['back', 'workLink'].forEach(id => $(id).href = `index.html#${page.slug}`);
    $('aboutLink').href = `about.html#${page.slug}`;
    $('artLink').href = `art.html#${page.slug}`;
    const prev = pages[(i - 1 + N) % N], next = pages[(i + 1) % N];
    $('pager').innerHTML = `
      <a class="prev" href="project.html?p=${prev.slug}"><span class="label">&#8592; Previous</span><span class="t"></span></a>
      <a class="all" href="index.html#${page.slug}">All work</a>
      <a class="next" href="project.html?p=${next.slug}"><span class="label">Next &#8594;</span><span class="t"></span></a>`;
    document.querySelector('.pager .prev .t').textContent = prev.title;
    document.querySelector('.pager .next .t').textContent = next.title;
  } else {
    // Coming from the cover flow (about.html#slug) -> header links return to that spot
    const from = location.hash.slice(1);
    if (from) {
      ['workLink'].forEach(id => $(id).href = `index.html#${from}`);
      if ($('aboutLink')) $('aboutLink').href = `about.html#${from}`;
      if ($('artLink')) $('artLink').href = `art.html#${from}`;
    }
  }

  /* ---------- lightbox (← → step through the images on the page) ---------- */
  const lb = $('lightbox');
  const lbImg = lb.querySelector('img');
  lb.insertAdjacentHTML('beforeend',
    '<button class="lb-prev" aria-label="Previous image">&#8249;</button>' +
    '<button class="lb-next" aria-label="Next image">&#8250;</button>');
  let shots = [], at = 0;
  const full = im => im.dataset.full || im.src.replace(/format=\d+w/, 'format=2500w');
  function show(n) {
    at = (n + shots.length) % shots.length;
    lbImg.src = full(shots[at]);
    lb.classList.toggle('single', shots.length < 2);
  }
  content.addEventListener('click', e => {
    if (e.target.tagName !== 'IMG') return;
    shots = [...content.querySelectorAll('img')];
    show(shots.indexOf(e.target));
    lb.classList.add('open');
  });
  lb.addEventListener('click', e => {
    if (e.target.classList.contains('lb-prev')) return show(at - 1);
    if (e.target.classList.contains('lb-next')) return show(at + 1);
    lb.classList.remove('open');
  });
  addEventListener('keydown', e => {
    if (e.key === 'Escape') lb.classList.remove('open');
    if (lb.classList.contains('open')) {
      if (e.key === 'ArrowRight') show(at + 1);
      if (e.key === 'ArrowLeft') show(at - 1);
      return;
    }
    if (isAbout) return;
    if (e.key === 'ArrowRight') location.href = `project.html?p=${pages[(i + 1) % N].slug}`;
    if (e.key === 'ArrowLeft') location.href = `project.html?p=${pages[(i - 1 + N) % N].slug}`;
  });
})();
