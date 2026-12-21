/* Sanivius lobby display: a full-screen, auto-rotating health and safety screen for waiting rooms and lobbies.
   display.html?state=Texas&name=Riverside%20Clinic&theme=dark&speed=15   (no state: the setup page)
   Data: the site's own news.json, widget.json and grades.json (refreshed every 10 minutes) and live National Weather
   Service alerts. Nothing about viewers is collected. */
(function () {
  'use strict';
  var STATES = { 'Alabama': 'AL', 'Alaska': 'AK', 'Arizona': 'AZ', 'Arkansas': 'AR', 'California': 'CA', 'Colorado': 'CO', 'Connecticut': 'CT', 'Delaware': 'DE', 'District of Columbia': 'DC',
    'Florida': 'FL', 'Georgia': 'GA', 'Hawaii': 'HI', 'Idaho': 'ID', 'Illinois': 'IL', 'Indiana': 'IN', 'Iowa': 'IA', 'Kansas': 'KS', 'Kentucky': 'KY', 'Louisiana': 'LA', 'Maine': 'ME',
    'Maryland': 'MD', 'Massachusetts': 'MA', 'Michigan': 'MI', 'Minnesota': 'MN', 'Mississippi': 'MS', 'Missouri': 'MO', 'Montana': 'MT', 'Nebraska': 'NE', 'Nevada': 'NV', 'New Hampshire': 'NH',
    'New Jersey': 'NJ', 'New Mexico': 'NM', 'New York': 'NY', 'North Carolina': 'NC', 'North Dakota': 'ND', 'Ohio': 'OH', 'Oklahoma': 'OK', 'Oregon': 'OR', 'Pennsylvania': 'PA', 'Puerto Rico': 'PR',
    'Rhode Island': 'RI', 'South Carolina': 'SC', 'South Dakota': 'SD', 'Tennessee': 'TN', 'Texas': 'TX', 'Utah': 'UT', 'Vermont': 'VT', 'Virginia': 'VA', 'Washington': 'WA', 'West Virginia': 'WV',
    'Wisconsin': 'WI', 'Wyoming': 'WY' };
  var NAMES = Object.keys(STATES);
  var OUT = { rise: ['Rising', 'up'], may_rise: ['May rise', 'up'], peak: ['Peaking', 'up'], steady: ['Steady', 'steady'], ease: ['Easing', 'down'] };
  var GWORD = { A: 'Calm', B: 'Low', C: 'Moderate', D: 'High', F: 'Very high' };
  var KIND_IC = { 'Outbreak notice': '🦠', 'Natural hazard': '⛈️', 'Recall': '🔁', 'Drug and device safety': '💊', 'Care access': '🏥', 'Public safety': '🚨', 'Scam and fraud': '⚠️' };
  var ALERT_KINDS = ['Outbreak notice', 'Natural hazard', 'Recall', 'Drug and device safety', 'Care access', 'Public safety', 'Scam and fraud'];
  var $ = function (id) { return document.getElementById(id); };
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function slug(s) { return String(s).toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, ''); }
  function param(k) { return new URLSearchParams(location.search).get(k) || ''; }
  function age(iso) { var t = Date.parse(iso); return isNaN(t) ? Infinity : (Date.now() - t) / 3600000; }
  function ago(iso) { var h = age(iso); return h < 1 ? 'Just now' : h < 24 ? Math.round(h) + (Math.round(h) === 1 ? ' hour ago' : ' hours ago') : Math.round(h / 24) + (Math.round(h / 24) === 1 ? ' day ago' : ' days ago'); }
  function chg(p) { return p == null ? ['', 'steady'] : p > 0 ? ['↑ ' + p + '%', p > 10 ? 'up' : 'steady'] : p < 0 ? ['↓ ' + (-p) + '%', p < -10 ? 'down' : 'steady'] : ['No change', 'steady']; }
  function qrSvg(url, cell) {
    try { var q = qrcode(0, 'M'); q.addData(url); q.make(); return q.createSvgTag({ cellSize: cell || 4, margin: 0, scalable: true }); } catch (e) { return ''; }
  }
  function theme(t) { if (t === 'light') document.documentElement.classList.add('light'); }

  var st = (function () { var p = param('state'); if (!p) return ''; return NAMES.filter(function (n) { return n.toLowerCase() === p.toLowerCase() || slug(n) === slug(p) || STATES[n] === p.toUpperCase(); })[0] || ''; })();
  theme(param('theme') === 'light' ? 'light' : 'dark');
  if (!st) { setup(); return; }

  // ---------------- display ----------------
  var ORG = param('name').slice(0, 60), SPEED = Math.min(30, Math.max(8, +param('speed') || 15)) * 1000;
  var PAGE = location.origin + '/states/' + slug(st) + '/';
  document.title = st + ' health and safety – Sanivius display';
  document.body.innerHTML = '<div id="tv" role="region" aria-label="' + esc(st) + ' health and safety display"><div class="top"><div class="brand"><i></i>Sanivius<span class="org">' + (ORG ? esc(ORG) : esc(st) + ' health and safety') + '</span></div>' +
    '<div class="clock"><b id="time"></b><span id="date"></span></div></div><div class="stage" id="stage"></div>' +
    '<div class="bottom"><div><span id="upd">Loading the latest data…</span><br>Sources: CDC, FDA, USDA, NHTSA, CPSC and the National Weather Service. General information, not medical advice. In an emergency, call 911.</div>' +
    '<div class="dots" id="dots"></div><div class="miniqr" id="miniqr"></div></div></div><button class="fs" id="fs" type="button">⛶ Full screen</button>';
  $('miniqr').innerHTML = '<span>' + qrSvg(PAGE, 3) + '</span>Alerts on your phone:<br>sanivius.com';

  var data = { news: null, wd: null, gr: null, wx: null, at: 0 }, slides = [], cur = 0, timer = 0;
  function get(u) { return fetch(u, { cache: 'no-cache' }).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; }); }
  function load() {
    return Promise.all([get('news.json'), get('widget.json'), get('grades.json'),
      fetch('https://api.weather.gov/alerts/active?area=' + STATES[st], { headers: { Accept: 'application/geo+json' } }).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; })])
      .then(function (a) { if (a[0]) data.news = a[0]; if (a[1]) data.wd = a[1]; if (a[2]) data.gr = a[2]; data.wx = a[3]; data.at = Date.now(); build(); });
  }

  function sToday() {
    var s = ((data.wd || {}).states || {})[st], g = ((data.gr || {}).states || {})[st];
    if (!s) return '';
    var line = s.high ? s.high + ' high-risk health ' + (s.high === 1 ? 'alert' : 'alerts') + ' in the last 24 hours' : s.alerts ? s.alerts + ' new health ' + (s.alerts === 1 ? 'alert' : 'alerts') + ' in the last 24 hours' : 'No new health alerts in the last 24 hours';
    var out = (s.resp || []).map(function (v) { var o = OUT[v.outlook] || OUT.steady; return '<div class="tile"><div class="l">' + esc(v.virus) + '</div><div class="v ' + o[1] + '">' + o[0] + '</div></div>'; }).join('');
    return '<p class="kick">Today in ' + esc(st) + '</p><h1>' + esc(line) + '</h1>' +
      (g && g.grade ? '<div class="grade"><b class="g' + g.grade + '">' + g.grade + '</b>Health threat grade: ' + GWORD[g.grade].toLowerCase() + ' threat level</div>' : '') +
      (out ? '<p class="kick" style="margin-top:.4em">Next 2 weeks (CDC data)</p><div class="row">' + out + '</div>' : '');
  }
  function sHosp() {
    var h = ((((data.news || {}).clinical || {}).states || {})[st] || {}).hosp; if (!h) return '';
    var keys = [['Influenza', 'Flu'], ['COVID-19', 'COVID-19'], ['RSV', 'RSV']].filter(function (k) { return h[k[0]] && h[k[0]].admissions != null; });
    if (!keys.length) return '';
    var wk = keys.map(function (k) { return h[k[0]].week_end || ''; }).sort().pop();
    return '<p class="kick">Hospitalized last week in ' + esc(st) + '</p><h1>People admitted to the hospital</h1><div class="row">' + keys.map(function (k) {
      var x = h[k[0]], c = chg(x.change_pct);
      return '<div class="tile"><div class="l">' + k[1] + '</div><div class="v">' + Number(x.admissions).toLocaleString('en-US') + '</div><div class="s ' + c[1] + '">' + c[0] + (c[0] && c[0] !== 'No change' ? ' vs the week before' : '') + '</div></div>';
    }).join('') + '</div><p class="kick" style="margin-top:1em;color:var(--muted)">Lab-confirmed, CDC' + (wk ? ' · week ending ' + new Date(wk + 'T12:00:00').toLocaleDateString('en-US', { month: 'long', day: 'numeric' }) : '') + '</p>';
  }
  function rows(list) { return '<ul class="list">' + list.join('') + '</ul>'; }
  function row(ic, title, meta) { return '<li><span class="ic">' + ic + '</span><span><span class="t">' + esc(title) + '</span><span class="m">' + esc(meta) + '</span></span></li>'; }
  function sAlerts() {
    var it = ((data.news || {}).items || []).filter(function (i) { return ALERT_KINDS.indexOf(i.kind) >= 0 && (i.states || []).indexOf(st) >= 0 && age(i.published) < 24 * 7 && i.official && !i.social; });
    it.sort(function (a, b) { return ((b.risk === 'High') - (a.risk === 'High')) || (Date.parse(b.published) - Date.parse(a.published)); });
    if (!it.length) return '';
    return '<p class="kick">Health and safety alerts for ' + esc(st) + '</p>' + rows(it.slice(0, 4).map(function (i) { return row(KIND_IC[i.kind] || '🔔', (i.title || '').slice(0, 120), (i.source || '') + ' · ' + ago(i.published)); }));
  }
  function sRecalls() {
    var pri = { Food: 0, 'Drugs and medical devices': 1, Drugs: 1, 'Medical devices': 1, 'Baby and kids': 2, Products: 3, Vehicles: 4 };
    var it = ((data.news || {}).items || []).filter(function (i) { return i.kind === 'Recall' && i.official && age(i.published) < 24 * 7; });
    it.sort(function (a, b) { return ((pri[a.topic] == null ? 3 : pri[a.topic]) - (pri[b.topic] == null ? 3 : pri[b.topic])) || (Date.parse(b.published) - Date.parse(a.published)); });
    if (!it.length) return '';
    return '<p class="kick">Recent recalls (nationwide)</p>' + rows(it.slice(0, 3).map(function (i) { return row('🔁', (i.title || '').slice(0, 120), (i.source || '') + ' · ' + ago(i.published)); })) +
      '<p class="kick" style="margin-top:1em">Check yours: scan the code or visit sanivius.com → Is it recalled?</p>';
  }
  function sOutbreaks() {
    var ev = ((data.news || {}).events || []).filter(function (e) { return (e.level === 'Confirmed' || e.level === 'Corroborated') && e.trend !== 'Quiet' && (e.state === st || (e.states || []).indexOf(st) >= 0); });
    if (!ev.length) return '';
    return '<p class="kick">Outbreaks reaching ' + esc(st) + '</p>' + rows(ev.slice(0, 4).map(function (e) {
      var f = e.figures && e.figures.official && e.figures.cases ? Number(e.figures.cases).toLocaleString('en-US') + ' confirmed cases (' + e.figures.source + ')' : '';
      return row('🦠', e.disease + (e.trend === 'Rising' ? ': rising' : ''), [e.level === 'Confirmed' ? 'Confirmed by health officials' : 'Reported by several sources', f].filter(Boolean).join(' · '));
    }));
  }
  function sWeather() {
    var f = ((data.wx || {}).features || []).map(function (x) { return x.properties || {}; }), by = {};
    f.forEach(function (p) { if (!p.event) return; by[p.event] = by[p.event] || { n: 0, sev: p.severity }; by[p.event].n++; });
    var ks = Object.keys(by); if (!ks.length) return '';
    var rank = { Extreme: 0, Severe: 1, Moderate: 2, Minor: 3 };
    ks.sort(function (a, b) { return (rank[by[a].sev] == null ? 4 : rank[by[a].sev]) - (rank[by[b].sev] == null ? 4 : rank[by[b].sev]) || by[b].n - by[a].n; });
    return '<p class="kick">Weather alerts in ' + esc(st) + ' right now</p>' + rows(ks.slice(0, 5).map(function (k) { return row('⛈️', k, by[k].n + (by[k].n === 1 ? ' area' : ' areas') + ' · National Weather Service'); }));
  }
  function sPhone() {
    return '<div class="qrwrap"><div class="qrbox">' + qrSvg(PAGE, 6) + '</div><div class="qrtext"><p class="kick">Free · No ads · No sign-up needed</p><h1>Get these alerts on your phone</h1>' +
      '<p>Scan the code with your phone’s camera.</p><p class="url">sanivius.com</p><p style="color:var(--muted)">Recall checks, the nearest ER, pharmacies and alerts for ' + esc(st) + '. In 16 languages.</p></div></div>';
  }
  function build() {
    slides = [sToday(), sHosp(), sAlerts(), sRecalls(), sOutbreaks(), sWeather(), sPhone()].filter(Boolean);
    var stage = $('stage'); stage.innerHTML = slides.map(function (h, k) { return '<section class="slide' + (k === cur % slides.length ? ' on' : '') + '" aria-hidden="' + (k === cur % slides.length ? 'false' : 'true') + '">' + h + '</section>'; }).join('');
    $('dots').innerHTML = slides.map(function (_, k) { return '<i class="' + (k === cur % slides.length ? 'on' : '') + '"></i>'; }).join('');
    var u = (data.wd || {}).updated; $('upd').textContent = 'Updated ' + (u ? new Date(u).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' }) : new Date(data.at).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' }));
  }
  function show(k) {
    if (!slides.length) return;
    cur = (k + slides.length) % slides.length;
    [].forEach.call(document.querySelectorAll('.slide'), function (el, i) { el.classList.toggle('on', i === cur); el.setAttribute('aria-hidden', i === cur ? 'false' : 'true'); });
    [].forEach.call(document.querySelectorAll('#dots i'), function (el, i) { el.classList.toggle('on', i === cur); });
    var last = document.querySelectorAll('.slide')[cur]; $('miniqr').style.visibility = last && last.querySelector('.qrwrap') ? 'hidden' : 'visible';
  }
  function tick() { var d = new Date(); $('time').textContent = d.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' }); $('date').textContent = d.toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric' }); }
  tick(); setInterval(tick, 15000);
  load().then(function () { timer = setInterval(function () { show(cur + 1); }, SPEED); });
  setInterval(load, 10 * 60 * 1000);                       // fresh data every 10 minutes
  setTimeout(function () { location.reload(); }, 6 * 3600 * 1000);  // and fresh code every 6 hours
  document.addEventListener('keydown', function (e) { if (e.key === 'ArrowRight') show(cur + 1); if (e.key === 'ArrowLeft') show(cur - 1); });
  // keep the screen awake where the browser allows it; hide the pointer when idle
  function wake() { try { if (navigator.wakeLock) navigator.wakeLock.request('screen').catch(function () {}); } catch (e) {} }
  wake(); document.addEventListener('visibilitychange', function () { if (!document.hidden) wake(); });
  var idle = 0; function poke() { document.body.classList.remove('idle'); clearTimeout(idle); idle = setTimeout(function () { document.body.classList.add('idle'); }, 4000); }
  document.addEventListener('mousemove', poke); document.addEventListener('touchstart', poke); poke();
  $('fs').addEventListener('click', function () { var d = document.documentElement; (d.requestFullscreen || d.webkitRequestFullscreen || function () {}).call(d); wake(); });

  // ---------------- setup ----------------
  function setup() {
    document.documentElement.classList.add('setup-html'); document.body.classList.add('setup');
    document.title = 'Free lobby display for waiting rooms – Sanivius';
    document.body.innerHTML = '<main id="setup"><div class="hdr"><div class="brand" style="font-size:22px"><i></i>Sanivius</div><a class="home" href="./">🏠 Home</a></div>' +
      '<h1>Free lobby display</h1><p class="lede">Turn any TV or screen in a waiting room, pharmacy, library, school office or senior center into a live health and safety board for your state. It rotates through today’s alerts, the flu, COVID-19 and RSV outlook, hospital numbers, recalls, outbreaks and weather warnings, and shows a QR code so visitors can get alerts on their phones. Free, no ads, no account.</p>' +
      '<form id="f"><label>State<select id="s">' + NAMES.map(function (n) { return '<option>' + esc(n) + '</option>'; }).join('') + '</select></label>' +
      '<label>Your organization’s name (optional, shown at the top)<input id="n" maxlength="60" placeholder="Riverside Family Clinic"></label>' +
      '<label>Colors<select id="t"><option value="dark">Dark (best for TVs)</option><option value="light">Light</option></select></label>' +
      '<label>Seconds per slide<select id="sp"><option>10</option><option selected>15</option><option>20</option><option>30</option></select></label>' +
      '<div style="display:flex;gap:10px;flex-wrap:wrap"><a class="btn" id="open" href="#">Open the display</a><button class="btn" type="button" id="copy" style="background:transparent;color:var(--ink);border:1px solid var(--line)">Copy link</button></div>' +
      '<div class="link" id="lnk"></div></form>' +
      '<h2>How to put it on a TV</h2><ul>' +
      '<li><b>Smart TV or Fire TV:</b> open the TV’s web browser (Fire TV: Silk Browser) and type the link above.</li>' +
      '<li><b>Computer connected to the TV:</b> open the link in Chrome or Edge and press <b>F11</b> (Mac: Control+Command+F) for full screen.</li>' +
      '<li><b>Chromecast:</b> open the link in Chrome on a computer, then choose ⋮ → Cast → Cast tab.</li>' +
      '<li>Turn off the TV or computer’s sleep timer so the screen stays on. The display refreshes its data every 10 minutes by itself.</li></ul>' +
      '<h2>Good to know</h2><ul><li>It shows public information only and collects nothing about the people watching it.</li><li>It’s general information, not medical advice, and says so on screen with “In an emergency, call 911”.</li>' +
      '<li>Want a custom version for your organization? See <a href="partners.html">Sanivius for organizations</a> or email <a href="mailto:hello@sanivius.com">hello@sanivius.com</a>.</li></ul></main>';
    function link() { var u = location.origin + location.pathname + '?state=' + encodeURIComponent($('s').value) + ($('n').value.trim() ? '&name=' + encodeURIComponent($('n').value.trim()) : '') + '&theme=' + $('t').value + '&speed=' + $('sp').value; $('lnk').textContent = u; $('open').href = u; return u; }
    ['s', 'n', 't', 'sp'].forEach(function (id) { $(id).addEventListener('input', link); $(id).addEventListener('change', link); });
    try { var saved = JSON.parse(localStorage.getItem('sanivius.state') || 'null'); if (saved && STATES[saved]) $('s').value = saved; } catch (e) {}
    link();
    $('copy').addEventListener('click', function () { var u = link(); if (navigator.clipboard) navigator.clipboard.writeText(u).then(function () { $('copy').textContent = 'Link copied'; }); });
  }
})();
