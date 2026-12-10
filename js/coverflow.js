/* ------------------------------------------------------------------
   Shared 3D cover flow: the homepage (projects) and Non-Work Work (art).
   Needs the markup from index.html / art.html (#stage, #track, #title,
   #count, #scrub, #prev, #next) and css/coverflow.css.

   coverFlow({
     items: [{ title, img, video?, href? }],
     fit:   false → every cover fills the same card (homepage, 16:9)
            true  → each cover keeps its own shape inside the card and
                    they all stand on one floor (art: tall and wide pieces)
     open:  (i) => …   what clicking the centre cover does
                       (default: follow its href)
     paused: () => bool   true while something else (a lightbox) owns the keys
     start: index to start on
   })  →  { goTo, goToIndex, centre }
------------------------------------------------------------------- */
function coverFlow({ items, fit = false, open, paused = () => false, start = 0 }) {
  const N = items.length;
  const track = document.getElementById('track');
  const stage = document.getElementById('stage');
  const titleEl = document.getElementById('title');
  const countEl = document.getElementById('count');
  const scrub = document.getElementById('scrub');
  if (fit) stage.classList.add('fit');
  scrub.max = N - 1;

  /* ---------- build DOM ---------- */
  const covers = items.map((p, i) => {
    const a = document.createElement(p.href ? 'a' : 'div');
    a.className = 'cover';
    if (p.href) a.href = p.href;
    a.draggable = false;
    a.setAttribute('aria-label', p.title || `${i + 1} of ${N}`);
    if (!p.href) a.setAttribute('role', 'button');
    const eager = i < 6 || i > N - 4;
    const face = p.video
      ? `<video src="${p.video}" poster="${p.img}" muted loop playsinline preload="${eager ? 'auto' : 'metadata'}" draggable="false"></video>`
      : `<img src="${p.img}" alt="" loading="${eager ? 'eager' : 'lazy'}" draggable="false">`;
    // overlay: optional HTML laid over the picture (e.g. the name on the homepage reel)
    const overlay = p.overlay ? `<div class="overlay">${p.overlay}</div>` : '';
    a.innerHTML =
      `<div class="face">${face}${overlay}</div>` +
      `<div class="reflect"><img src="${p.img}" alt="" loading="lazy" draggable="false"></div>` +
      `<div class="shade"></div>`;
    // fit: size the face to the picture's own shape once it's known
    if (fit) {
      const pic = a.querySelector('.face img');
      const size = () => {
        const r = pic.naturalWidth / pic.naturalHeight || 1;
        const w = r >= 1 ? 100 : r * 100, h = r >= 1 ? 100 / r : 100;
        for (const part of [a.children[0], a.children[1], a.children[2]]) {
          part.style.width = w + '%';
          part.style.left = (100 - w) / 2 + '%';
          if (part !== a.children[1]) { part.style.height = h + '%'; part.style.top = (100 - h) + '%'; }
          else part.style.height = h + '%';
        }
      };
      pic.complete ? size() : pic.addEventListener('load', size);
    }
    a.addEventListener('click', e => {
      // Only the centred cover opens; side covers slide to centre.
      if (moved || current() !== i) { e.preventDefault(); if (!moved) goToIndex(i); return; }
      if (open) { e.preventDefault(); open(i); }
    });
    a.addEventListener('focus', () => goToIndex(i));
    track.appendChild(a);
    return a;
  });
  const videos = covers.map(c => c.querySelector('video'));

  /* ---------- layout ---------- */
  let pos = start;      // current (fractional) position — unbounded, the list loops
  let target = start;   // where we're animating to
  let cardW = 300;

  const mod = (a, n) => ((a % n) + n) % n;
  // Shortest signed distance around the loop, in the range [-N/2, N/2)
  const wrap = d => mod(d + N / 2, N) - N / 2;
  const current = () => mod(Math.round(pos), N);

  function measure() { cardW = covers[0].getBoundingClientRect().width || 300; }

  let lastIdx = -1;
  function render() {
    const spacing = cardW * 0.28;   // gap between stacked side covers
    const push    = cardW * 0.55;   // extra gap between centre and first side cover
    const angle   = 62;
    for (let i = 0; i < N; i++) {
      const d = wrap(i - pos);
      const s = Math.sign(d);
      const a = Math.min(Math.abs(d), 1);          // 0 at centre → 1 once fully "on the side"
      const x = d * spacing + s * a * push;
      const z = -a * cardW * 0.55 - Math.max(0, Math.abs(d) - 1) * 4;
      const ry = -s * a * angle;
      const c = covers[i];
      c.style.transform = `translate3d(${x}px,0,${z}px) rotateY(${ry}deg)`;
      c.style.zIndex = 1000 - Math.round(Math.abs(d) * 10);
      c.children[2].style.opacity = Math.min(0.55, Math.abs(d) * 0.12);
      // fade out the covers at the far ends so the wrap-around jump is never seen
      c.style.opacity = Math.max(0, Math.min(1, (N / 2 - Math.abs(d)) / 1.5));
      // Only the covers near the centre animate; far ones rest on their poster frame
      const v = videos[i];
      if (v) {
        const want = Math.abs(d) < 3.5 && !reduce;
        if (want !== v._on) { v._on = want; want ? v.play().catch(() => {}) : v.pause(); }
      }
    }
    const idx = current();
    if (idx !== lastIdx) {
      lastIdx = idx;
      // bare: no title or number under this cover (the homepage reel); others are numbered without it
      const it = items[idx];
      if (it.bare) { titleEl.textContent = ''; countEl.textContent = ''; }
      else {
        if (it.title) titleEl.textContent = it.title;
        const n = items.slice(0, idx).filter(x => !x.bare).length + 1, total = items.filter(x => !x.bare).length;
        countEl.textContent = `${String(n).padStart(2, '0')} / ${String(total).padStart(2, '0')}`;
      }
      scrub.value = idx;
      covers.forEach((c, j) => c.tabIndex = j === idx ? 0 : -1);
    }
  }

  /* ---------- animation loop (spring toward target) ---------- */
  let raf = 0;
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  function tick() {
    const diff = target - pos;
    if (reduce || Math.abs(diff) < 0.001) { pos = target; render(); raf = 0; return; }
    pos += diff * 0.14;
    render();
    raf = requestAnimationFrame(tick);
  }
  function animate() { if (!raf) raf = requestAnimationFrame(tick); }
  function goTo(p) { target = Math.round(p); animate(); }
  // Go to cover i the short way round the loop
  function goToIndex(i) { goTo(target + wrap(i - mod(target, N))); }

  /* ---------- drag / swipe with momentum ---------- */
  let dragging = false, moved = false, startX = 0, startPos = 0, lastX = 0, lastT = 0, vel = 0;
  stage.addEventListener('pointerdown', e => {
    if (e.button !== 0) return;
    dragging = true; moved = false;
    startX = lastX = e.clientX; lastT = performance.now(); vel = 0;
    startPos = pos;
  });
  window.addEventListener('pointermove', e => {
    if (!dragging) return;
    const dx = e.clientX - startX;
    if (!moved && Math.abs(dx) > 6) { moved = true; stage.classList.add('dragging'); stage.setPointerCapture?.(e.pointerId); }
    if (!moved) return;
    const now = performance.now();
    const perCover = cardW * 0.45;                // px of drag per cover
    vel = (e.clientX - lastX) / Math.max(1, now - lastT) / perCover * 1000; // covers/sec
    lastX = e.clientX; lastT = now;
    target = pos = startPos - dx / perCover;
    render();
  });
  function endDrag() {
    if (!dragging) return;
    dragging = false;
    stage.classList.remove('dragging');
    if (moved) goTo(pos - Math.max(-3, Math.min(3, vel * 0.18)));   // fling, capped at 3 covers
    setTimeout(() => moved = false, 0);           // let the click handler see `moved` first
  }
  window.addEventListener('pointerup', endDrag);
  window.addEventListener('pointercancel', endDrag);

  /* ---------- wheel / trackpad ---------- */
  let wheelAcc = 0, wheelTimer;
  stage.addEventListener('wheel', e => {
    e.preventDefault();
    const d = Math.abs(e.deltaX) > Math.abs(e.deltaY) ? e.deltaX : e.deltaY;
    wheelAcc += d;
    const step = 60;
    while (Math.abs(wheelAcc) >= step) {
      const dir = Math.sign(wheelAcc);
      target = target + dir; wheelAcc -= dir * step;
    }
    animate();
    clearTimeout(wheelTimer); wheelTimer = setTimeout(() => wheelAcc = 0, 150);
  }, { passive: false });

  /* ---------- keys, buttons, scrubber ---------- */
  window.addEventListener('keydown', e => {
    if (paused()) return;
    if (e.key === 'ArrowRight') { goTo(target + 1); e.preventDefault(); }
    else if (e.key === 'ArrowLeft') { goTo(target - 1); e.preventDefault(); }
    else if (e.key === 'Home') goToIndex(0);
    else if (e.key === 'End') goToIndex(N - 1);
    else if (e.key === 'Enter' && document.activeElement === document.body) {
      open ? open(current()) : items[current()].href && (location.href = items[current()].href);
    }
  });
  document.getElementById('prev').onclick = () => goTo(target - 1);
  document.getElementById('next').onclick = () => goTo(target + 1);
  scrub.addEventListener('input', () => goToIndex(+scrub.value));

  window.addEventListener('resize', () => { measure(); render(); });

  measure();
  render();
  return { goTo, goToIndex, centre: () => mod(target, N) };
}
