/* Sanivius arcade: ten small health-themed games. Loaded only when someone opens Arcade.
   Each game draws into a container, runs about 30–60 seconds, and reports a score with onEnd(score). */
(function () {
  'use strict';
  var stopFns = [];
  function stopAll() { stopFns.splice(0).forEach(function (f) { try { f(); } catch (e) {} }); }
  var FALLBACK = { '--ink': '#14223D', '--card': '#FFFFFF', '--muted': '#505E75', '--accent': '#1F5FCC', '--lo': '#26734A', '--hi': '#B8321C' };
  function css(v) { var x = getComputedStyle(document.body).getPropertyValue(v).trim() || getComputedStyle(document.documentElement).getPropertyValue(v).trim(); return x || FALLBACK[v] || '#1F5FCC'; }
  function canvas(el, h) {
    el.innerHTML = '';
    // Games are laid out on a small board (W x h) and zoomed up to fill the screen, so everything (pictures, text,
    // tap areas) gets bigger together. The zoom is capped so the whole board fits on the phone screen.
    var avail = Math.max(260, Math.min(640, el.clientWidth || 340)), W = Math.round(Math.max(260, Math.min(420, avail / 1.25)));
    var z = avail / W; if (h) z = Math.max(1, Math.min(z, ((window.innerHeight || 800) - 150) / h)); var dpr = Math.min(2.5, window.devicePixelRatio || 1);
    var cv = document.createElement('canvas'); cv.width = Math.round(W * z * dpr); cv.height = Math.round(Math.max(1, h) * z * dpr); cv.style.width = Math.round(W * z) + 'px'; cv.style.height = Math.round(h * z) + 'px';
    cv.className = 'ag-cv'; cv.tabIndex = 0; el.appendChild(cv);
    // Tapping the board must not make the page jump: focus it without scrolling.
    cv.addEventListener('pointerdown', function () { if (document.activeElement !== cv) try { cv.focus({ preventScroll: true }); } catch (e) {} });
    cv.addEventListener('mousedown', function (e) { e.preventDefault(); });
    var ctx = cv.getContext('2d'); ctx.scale(dpr * z, dpr * z); cv._dz = dpr * z;
    var arc0 = ctx.arc; ctx.arc = function (x, y, r, a0, a1, ccw) { return arc0.call(ctx, x, y, Math.max(0, r || 0), a0, a1, ccw); };  // a negative radius throws and would freeze the game
    if (ctx.ellipse) { var el0 = ctx.ellipse; ctx.ellipse = function (x, y, rx, ry, rot, a0, a1, ccw) { return el0.call(ctx, x, y, Math.max(0, rx), Math.max(0, ry), rot, a0, a1, ccw); }; }
    return { cv: cv, ctx: ctx, W: W, H: h };
  }
  function loop(step) {
    var stop = false, last = performance.now(), id;
    function f(t) { if (stop) return; var dt = Math.min(0.05, (t - last) / 1000); last = t; if (step(dt) === false) return; id = requestAnimationFrame(f); }
    id = requestAnimationFrame(f);
    stopFns.push(function () { stop = true; cancelAnimationFrame(id); });
  }
  function on(target, ev, fn, opt) { target.addEventListener(ev, fn, opt); stopFns.push(function () { target.removeEventListener(ev, fn, opt); }); }
  function pos(cv, e) {
    // The site's text size zooms the page. Some browsers (older Safari) report the canvas box without that zoom while
    // touch points include it, so detect that case and scale the box before mapping the touch onto the board.
    var r = cv.getBoundingClientRect(), p = e.touches ? e.touches[0] : e, z = parseFloat(getComputedStyle(document.body).zoom) || 1, L = r.left, T = r.top, Wd = r.width;
    if (z !== 1 && Math.abs(r.width - cv.offsetWidth) < 1) { L *= z; T *= z; Wd *= z; }
    var k = (cv.width / (cv._dz || 1)) / (Wd || 1); return { x: (p.clientX - L) * k, y: (p.clientY - T) * k };
  }
  var EMOJI_FONT = 'px "Apple Color Emoji","Segoe UI Emoji","Noto Color Emoji","Android Emoji","EmojiSymbols",sans-serif';
  // Germ: a bold blob with spikes and a face. Always drawn (the 🦠 emoji is small and dull on many phones).
  function drawGerm(ctx, x, y, size, ph) {
    var r = size * 0.36, sp = 8, t = (ph || 0);
    ctx.save(); ctx.translate(x, y);
    ctx.strokeStyle = '#1E7A4C'; ctx.lineWidth = Math.max(1.5, size * 0.06); ctx.lineCap = 'round';
    for (var k = 0; k < sp; k++) { var a = k / sp * 6.283 + t * 0.6; ctx.beginPath(); ctx.moveTo(Math.cos(a) * r * 0.8, Math.sin(a) * r * 0.8); ctx.lineTo(Math.cos(a) * r * 1.35, Math.sin(a) * r * 1.35); ctx.stroke();
      ctx.fillStyle = '#1E7A4C'; ctx.beginPath(); ctx.arc(Math.cos(a) * r * 1.38, Math.sin(a) * r * 1.38, size * 0.05, 0, 7); ctx.fill(); }
    ctx.fillStyle = '#3DBE6E'; ctx.beginPath(); ctx.arc(0, 0, r, 0, 7); ctx.fill(); ctx.stroke();
    ctx.fillStyle = '#14223D'; ctx.beginPath(); ctx.arc(-r * 0.35, -r * 0.15, r * 0.16, 0, 7); ctx.arc(r * 0.35, -r * 0.15, r * 0.16, 0, 7); ctx.fill();
    ctx.strokeStyle = '#14223D'; ctx.lineWidth = Math.max(1, size * 0.04); ctx.beginPath(); ctx.arc(0, r * 0.2, r * 0.32, 3.6, 5.8); ctx.stroke();  // frown
    ctx.restore();
  }
  // Soap bubble: a blue ring with a shine. Always drawn (the 🫧 emoji is pale and nearly invisible).
  function drawBubble(ctx, x, y, size) {
    var r = size * 0.42; ctx.save(); ctx.translate(x, y);
    var g = ctx.createRadialGradient(-r * 0.3, -r * 0.3, r * 0.1, 0, 0, r); g.addColorStop(0, 'rgba(255,255,255,0.95)'); g.addColorStop(0.55, 'rgba(120,180,255,0.45)'); g.addColorStop(1, 'rgba(31,95,204,0.75)');
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(0, 0, r, 0, 7); ctx.fill();
    ctx.strokeStyle = '#1F5FCC'; ctx.lineWidth = Math.max(1.5, size * 0.07); ctx.stroke();
    ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.ellipse(-r * 0.35, -r * 0.4, r * 0.22, r * 0.12, -0.6, 0, 7); ctx.fill();
    ctx.restore();
  }
  function drawCloud(ctx, x, y, size) {
    var r = size * 0.22; ctx.save(); ctx.translate(x, y); ctx.fillStyle = 'rgba(150,170,200,0.9)'; ctx.strokeStyle = '#505E75'; ctx.lineWidth = 1.5;
    ctx.beginPath(); ctx.arc(-r, r * 0.3, r, 0, 7); ctx.arc(r * 0.2, -r * 0.3, r * 1.2, 0, 7); ctx.arc(r * 1.3, r * 0.35, r * 0.9, 0, 7); ctx.fill(); ctx.restore();
  }
  function drawFace(ctx, x, y, size, sad) {
    var r = size * 0.42; ctx.save(); ctx.translate(x, y); ctx.fillStyle = '#FFCC4D'; ctx.strokeStyle = '#14223D'; ctx.lineWidth = Math.max(1, size * 0.06);
    ctx.beginPath(); ctx.arc(0, 0, r, 0, 7); ctx.fill(); ctx.stroke(); ctx.fillStyle = '#14223D';
    ctx.beginPath(); ctx.arc(-r * 0.35, -r * 0.2, r * 0.12, 0, 7); ctx.arc(r * 0.35, -r * 0.2, r * 0.12, 0, 7); ctx.fill();
    ctx.beginPath(); if (sad) ctx.arc(0, r * 0.55, r * 0.35, 3.6, 5.8); else ctx.arc(0, r * 0.05, r * 0.4, 0.4, 2.7); ctx.stroke(); ctx.restore();
  }
  var SHAPES = { '🦠': drawGerm, '🫧': drawBubble, '💨': drawCloud, '🙂': function (c, x, y, s) { drawFace(c, x, y, s); }, '😵': function (c, x, y, s) { drawFace(c, x, y, s, 1); } };
  var ALWAYS = { '🦠': 1, '🫧': 1 };
  // Does this phone draw the emoji on a canvas? Compare it with a character no font has (the "missing" box).
  var glyphCache = {}, missingSig = null;
  function sig(ch) {
    var cv = document.createElement('canvas'); cv.width = cv.height = 24; var c = cv.getContext('2d');
    c.font = '20' + EMOJI_FONT; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillStyle = '#000'; c.fillText(ch, 12, 12);
    var d = c.getImageData(0, 0, 24, 24).data, n = 0, h = 0; for (var i = 3; i < d.length; i += 4) if (d[i] > 20) { n++; h = (h * 31 + i + d[i - 3] + d[i - 2]) | 0; }
    return n + ':' + h;
  }
  function glyphOK(ch) {
    if (ch in glyphCache) return glyphCache[ch];
    var ok = true;
    try { if (missingSig === null) missingSig = sig('\uDB40\uDDEF'); var g = sig(ch); ok = g.split(':')[0] > 12 && g !== missingSig; } catch (e) { ok = true; }
    return (glyphCache[ch] = ok);
  }
  function emoji(ctx, ch, x, y, size) {
    if (ALWAYS[ch] || (SHAPES[ch] && !glyphOK(ch))) { SHAPES[ch](ctx, x, y, size); return; }
    if (!glyphOK(ch)) { ctx.fillStyle = css('--accent'); ctx.beginPath(); ctx.arc(x, y, size * 0.35, 0, 7); ctx.fill(); return; }  // last resort: a visible dot
    ctx.font = size + EMOJI_FONT; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(ch, x, y);
  }
  // Drawn mosquito (not an emoji): the 🦟 emoji is thin and grey, and some phones draw it faintly or not at all.
  function drawMosquito(ctx, x, y, ph, dir) {
    var dark = css('--ink'), hi = css('--hi');
    ctx.save(); ctx.translate(x, y); if (dir < 0) ctx.scale(-1, 1);
    ctx.fillStyle = isDark() ? 'rgba(255,255,255,0.14)' : 'rgba(194,58,43,0.16)'; ctx.beginPath(); ctx.arc(0, 0, 24, 0, 7); ctx.fill();  // soft halo so it shows on any background
    ctx.strokeStyle = dark; ctx.lineWidth = 1.6; ctx.lineCap = 'round';
    [-7, -1, 5].forEach(function (lx, k) {  // legs
      var sw = Math.sin(ph + k) * 2;
      ctx.beginPath(); ctx.moveTo(lx, 2); ctx.lineTo(lx - 4 + sw, 11); ctx.lineTo(lx - 7 + sw, 17); ctx.stroke();
    });
    var flap = Math.abs(Math.sin(ph * 4));  // wings flutter
    ctx.fillStyle = 'rgba(160,190,230,0.55)'; ctx.strokeStyle = dark; ctx.lineWidth = 1.2;
    [[-2, -1], [3, -1]].forEach(function (w, k) {
      ctx.save(); ctx.translate(w[0], w[1]); ctx.rotate(-0.5 - flap * 0.7 - k * 0.25);
      ctx.beginPath(); ctx.ellipse(0, -9, 4.5, 10, 0, 0, 7); ctx.fill(); ctx.stroke(); ctx.restore();
    });
    ctx.fillStyle = dark; ctx.beginPath(); ctx.ellipse(-7, 1, 9, 3.6, 0.12, 0, 7); ctx.fill();  // abdomen
    ctx.fillStyle = hi; [-11, -7, -3].forEach(function (bx) { ctx.fillRect(bx, -1.5, 1.6, 5); });  // stripes
    ctx.fillStyle = dark; ctx.beginPath(); ctx.ellipse(3, 0, 4.5, 4, 0, 0, 7); ctx.fill();  // thorax
    ctx.beginPath(); ctx.arc(9, -1, 3.2, 0, 7); ctx.fill();  // head
    ctx.lineWidth = 1.4; ctx.beginPath(); ctx.moveTo(11, 0); ctx.lineTo(20, 4); ctx.stroke();  // proboscis
    ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(10, -2, 1, 0, 7); ctx.fill();  // eye glint
    ctx.restore();
  }
  var CUR_LV = 1;
  function rrect(ctx, x, y, w, h, r) { ctx.beginPath(); if (ctx.roundRect) ctx.roundRect(x, y, w, h, r); else ctx.rect(x, y, w, h); ctx.fill(); }
  function pill(ctx, x, y, w, h) { ctx.beginPath(); if (ctx.roundRect) ctx.roundRect(x, y, w, h, h / 2); else ctx.rect(x, y, w, h); ctx.fill(); }
  function hud(ctx, W, left, right) {
    var dk = isDark(); ctx.font = '800 15px "Public Sans",system-ui,sans-serif'; ctx.textBaseline = 'middle';
    var lw = ctx.measureText(left).width, rw = ctx.measureText(right).width;
    ctx.fillStyle = dk ? 'rgba(0,0,0,0.35)' : 'rgba(255,255,255,0.8)'; pill(ctx, 6, 6, lw + 18, 26); pill(ctx, W - rw - 24, 6, rw + 18, 26);
    ctx.fillStyle = dk ? '#fff' : '#14223D'; ctx.textAlign = 'left'; ctx.fillText(left, 15, 19.5); ctx.textAlign = 'right'; ctx.fillText(right, W - 15, 19.5);
    ctx.font = '800 11px "Public Sans",system-ui,sans-serif'; var lt = 'LEVEL ' + CUR_LV, tw = ctx.measureText(lt).width;
    var ly = (lw + rw + tw + 90 > W) ? 38 : 8, lx = (ly > 8) ? 6 + (tw + 18) / 2 : W / 2;  // no room between the scores: tuck the level under them
    ctx.fillStyle = dk ? '#6FA3FF' : '#1F5FCC'; pill(ctx, lx - tw / 2 - 9, ly, tw + 18, 22); ctx.fillStyle = dk ? '#0C1322' : '#fff'; ctx.textAlign = 'center'; ctx.fillText(lt, lx, ly + 11.5);
  }
  // Bright scene colors for each game: [top, bottom] in light mode, then dark mode.
  var SCENES = {
    handwash: [['#D6F0FF', '#A9DDFF'], ['#1A4D7A', '#123A5E']], catcher: [['#CFEFFF', '#BDEBB4'], ['#1D4A78', '#1B5238']],
    heart: [['#FFE1EA', '#FFC2D3'], ['#632042', '#40152F']], mosquito: [['#E2F7D8', '#B8E7A6'], ['#215230', '#163B21']],
    dodge: [['#CDE9FF', '#FFE7B8'], ['#1F477A', '#4C3818']], snake: [['#DDF6E6', '#BCEBCD'], ['#1A4A35', '#123426']],
    stack: [['#FFF0CF', '#FFD9AE'], ['#553A16', '#3A280E']], breathe: [['#E2E4FF', '#C9F0EE'], ['#322F78', '#18504E']],
    sweep: [['#EAF2FF', '#CFE0FF'], ['#24396A', '#192A50']]
  };
  var CUR_ID = '';
  function isDark() { return document.documentElement.getAttribute('data-theme') === 'dark' || document.body.getAttribute('data-theme') === 'dark'; }
  function bg(ctx, W, H) {
    var sc = SCENES[CUR_ID], dk = isDark();
    if (!sc) { ctx.fillStyle = css('--card'); ctx.fillRect(0, 0, W, H); return; }
    var c2 = sc[dk ? 1 : 0], g = ctx.createLinearGradient(0, 0, 0, H); g.addColorStop(0, c2[0]); g.addColorStop(1, c2[1]);
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);  // opaque, so frames never pile up
    ctx.fillStyle = dk ? 'rgba(255,255,255,0.05)' : 'rgba(255,255,255,0.45)';  // soft light spots
    ctx.beginPath(); ctx.arc(W * 0.85, H * 0.12, Math.min(W, H) * 0.22, 0, 7); ctx.fill();
    ctx.beginPath(); ctx.arc(W * 0.1, H * 0.75, Math.min(W, H) * 0.16, 0, 7); ctx.fill();
  }
  function floaters() { var list = []; return { add: function (x, y, t, c) { list.push({ x: x, y: y, t: t, c: c || css('--lo'), a: 1 }); try { if (window.SaniviusSfx) window.SaniviusSfx(c === css('--hi') ? 'miss' : (c === css('--muted') ? '' : 'hit')); } catch (e) {} }, draw: function (ctx, dt) {
    list = list.filter(function (f) { f.y -= 40 * dt; f.a -= 1.4 * dt; return f.a > 0; });
    list.forEach(function (f) { ctx.globalAlpha = Math.max(0, f.a); ctx.fillStyle = f.c; ctx.font = '800 16px "Public Sans",system-ui,sans-serif'; ctx.textAlign = 'center'; ctx.fillText(f.t, f.x, f.y); });
    ctx.globalAlpha = 1; } }; }
  function rnd(a, b) { return a + Math.random() * (b - a); }

  var GAMES = {};

  // 1. Hand-wash hero: tap when the bubble fills the ring.
  GAMES.handwash = function (el, end, L) {
    var c = canvas(el, 340), ctx = c.ctx, W = c.W, H = c.H, t = 0, T = 30, score = 0, streak = 0, ph = 0, fl = floaters(), flash = 0, period = 1.3 / L.d, tol = 0.07 / Math.sqrt(L.d);
    function tap() {
      var r = (ph % period) / period; // 0..1
      var d = Math.abs(r - 0.8);
      if (d < tol) { streak++; score += 1 + Math.floor(streak / 5); fl.add(W / 2, H / 2 - 90, streak > 4 ? 'Perfect x' + streak : 'Perfect!'); flash = 0.3; }
      else if (d < tol * 2) { streak = 0; score += 1; fl.add(W / 2, H / 2 - 90, 'Good', css('--accent')); }
      else { streak = 0; fl.add(W / 2, H / 2 - 90, 'Too ' + (r < 0.8 ? 'early' : 'late'), css('--hi')); }
      ph = period * 0.95; // next bubble
    }
    on(c.cv, 'pointerdown', function (e) { e.preventDefault(); tap(); });
    on(window, 'keydown', function (e) { if (e.code === 'Space' || e.key === 'Enter') { e.preventDefault(); tap(); } });
    loop(function (dt) {
      t += dt; ph += dt; period = Math.max(0.8 / L.d, 1.3 / L.d - t / 60);
      bg(ctx, W, H); var cx = W / 2, cy = H / 2 + 10, R = 90;
      ctx.lineWidth = 6; ctx.strokeStyle = css('--accent'); ctx.globalAlpha = 0.35; ctx.beginPath(); ctx.arc(cx, cy, R, 0, 7); ctx.stroke(); ctx.globalAlpha = 1;
      var r = (ph % period) / period, rad = R * r / 0.8;
      ctx.fillStyle = flash > 0 ? 'rgba(38,115,74,0.35)' : 'rgba(120,190,230,0.35)'; ctx.beginPath(); ctx.arc(cx, cy, Math.min(rad, R * 1.3), 0, 7); ctx.fill();
      ctx.strokeStyle = 'rgba(80,160,210,0.8)'; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(cx, cy, Math.min(rad, R * 1.3), 0, 7); ctx.stroke();
      emoji(ctx, '🧼', cx, cy, 44); flash = Math.max(0, flash - dt);
      for (var k = 0; k < 6; k++) { var a = t * 1.5 + k; emoji(ctx, '🫧', cx + Math.cos(a) * (R + 24), cy + Math.sin(a * 1.3) * (R + 14), 16); }
      hud(ctx, W, 'Score ' + score, Math.max(0, Math.ceil(T - t)) + 's');
      ctx.fillStyle = css('--muted'); ctx.font = '600 13px "Public Sans",system-ui,sans-serif'; ctx.textAlign = 'center'; ctx.fillText('Tap when the bubble touches the ring', W / 2, H - 22);
      fl.draw(ctx, dt);
      if (t >= T) { end(score); return false; }
    });
  };

  // 2. Vitamin catcher: move the basket, catch fruit and water, miss the germs.
  GAMES.catcher = function (el, end, L) {
    var c = canvas(el, 380), ctx = c.ctx, W = c.W, H = c.H, x = W / 2, items = [], t = 0, T = 45, score = 0, lives = 3, spawn = 0, keys = {}, fl = floaters();
    var GOOD = ['🍎', '🥕', '💧', '🍊', '🫐', '🥦', '🍌'];
    on(c.cv, 'pointermove', function (e) { x = pos(c.cv, e).x; });
    on(c.cv, 'pointerdown', function (e) { x = pos(c.cv, e).x; });
    on(c.cv, 'touchmove', function (e) { e.preventDefault(); x = pos(c.cv, e).x; }, { passive: false });
    on(window, 'keydown', function (e) { keys[e.key] = 1; if (/Arrow/.test(e.key)) e.preventDefault(); });
    on(window, 'keyup', function (e) { keys[e.key] = 0; });
    loop(function (dt) {
      t += dt; spawn -= dt;
      if (keys.ArrowLeft) x -= 320 * dt; if (keys.ArrowRight) x += 320 * dt; x = Math.max(28, Math.min(W - 28, x));
      if (spawn <= 0) { var bad = Math.random() < 0.24 + 0.05 * L.lv; items.push({ x: rnd(20, W - 20), y: -20, v: (rnd(110, 160) + t * 4) * L.d, ch: bad ? '🦠' : GOOD[Math.floor(Math.random() * GOOD.length)], bad: bad, r: rnd(-1, 1) }); spawn = Math.max(0.3, (0.9 - t / 70) / Math.sqrt(L.d)); }
      bg(ctx, W, H);
      items = items.filter(function (it) {
        it.y += it.v * dt; it.r += dt;
        if (it.y > H - 54 && it.y < H - 20 && Math.abs(it.x - x) < 34) {
          if (it.bad) { lives--; fl.add(it.x, H - 70, 'Germ!', css('--hi')); } else { score++; fl.add(it.x, H - 70, '+1'); }
          return false;
        }
        if (it.y > H + 20) return false;
        ctx.save(); ctx.translate(it.x, it.y); ctx.rotate(Math.sin(it.r * 3) * 0.3); emoji(ctx, it.ch, 0, 0, 30); ctx.restore(); return true;
      });
      emoji(ctx, '🧺', x, H - 34, 46);
      hud(ctx, W, 'Caught ' + score, '❤️'.repeat(Math.max(0, lives)) + '  ' + Math.max(0, Math.ceil(T - t)) + 's');
      fl.draw(ctx, dt);
      if (t >= T || lives <= 0) { end(score); return false; }
    });
  };

  // 3. Heartbeat: tap on the beat to keep a steady rhythm.
  GAMES.heart = function (el, end, L) {
    var c = canvas(el, 300), ctx = c.ctx, W = c.W, H = c.H, t = 0, T = 30, score = 0, streak = 0, beat = 0.85 / (1 + 0.14 * (L.lv - 1)), tol = 0.09 / Math.sqrt(L.d), fl = floaters(), pts = [], pulse = 0;
    function nearest() { var k = Math.round(t / beat); return { k: k, d: t - k * beat }; }
    var hit = {};
    function tap() {
      var n = nearest();
      if (hit[n.k]) return; if (Math.abs(n.d) < tol) { hit[n.k] = 1; streak++; score += streak > 3 ? 2 : 1; fl.add(W / 2, 70, streak > 3 ? 'In rhythm x' + streak : 'On beat!'); pulse = 1; }
      else { streak = 0; fl.add(W / 2, 70, 'Off beat', css('--hi')); }
    }
    on(c.cv, 'pointerdown', function (e) { e.preventDefault(); tap(); });
    on(window, 'keydown', function (e) { if (e.code === 'Space' || e.key === 'Enter') { e.preventDefault(); tap(); } });
    loop(function (dt) {
      t += dt; pulse = Math.max(0, pulse - dt * 3);
      bg(ctx, W, H);
      var mid = H / 2 + 20, cx = W / 2;
      ctx.strokeStyle = css('--hi'); ctx.lineWidth = 3; ctx.beginPath();
      for (var px = 0; px <= W; px += 3) {
        var tt = t + (px - cx) / 160, ph = ((tt % beat) + beat) % beat, y = mid;
        if (ph < 0.04) y = mid - ph / 0.04 * 70; else if (ph < 0.08) y = mid - 70 + (ph - 0.04) / 0.04 * 100; else if (ph < 0.12) y = mid + 30 - (ph - 0.08) / 0.04 * 30;
        px ? ctx.lineTo(px, y) : ctx.moveTo(px, y);
      }
      ctx.stroke();
      ctx.strokeStyle = css('--muted'); ctx.setLineDash([4, 5]); ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(cx, 40); ctx.lineTo(cx, H - 30); ctx.stroke(); ctx.setLineDash([]);
      emoji(ctx, '❤️', cx, mid - 100 + 0, 30 + pulse * 16);
      hud(ctx, W, 'Score ' + score, Math.max(0, Math.ceil(T - t)) + 's');
      ctx.fillStyle = css('--muted'); ctx.font = '600 13px "Public Sans",system-ui,sans-serif'; ctx.textAlign = 'center'; ctx.fillText('Tap as each beat crosses the line', W / 2, H - 18);
      fl.draw(ctx, dt);
      if (t >= T) { end(score); return false; }
    });
  };

  // 4. Mosquito swat: tap the mosquitoes before they bite.
  GAMES.mosquito = function (el, end, L) {
    var c = canvas(el, 360), ctx = c.ctx, W = c.W, H = c.H, t = 0, T = 30, score = 0, bugs = [], splats = [], fl = floaters(), spawn = 0;
    on(c.cv, 'pointerdown', function (e) {
      e.preventDefault(); var p = pos(c.cv, e), hit = false;
      bugs = bugs.filter(function (b) { if (!hit && Math.hypot(b.x - p.x, b.y - p.y) < 30) { hit = true; score++; splats.push({ x: b.x, y: b.y, a: 1 }); fl.add(b.x, b.y - 20, '+1'); return false; } return true; });
      if (!hit) fl.add(p.x, p.y - 16, 'Miss', css('--muted'));
    });
    loop(function (dt) {
      t += dt; spawn -= dt;
      if (spawn <= 0 && bugs.length < 3 + L.lv + Math.floor(t / 8)) { bugs.push({ x: rnd(30, W - 30), y: rnd(50, H - 30), vx: rnd(-1, 1), vy: rnd(-1, 1), ph: Math.random() * 6 }); spawn = 0.5; }
      bg(ctx, W, H);
      splats = splats.filter(function (s) { s.a -= dt; ctx.globalAlpha = Math.max(0, s.a); emoji(ctx, '💥', s.x, s.y, 30); ctx.globalAlpha = 1; return s.a > 0; });
      var sp = (90 + t * 4) * L.d;
      bugs.forEach(function (b) {
        b.ph += dt * 6; b.vx += rnd(-2, 2) * dt; b.vy += rnd(-2, 2) * dt; var m = Math.hypot(b.vx, b.vy) || 1; b.vx /= m; b.vy /= m;
        b.x += b.vx * sp * dt; b.y += b.vy * sp * dt;
        if (b.x < 20 || b.x > W - 20) b.vx *= -1; if (b.y < 44 || b.y > H - 20) b.vy *= -1;
        b.x = Math.max(20, Math.min(W - 20, b.x)); b.y = Math.max(44, Math.min(H - 20, b.y));
        drawMosquito(ctx, b.x, b.y + Math.sin(b.ph) * 3, b.ph, b.vx);
      });
      hud(ctx, W, 'Swatted ' + score, Math.max(0, Math.ceil(T - t)) + 's');
      fl.draw(ctx, dt);
      if (t >= T) { end(score); return false; }
    });
  };

  // 5. Sneeze dodge: jump over sneeze clouds.
  GAMES.dodge = function (el, end, L) {
    var c = canvas(el, 300), ctx = c.ctx, W = c.W, H = c.H, ground = H - 50, y = ground, vy = 0, t = 0, obs = [], spawn = 1.2, score = 0, speed = 220, dead = 0, fl = floaters();
    function jump() { if (y >= ground - 1) vy = -560; }
    on(c.cv, 'pointerdown', function (e) { e.preventDefault(); jump(); });
    on(window, 'keydown', function (e) { if (e.code === 'Space' || e.key === 'ArrowUp') { e.preventDefault(); jump(); } });
    loop(function (dt) {
      if (dead) { dead -= dt; if (dead <= 0) { end(score); return false; } }
      else {
        t += dt; speed = (220 + t * 9) * (0.85 + 0.15 * L.d); spawn -= dt;
        vy += 1500 * dt; y = Math.min(ground, y + vy * dt);
        if (spawn <= 0) { obs.push({ x: W + 20, big: Math.random() < 0.2 + 0.08 * L.lv }); spawn = Math.max(0.55, rnd(0.9, 1.6) / Math.sqrt(L.d) - Math.min(0.4, t / 80)); }
      }
      bg(ctx, W, H);
      ctx.fillStyle = 'rgba(31,95,204,0.25)'; ctx.fillRect(0, ground + 22, W, 3);
      obs = obs.filter(function (o) {
        if (!dead) o.x -= speed * dt;
        var s = o.big ? 40 : 30; emoji(ctx, '💨', o.x, ground + 6 - (o.big ? 6 : 0), s);
        if (!dead && Math.abs(o.x - 60) < (o.big ? 26 : 20) && y > ground - (o.big ? 34 : 26)) { dead = 1; fl.add(60, ground - 50, 'Achoo!', css('--hi')); }
        if (!o.passed && o.x < 40) { o.passed = true; if (!dead) { score++; } }
        return o.x > -40;
      });
      emoji(ctx, dead ? '🤧' : '🏃', 60, y, 40);
      hud(ctx, W, 'Dodged ' + score, dead ? '' : 'Tap to jump');
      fl.draw(ctx, dt);
    });
  };

  // 6. Germ snake: eat soap bubbles, don't hit the walls or yourself.
  GAMES.snake = function (el, end, L) {
    var N = 12, c = canvas(el, 0), W = c.W; c = canvas(el, W), W = c.W;
    var walls = [], ready = 2.4, ctx = c.ctx, cell = W / N, snake = [{ x: 6, y: 6 }, { x: 5, y: 6 }, { x: 4, y: 6 }], dir = { x: 1, y: 0 }, next = dir, food = place(), acc = 0, step = 0.18 / Math.pow(L.d, 0.6), score = 0, over = 0;
    function blocked(p) { return walls.some(function (w) { return w.x === p.x && w.y === p.y; }); }
    function place() { var p; do { p = { x: Math.floor(Math.random() * N), y: Math.floor(Math.random() * N) }; } while ((snake && snake.some(function (s) { return s.x === p.x && s.y === p.y; })) || blocked(p)); return p; }
    function turn(dx, dy) { if (dx === -dir.x && dy === -dir.y) return; next = { x: dx, y: dy }; }
    on(window, 'keydown', function (e) { var m = { ArrowUp: [0, -1], ArrowDown: [0, 1], ArrowLeft: [-1, 0], ArrowRight: [1, 0] }[e.key]; if (m) { e.preventDefault(); turn(m[0], m[1]); } });
    var sx = 0, sy = 0;
    on(c.cv, 'touchstart', function (e) { sx = e.touches[0].clientX; sy = e.touches[0].clientY; }, { passive: true });
    on(c.cv, 'touchmove', function (e) { e.preventDefault(); }, { passive: false });
    on(c.cv, 'touchend', function (e) { var dx = e.changedTouches[0].clientX - sx, dy = e.changedTouches[0].clientY - sy; if (Math.max(Math.abs(dx), Math.abs(dy)) < 20) return; Math.abs(dx) > Math.abs(dy) ? turn(dx > 0 ? 1 : -1, 0) : turn(0, dy > 0 ? 1 : -1); });
    on(c.cv, 'mousedown', function (e) { var p = pos(c.cv, e), h = snake[0], hx = (h.x + 0.5) * cell, hy = (h.y + 0.5) * cell, dx = p.x - hx, dy = p.y - hy; Math.abs(dx) > Math.abs(dy) ? turn(dx > 0 ? 1 : -1, 0) : turn(0, dy > 0 ? 1 : -1); });
    for (var wk = 0; wk < (L.lv - 1) * 3; wk++) { var wp = { x: Math.floor(Math.random() * N), y: Math.floor(Math.random() * N) }; if (Math.abs(wp.y - 6) > 1 && !blocked(wp)) walls.push(wp); }  // germ walls from level 2
    if (blocked(food)) food = place();
    loop(function (dt) {
      if (over) { over -= dt; if (over <= 0) { end(score); return false; } }
      else if (ready > 0) { ready -= dt; if (next !== dir) ready = 0; }  // short countdown so players can get set (a swipe starts at once)
      else {
        acc += dt;
        while (acc >= step) {
          acc -= step; dir = next; var h = { x: snake[0].x + dir.x, y: snake[0].y + dir.y };
          if (h.x < 0 || h.y < 0 || h.x >= N || h.y >= N || blocked(h) || snake.some(function (s) { return s.x === h.x && s.y === h.y; })) { over = 1; break; }
          snake.unshift(h);
          if (h.x === food.x && h.y === food.y) { score++; food = place(); step = Math.max(0.08, step - 0.006); } else snake.pop();
        }
      }
      bg(ctx, W, W);
      ctx.fillStyle = 'rgba(31,95,204,0.06)'; for (var i = 0; i < N; i++) for (var j = (i % 2); j < N; j += 2) ctx.fillRect(i * cell, j * cell, cell, cell);
      walls.forEach(function (w) { drawGerm(ctx, (w.x + 0.5) * cell, (w.y + 0.5) * cell, cell * 0.95, acc * 3); });
      drawBubble(ctx, (food.x + 0.5) * cell, (food.y + 0.5) * cell, cell * (0.95 + Math.sin(performance.now() / 200) * 0.08));
      snake.forEach(function (s, k) {
        ctx.fillStyle = k ? 'rgba(46,170,98,' + (1 - k / snake.length * 0.4) + ')' : '#2EAA62';
        var p = 2, r = cell / 3; ctx.beginPath(); if (ctx.roundRect) ctx.roundRect(s.x * cell + p, s.y * cell + p, cell - 2 * p, cell - 2 * p, r); else ctx.rect(s.x * cell + p, s.y * cell + p, cell - 2 * p, cell - 2 * p); ctx.fill();
      });
      var hd = snake[0]; drawFace(ctx, (hd.x + 0.5) * cell, (hd.y + 0.5) * cell, cell * 0.85, over);
      hud(ctx, W, 'Bubbles ' + score, 'Swipe to turn');
      if (ready > 0) { var dk = isDark(); ctx.fillStyle = dk ? 'rgba(0,0,0,0.45)' : 'rgba(255,255,255,0.75)'; pill(ctx, W / 2 - 90, W * 0.22 - 34, 180, 68);
        ctx.fillStyle = dk ? '#fff' : '#14223D'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.font = '800 30px "Public Sans",system-ui,sans-serif'; ctx.fillText(String(Math.ceil(ready / 0.8)), W / 2, W * 0.22 - 8);
        ctx.font = '700 13px "Public Sans",system-ui,sans-serif'; ctx.fillText('Swipe to steer', W / 2, W * 0.22 + 20); }
    });
  };

  // 7. First-aid stack: falling-block puzzle. Fit the kit pieces together and fill whole rows to clear them.
  GAMES.stack = function (el, end, L) {
    var COLS = 10, ROWS = 16, T = 120;
    var c = canvas(el, 0), W = c.W, cell = Math.floor((W - 92) / COLS);  // size the board to the width, then make the canvas just tall enough
    c = canvas(el, cell * ROWS + 52); W = c.W; var ctx = c.ctx, H = c.H, bw = cell * COLS, bx = 8, by = H - 8 - cell * ROWS;
    // Seven kit pieces: shape cells, color, name.
    var P = [
      [[[0, 1], [1, 1], [2, 1], [3, 1]], '#2F80ED'], [[[0, 0], [1, 0], [0, 1], [1, 1]], '#F2B705'], [[[1, 0], [0, 1], [1, 1], [2, 1]], '#9B51E0'],
      [[[1, 0], [2, 0], [0, 1], [1, 1]], '#27AE60'], [[[0, 0], [1, 0], [1, 1], [2, 1]], '#E5484D'], [[[0, 0], [0, 1], [1, 1], [2, 1]], '#1F5FCC'], [[[2, 0], [0, 1], [1, 1], [2, 1]], '#F2994A']
    ];
    var grid = []; for (var r = 0; r < ROWS; r++) grid.push(new Array(COLS).fill(null));
    var bag = [], cur = null, nxt = null, t = 0, fall = 0, gap = 0.85 / L.d, rows = 0, over = 0, fl = floaters(), flash = [], pts = 0;
    function draw7() { if (!bag.length) { bag = [0, 1, 2, 3, 4, 5, 6]; for (var i = 6; i > 0; i--) { var j = Math.floor(Math.random() * (i + 1)), tmp = bag[i]; bag[i] = bag[j]; bag[j] = tmp; } } return bag.pop(); }
    function make(k) { return { k: k, cells: P[k][0].map(function (p) { return p.slice(); }), x: 3, y: 0, col: P[k][1] }; }
    function fits(cells, x, y) { return cells.every(function (p) { var cx = p[0] + x, cy = p[1] + y; return cx >= 0 && cx < COLS && cy < ROWS && (cy < 0 || !grid[cy][cx]); }); }
    function spawn() { cur = nxt ? nxt : make(draw7()); nxt = make(draw7()); if (!fits(cur.cells, cur.x, cur.y)) { over = 1.4; fl.add(W / 2, H / 2, 'Kit full!', css('--hi')); } }
    function move(dx) { if (!over && cur && fits(cur.cells, cur.x + dx, cur.y)) { cur.x += dx; } }
    function rotate() {
      if (over || !cur || cur.k === 1) return;
      var mx = Math.max.apply(null, cur.cells.map(function (p) { return p[0]; })), my = Math.max.apply(null, cur.cells.map(function (p) { return p[1]; })), n = Math.max(mx, my);
      var rc = cur.cells.map(function (p) { return [n - p[1], p[0]]; });
      [0, -1, 1, -2, 2].some(function (kick) { if (fits(rc, cur.x + kick, cur.y)) { cur.cells = rc; cur.x += kick; return true; } return false; });
    }
    function lock() {
      cur.cells.forEach(function (p) { var cy = p[1] + cur.y; if (cy >= 0) grid[cy][p[0] + cur.x] = cur.col; });
      var cleared = 0;
      for (var r = ROWS - 1; r >= 0; r--) { if (grid[r].every(Boolean)) { grid.splice(r, 1); grid.unshift(new Array(COLS).fill(null)); cleared++; flash.push({ r: r + cleared - 1, a: 1 }); r++; } }
      if (cleared) { rows += cleared; gap = Math.max(0.12, gap * Math.pow(0.94, cleared)); fl.add(bx + bw / 2, by + cell * 4, cleared > 1 ? cleared + ' rows! 🎉' : 'Row cleared!'); }
      spawn();
    }
    function down() { if (over || !cur) return; if (fits(cur.cells, cur.x, cur.y + 1)) cur.y++; else lock(); fall = 0; }
    function drop() { if (over || !cur) return; while (fits(cur.cells, cur.x, cur.y + 1)) cur.y++; lock(); fall = 0; }
    spawn();
    // Touch: drag sideways to move, tap to turn, flick down to drop. Keys: arrows, space. Buttons below the board.
    var sx = 0, sy = 0, lx = 0, moved = false, t0 = 0, down0 = false;
    on(c.cv, 'pointerdown', function (e) { e.preventDefault(); var p = pos(c.cv, e); sx = lx = p.x; sy = p.y; moved = false; t0 = performance.now(); down0 = true; });
    on(c.cv, 'pointermove', function (e) { if (!down0) return; var p = pos(c.cv, e); while (p.x - lx > cell * 0.9) { move(1); lx += cell * 0.9; moved = true; } while (lx - p.x > cell * 0.9) { move(-1); lx -= cell * 0.9; moved = true; } });
    on(c.cv, 'pointerup', function (e) { if (!down0) return; down0 = false; var p = pos(c.cv, e), dy = p.y - sy, dtm = performance.now() - t0;
      if (dy > cell * 2.5 && dy > Math.abs(p.x - sx)) drop(); else if (!moved && Math.abs(p.x - sx) < 10 && dtm < 400) rotate(); });
    on(c.cv, 'touchmove', function (e) { e.preventDefault(); }, { passive: false });
    on(window, 'keydown', function (e) { var k = e.key; if (k === 'ArrowLeft') move(-1); else if (k === 'ArrowRight') move(1); else if (k === 'ArrowUp') rotate(); else if (k === 'ArrowDown') down(); else if (e.code === 'Space') drop(); else return; e.preventDefault(); });
    var pad = document.createElement('div'); pad.className = 'ag-pad';
    [['◀', 'Move left', function () { move(-1); }], ['⟳', 'Turn', rotate], ['▼', 'Drop', drop], ['▶', 'Move right', function () { move(1); }]].forEach(function (b) {
      var btn = document.createElement('button'); btn.type = 'button'; btn.textContent = b[0]; btn.setAttribute('aria-label', b[1]);
      on(btn, 'pointerdown', function (e) { e.preventDefault(); b[2](); }); on(btn, 'click', function (e) { if (e.detail === 0) b[2](); });  // keyboard Enter
      pad.appendChild(btn);
    });
    el.appendChild(pad);
    function block(x, y, s, col, a) {
      ctx.globalAlpha = a == null ? 1 : a; ctx.fillStyle = col; ctx.beginPath(); if (ctx.roundRect) ctx.roundRect(x + 1, y + 1, s - 2, s - 2, s * 0.22); else ctx.rect(x + 1, y + 1, s - 2, s - 2); ctx.fill();
      ctx.fillStyle = 'rgba(255,255,255,0.28)'; ctx.fillRect(x + 3, y + 3, s - 6, s * 0.22);  // shine
      ctx.fillStyle = 'rgba(255,255,255,0.92)'; var k = s * 0.13, m = s * 0.36; ctx.fillRect(x + s / 2 - k / 2, y + s / 2 - m / 2, k, m); ctx.fillRect(x + s / 2 - m / 2, y + s / 2 - k / 2, m, k);  // first-aid cross
      ctx.globalAlpha = 1;
    }
    loop(function (dt) {
      if (over) { over -= dt; if (over <= 0) { end(rows); return false; } }
      else { t += dt; fall += dt; if (fall >= gap) down(); if (t >= T) { over = 0.8; fl.add(W / 2, H / 2, 'Time!'); } }
      bg(ctx, W, H);
      var dk = isDark();
      ctx.fillStyle = dk ? 'rgba(0,0,0,0.35)' : 'rgba(255,255,255,0.65)'; rrect(ctx, bx - 4, by - 4, bw + 8, cell * ROWS + 8, 12);
      ctx.fillStyle = dk ? 'rgba(255,255,255,0.04)' : 'rgba(20,34,61,0.04)';
      for (var r = 0; r < ROWS; r++) for (var q = (r % 2); q < COLS; q += 2) ctx.fillRect(bx + q * cell, by + r * cell, cell, cell);
      for (r = 0; r < ROWS; r++) for (q = 0; q < COLS; q++) if (grid[r][q]) block(bx + q * cell, by + r * cell, cell, grid[r][q]);
      flash = flash.filter(function (f) { f.a -= dt * 2.5; ctx.fillStyle = 'rgba(255,255,255,' + Math.max(0, f.a) + ')'; ctx.fillRect(bx, by + f.r * cell, bw, cell); return f.a > 0; });
      if (cur && !over) {
        var gy = cur.y; while (fits(cur.cells, cur.x, gy + 1)) gy++;  // ghost shows where it lands
        cur.cells.forEach(function (p) { if (p[1] + gy >= 0) { ctx.strokeStyle = cur.col; ctx.lineWidth = 2; ctx.globalAlpha = 0.5; ctx.strokeRect(bx + (p[0] + cur.x) * cell + 3, by + (p[1] + gy) * cell + 3, cell - 6, cell - 6); ctx.globalAlpha = 1; } });
        cur.cells.forEach(function (p) { if (p[1] + cur.y >= 0) block(bx + (p[0] + cur.x) * cell, by + (p[1] + cur.y) * cell, cell, cur.col); });
      }
      // Side panel: next piece and rows.
      var px = bx + bw + 12, pw = W - px - 6, s2 = Math.min(18, pw / 4.5);
      ctx.fillStyle = dk ? 'rgba(0,0,0,0.35)' : 'rgba(255,255,255,0.75)'; rrect(ctx, px, by, pw, 86, 12);
      ctx.fillStyle = dk ? '#fff' : '#14223D'; ctx.font = '800 12px "Public Sans",system-ui,sans-serif'; ctx.textAlign = 'center'; ctx.textBaseline = 'top'; ctx.fillText('Next', px + pw / 2, by + 8);
      if (nxt) nxt.cells.forEach(function (p) { block(px + pw / 2 - s2 * 2 + p[0] * s2 + (nxt.k === 1 ? s2 : 0), by + 30 + p[1] * s2 + (nxt.k === 0 ? -s2 / 2 : 0), s2, nxt.col); });
      hud(ctx, W, 'Rows ' + rows, Math.max(0, Math.ceil(T - t)) + 's');
      fl.draw(ctx, dt);
    });
  };

  // 8. Calm breathing: hold while the circle grows, let go while it shrinks.
  GAMES.breathe = function (el, end, L) {
    var c = canvas(el, 360), ctx = c.ctx, W = c.W, H = c.H, t = 0, cycles = 2 + L.lv, P = 4 + Math.floor((L.lv - 1) / 2), holding = false, good = 0, total = 0;
    var PH = [['Breathe in', true], ['Hold', true], ['Breathe out', false], ['Hold', false]];
    on(c.cv, 'pointerdown', function (e) { e.preventDefault(); holding = true; });
    on(window, 'pointerup', function () { holding = false; });
    on(window, 'keydown', function (e) { if (e.code === 'Space') { e.preventDefault(); holding = true; } });
    on(window, 'keyup', function (e) { if (e.code === 'Space') holding = false; });
    loop(function (dt) {
      t += dt; var k = Math.floor(t / P) % 4, f = (t % P) / P, phase = PH[k];
      if (t > 0.6) { total += dt; if (holding === phase[1]) good += dt; }
      var s = k === 0 ? f : k === 1 ? 1 : k === 2 ? 1 - f : 0;
      bg(ctx, W, H); var cx = W / 2, cy = H / 2 + 10, R = 50 + s * 80;
      var g = ctx.createRadialGradient(cx, cy, 10, cx, cy, R); g.addColorStop(0, 'rgba(31,95,204,0.55)'); g.addColorStop(1, 'rgba(31,95,204,0.08)');
      ctx.fillStyle = g; ctx.beginPath(); ctx.arc(cx, cy, R, 0, 7); ctx.fill();
      ctx.strokeStyle = holding === phase[1] ? css('--lo') : css('--muted'); ctx.lineWidth = 4; ctx.beginPath(); ctx.arc(cx, cy, R, -Math.PI / 2, -Math.PI / 2 + f * Math.PI * 2); ctx.stroke();
      ctx.fillStyle = css('--ink'); ctx.font = '700 20px "Public Sans",system-ui,sans-serif'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(phase[0], cx, cy);
      ctx.font = '600 13px "Public Sans",system-ui,sans-serif'; ctx.fillStyle = css('--muted'); ctx.fillText(phase[1] ? 'Hold your finger down' : 'Let go', cx, cy + 26);
      hud(ctx, W, 'Calm ' + (total ? Math.round(100 * good / total) : 100) + '%', 'Round ' + Math.min(cycles, Math.floor(t / (P * 4)) + 1) + ' of ' + cycles);
      if (t >= cycles * P * 4) { end(Math.round(100 * good / Math.max(1, total))); return false; }
    });
  };

  // 9. Word scramble: tap the letters in order to spell a health word.
  GAMES.scramble = function (el, end, L) {
    var WORDS = ['VACCINE', 'IMMUNE', 'HYDRATE', 'WELLNESS', 'PHARMACY', 'VITAMIN', 'FEVER', 'PULSE', 'SLEEP', 'STRETCH', 'HEALTHY', 'NURSE', 'SOAP', 'HEART', 'LUNGS', 'DOCTOR', 'RECALL', 'OUTBREAK'];
    var maxLen = [0, 5, 6, 7, 8, 99][L.lv], minLen = L.lv >= 4 ? 6 : 0, order = WORDS.filter(function (w) { return w.length <= maxLen && w.length >= minLen; }).sort(function () { return Math.random() - 0.5; }), wi = 0, built = '', used = [], score = 0, T = [0, 60, 60, 55, 50, 45][L.lv], t0 = Date.now(), timer;
    el.innerHTML = '<div class="ag-ws"><div class="ag-hud"><span id="ws-s">Solved 0</span><span id="ws-t">' + T + 's</span></div><div class="ag-built" id="ws-b" aria-live="polite"></div><div class="ag-tiles" id="ws-tiles"></div><div class="ag-row"><button type="button" class="chip" id="ws-undo">Undo</button><button type="button" class="chip" id="ws-skip">Skip</button></div></div>';
    var tilesEl = el.querySelector('#ws-tiles'), bEl = el.querySelector('#ws-b');
    function render() {
      var w = order[wi % order.length];
      bEl.innerHTML = w.split('').map(function (_, k) { return '<span class="ag-slot' + (built[k] ? ' on' : '') + '">' + (built[k] || '') + '</span>'; }).join('');
      tilesEl.innerHTML = (render.mix = render.mix || w.split('').sort(function () { return Math.random() - 0.5; })).map(function (ch, k) { return '<button type="button" class="ag-tile' + (used.indexOf(k) >= 0 ? ' used' : '') + '" data-k="' + k + '" style="animation-delay:' + (k * 40) + 'ms"' + (used.indexOf(k) >= 0 ? ' disabled' : '') + ' aria-label="Letter ' + ch + '">' + ch + '</button>'; }).join('');
    }
    function nextWord() { wi++; built = ''; used = []; render.mix = null; render(); }
    tilesEl.addEventListener('click', function (e) {
      var b = e.target.closest('.ag-tile'); if (!b || b.disabled) return; var k = +b.dataset.k, w = order[wi % order.length];
      built += render.mix[k]; used.push(k);
      if (built.length === w.length) {
        if (built === w) { score++; el.querySelector('#ws-s').textContent = 'Solved ' + score; bEl.classList.add('win'); setTimeout(function () { bEl.classList.remove('win'); nextWord(); }, 450); render(); return; }
        bEl.classList.add('shake'); setTimeout(function () { bEl.classList.remove('shake'); built = ''; used = []; render(); }, 400);
      }
      render();
    });
    el.querySelector('#ws-undo').onclick = function () { if (!used.length) return; used.pop(); built = built.slice(0, -1); render(); };
    el.querySelector('#ws-skip').onclick = nextWord;
    render();
    timer = setInterval(function () { var left = T - Math.floor((Date.now() - t0) / 1000); var te = el.querySelector('#ws-t'); if (te) te.textContent = Math.max(0, left) + 's'; if (left <= 0) { clearInterval(timer); end(score); } }, 250);
    stopFns.push(function () { clearInterval(timer); });
  };

  // 10. Clean sweep: wipe the counter clean before time runs out.
  GAMES.sweep = function (el, end, L) {
    var c = canvas(el, 340), ctx = c.ctx, W = c.W, H = c.H, T = Math.round(17 - 2 * L.lv), t = 0, down = false, last = null, pct = 0, check = 0;
    var dirt = document.createElement('canvas'), dpr = c.cv.width / W; dirt.width = c.cv.width; dirt.height = c.cv.height; var dx = dirt.getContext('2d'); dx.scale(dpr, dpr);
    dx.fillStyle = 'rgba(120,110,70,0.85)'; dx.fillRect(0, 0, W, H);
    for (var k = 0; k < 18 + 8 * L.lv; k++) { emoji(dx, Math.random() < 0.6 ? '🦠' : '🟤', rnd(20, W - 20), rnd(40, H - 20), rnd(18, 34)); }
    dx.globalCompositeOperation = 'destination-out'; dx.lineCap = 'round'; dx.lineJoin = 'round'; dx.lineWidth = 50 - 4 * L.lv;
    function wipe(p) { dx.beginPath(); dx.moveTo((last || p).x, (last || p).y); dx.lineTo(p.x, p.y); dx.stroke(); last = p; }
    on(c.cv, 'pointerdown', function (e) { e.preventDefault(); down = true; last = null; wipe(pos(c.cv, e)); });
    on(c.cv, 'pointermove', function (e) { if (down) wipe(pos(c.cv, e)); });
    on(window, 'pointerup', function () { down = false; last = null; });
    on(c.cv, 'touchmove', function (e) { e.preventDefault(); }, { passive: false });
    loop(function (dt) {
      t += dt; check -= dt;
      if (check <= 0) { check = 0.3; var d = dx.getImageData(0, 0, dirt.width, dirt.height).data, n = 0, m = 0; for (var i = 3; i < d.length; i += 4 * 97) { m++; if (d[i] < 40) n++; } pct = Math.round(100 * n / m); }
      bg(ctx, W, H); ctx.fillStyle = 'rgba(255,255,255,0.6)'; ctx.fillRect(0, 0, W, H);
      emoji(ctx, '✨', W / 2, H / 2, 60);
      ctx.drawImage(dirt, 0, 0, W, H);
      hud(ctx, W, 'Clean ' + pct + '%', Math.max(0, Math.ceil(T - t)) + 's');
      if (t >= T || pct >= 98) { end(pct); return false; }
    });
  };

  window.SaniviusArcade = {
    list: [
      ['handwash', '🧼', 'Hand-wash hero', 'Tap when the bubble meets the ring', 'pts', 1],
      ['catcher', '🧺', 'Vitamin catcher', 'Catch fruit and water, dodge germs', 'caught', 1],
      ['heart', '❤️', 'Heartbeat', 'Tap in rhythm with the pulse', 'pts', 1],
      ['mosquito', '🦟', 'Mosquito swat', 'Swat them before they bite', 'swatted', 1],
      ['dodge', '🏃', 'Sneeze dodge', 'Jump over sneeze clouds', 'dodged', 1],
      ['snake', '🐍', 'Germ snake', 'Eat soap bubbles, avoid the walls', 'bubbles', 0.5],
      ['stack', '🩹', 'First-aid stack', 'Stack the kit as high as you can', 'boxes', 0.5],
      ['breathe', '🫁', 'Calm breathing', 'A calming 48-second breathing game', '% calm', 10],
      ['scramble', '🔤', 'Word scramble', 'Unscramble health words', 'words', 0.5],
      ['sweep', '🧽', 'Clean sweep', 'Wipe the counter clean in 15 seconds', '% clean', 10]
    ],
    start: function (id, el, onEnd, lv) { stopAll(); lv = Math.max(1, Math.min(5, lv || 1)); CUR_LV = lv; CUR_ID = id; GAMES[id](el, function (score) { stopAll(); onEnd(score); }, { lv: lv, d: 1 + 0.3 * (lv - 1) }); },
    stop: stopAll
  };
})();
