/* The landing page's ground: a crystal lattice that gives way to the pointer.
 *
 * A hexagonal sheet of atoms, 65 % blue and 35 % gold — the Ni65Cu35 alloy of
 * the dataset further down the page. Each atom hangs on a spring to its site.
 * The pointer pushes atoms out of the way, and a click or tap sends a ring
 * through the sheet. Both colours are the tinctures of the family arms.
 *
 * Playing with it heats it. Moving and clicking put energy in, the atoms
 * shake harder as the temperature climbs, and left alone the sheet cools back
 * to room temperature. Keep clicking and it reaches the melting point.
 *
 * Decoration only. The canvas is fixed behind the page and takes no input of
 * its own; everything is read off window-level pointer events, so nothing on
 * the page is ever blocked by it. The loop stops when the sheet has come to
 * rest and when the tab is hidden, and under prefers-reduced-motion the
 * lattice is drawn once and left alone.
 */
(() => {
  'use strict';

  const canvas = document.getElementById('lattice');
  if (!canvas || !canvas.getContext) return;
  const g = canvas.getContext('2d');

  const SPACING = 30;
  const CU = 0.35;
  const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const arms = document.getElementById('arms');
  const thermo = document.getElementById('lattice-temp');

  // Kelvin. Room temperature, and roughly where Ni65Cu35 turns liquid.
  const ROOM = 293;
  const MELT = 1600;
  let T = ROOM;
  let shown = -1;

  let W = 0, H = 0;
  let atoms = [];
  let waves = [];
  let px = -1e4, py = -1e4, held = false;
  let colours = { a: '#0A78BE', b: '#DFA000' };
  let clearing = null;
  let running = false;

  // The same atom is always the same element, however the window is resized.
  const hash = (i, j) => {
    const s = Math.sin(i * 127.1 + j * 311.7) * 43758.5453;
    return s - Math.floor(s);
  };

  function readColours() {
    const cs = getComputedStyle(document.documentElement);
    colours = {
      a: cs.getPropertyValue('--atom-a').trim() || colours.a,
      b: cs.getPropertyValue('--atom-b').trim() || colours.b,
    };
  }

  function build() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    W = window.innerWidth;
    H = window.innerHeight;
    canvas.width = Math.round(W * dpr);
    canvas.height = Math.round(H * dpr);
    g.setTransform(dpr, 0, 0, dpr, 0, 0);

    atoms = [];
    const row = SPACING * Math.sqrt(3) / 2;
    for (let y = -row, j = 0; y < H + row; y += row, j++) {
      for (let x = (j % 2 ? SPACING / 2 : 0) - SPACING, i = 0; x < W + SPACING; x += SPACING, i++) {
        atoms.push({ hx: x, hy: y, x, y, vx: 0, vy: 0, cu: hash(i, j) < CU });
      }
    }
    measure();
    wake();
  }

  // The arms stand in a clearing. It follows them as the page scrolls.
  function measure() {
    if (!arms) { clearing = null; return; }
    const r = arms.getBoundingClientRect();
    clearing = (r.bottom < -80 || r.top > H + 80) ? null : {
      x: r.left + r.width / 2,
      y: r.top + r.height / 2,
      rx: r.width * 0.74,
      ry: r.height * 0.62,
    };
  }

  function frame() {
    g.clearRect(0, 0, W, H);
    const reach = held ? 170 : 110;
    let energy = 0;

    // Newton's cooling towards the room, and a thermal shake that grows with T.
    T += (ROOM - T) * 0.003;
    if (T - ROOM < 0.5) T = ROOM;
    const shake = (T - ROOM) / (MELT - ROOM) * 2.6;
    showT();

    for (let w = waves.length - 1; w >= 0; w--) {
      waves[w].r += 9;
      if (waves[w].r > Math.max(W, H) * 1.3) waves.splice(w, 1);
    }

    for (let k = 0; k < atoms.length; k++) {
      const a = atoms[k];
      let fx = (a.hx - a.x) * 0.06;
      let fy = (a.hy - a.y) * 0.06;
      let near = 0;
      if (shake) {
        fx += (Math.random() - 0.5) * shake;
        fy += (Math.random() - 0.5) * shake;
      }

      const dx = a.x - px, dy = a.y - py;
      const d = Math.sqrt(dx * dx + dy * dy) || 1;
      if (d < reach) {
        const f = 1 - d / reach;
        near = f;
        const push = f * f * (held ? 5.5 : 3.2);
        fx += dx / d * push;
        fy += dy / d * push;
      }

      for (let w = 0; w < waves.length; w++) {
        const wx = a.hx - waves[w].x, wy = a.hy - waves[w].y;
        const wd = Math.sqrt(wx * wx + wy * wy) || 1;
        const off = wd - waves[w].r;
        if (off > -40 && off < 40) {
          const s = Math.cos(off / 40 * Math.PI / 2) * 1.6 * Math.max(0, 1 - waves[w].r / 900);
          fx += wx / wd * s;
          fy += wy / wd * s;
          near = Math.max(near, s / 2);
        }
      }

      a.vx = (a.vx + fx) * 0.86;
      a.vy = (a.vy + fy) * 0.86;
      a.x += a.vx;
      a.y += a.vy;
      energy += a.vx * a.vx + a.vy * a.vy;

      let alpha = 1;
      if (clearing) {
        const ex = (a.hx - clearing.x) / clearing.rx;
        const ey = (a.hy - clearing.y) / clearing.ry;
        const e = ex * ex + ey * ey;
        alpha = e < 1 ? 0 : Math.min(1, (e - 1) * 1.6);
        if (alpha <= 0) continue;
      }

      const ox = a.x - a.hx, oy = a.y - a.hy;
      const moved = Math.min(1, Math.sqrt(ox * ox + oy * oy) / 10);
      g.globalAlpha = alpha * (0.5 + 0.5 * Math.max(near, moved));
      g.fillStyle = a.cu ? colours.b : colours.a;
      g.beginPath();
      g.arc(a.x, a.y, 3.1 + near * 3.2 + moved * 1.2, 0, 6.2832);
      g.fill();
    }
    g.globalAlpha = 1;

    // Keep going only while something is still moving.
    if (!still && !document.hidden && (energy > 0.02 || waves.length || px > -1e3 || T > ROOM)) {
      requestAnimationFrame(frame);
    } else {
      running = false;
    }
  }

  function showT() {
    const t = Math.round(T);
    if (!thermo || t === shown) return;
    shown = t;
    thermo.textContent = `T = ${t.toLocaleString('en')} K` + (t >= MELT ? ' · melting' : '');
  }

  function heat(dT) {
    T = Math.min(T + dT, MELT + 400);
  }

  function wake() {
    if (running) return;
    running = true;
    requestAnimationFrame(frame);
  }

  if (!still) {
    window.addEventListener('pointermove', (e) => {
      if (px > -1e3) heat(Math.min(Math.hypot(e.clientX - px, e.clientY - py), 80) * (held ? 0.12 : 0.05));
      px = e.clientX; py = e.clientY;
      wake();
    }, { passive: true });
    window.addEventListener('pointerdown', (e) => {
      held = true;
      px = e.clientX; py = e.clientY;
      waves.push({ x: e.clientX, y: e.clientY, r: 0 });
      heat(45);
      document.dispatchEvent(new CustomEvent('latticewave'));
      wake();
    }, { passive: true });
    const release = (e) => {
      held = false;
      // A finger that lifts is gone; a mouse that lets go is still there.
      if (!e || e.pointerType !== 'mouse') { px = -1e4; py = -1e4; }
    };
    window.addEventListener('pointerup', release, { passive: true });
    window.addEventListener('pointercancel', release, { passive: true });
    document.documentElement.addEventListener('pointerleave', () => { px = -1e4; py = -1e4; });
    document.addEventListener('visibilitychange', () => { if (!document.hidden) wake(); });
  }

  window.addEventListener('scroll', () => { measure(); wake(); }, { passive: true });
  window.addEventListener('resize', build);
  if (arms) arms.querySelectorAll('img').forEach((img) => img.addEventListener('load', () => { measure(); wake(); }));

  // Theme and palette live as attributes on <html>; redraw when either changes.
  new MutationObserver(() => { readColours(); wake(); })
    .observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme', 'data-palette'] });
  window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => { readColours(); wake(); });

  // The star in the arms turns once all the way round each time a ring is sent out.
  const star = document.querySelector('.arms .star');
  if (star && !still) {
    let turns = 0;
    document.addEventListener('latticewave', () => {
      turns += 1;
      star.style.transform = `rotate(${turns * 360}deg)`;
    });
  }

  readColours();
  build();
})();
