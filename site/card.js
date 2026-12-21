/* Sanivius emergency health card.
   Everything stays in this browser (localStorage). This page loads no outside code, and its Content-Security-Policy
   (connect-src 'none', form-action 'none') stops it from sending anything over the network.
   No name or date of birth is collected, so the card does not identify its owner. */
(function () {
  'use strict';
  var KEY = 'sanivius.hcard', HAS = 'sanivius.hcard.has';
  var FIELDS = ['blood', 'allergies', 'meds', 'conditions', 'devices', 'c1n', 'c1r', 'c1p', 'c2n', 'c2r', 'c2p', 'docn', 'docp', 'lang', 'notes', 'updated'];
  var BLOOD = ['', 'A+', 'A−', 'B+', 'B−', 'AB+', 'AB−', 'O+', 'O−', 'Not sure'];
  var editing = false;
  var $ = function (id) { return document.getElementById(id); };
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function read() {
    try {
      var c = JSON.parse(localStorage.getItem(KEY) || 'null');
      if (!c || typeof c !== 'object') return null;
      var out = {}; FIELDS.forEach(function (k) { if (c[k]) out[k] = String(c[k]); });  // drops name and date of birth from older cards
      if (c.name || c.dob) { localStorage.setItem(KEY, JSON.stringify(out)); }
      return (out.allergies || out.meds || out.conditions || out.devices || out.c1n || out.c1p || out.notes || out.blood) ? out : null;
    } catch (e) { return null; }
  }
  function write(c) { try { localStorage.setItem(KEY, JSON.stringify(c)); localStorage.setItem(HAS, '1'); return true; } catch (e) { return false; } }
  function wipe() { try { localStorage.removeItem(KEY); localStorage.removeItem(HAS); } catch (e) {} }
  function lines(t) { return String(t || '').split(/\n|;/).map(function (x) { return x.trim(); }).filter(Boolean); }
  function list(t) { var l = lines(t); return l.length ? '<ul>' + l.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul>' : '<p class="none">None listed</p>'; }
  function tel(n) { var d = String(n || '').replace(/[^\d+]/g, ''); return d ? '<a href="tel:' + esc(d) + '">' + esc(n) + '</a>' : ''; }

  function view(c) {
    var contacts = [[c.c1n, c.c1r, c.c1p], [c.c2n, c.c2r, c.c2p]].filter(function (x) { return x[0] || x[2]; });
    var basics = [c.blood ? 'Blood type <b>' + esc(c.blood) + '</b>' : '', c.lang ? 'Speaks <b>' + esc(c.lang) + '</b>' : ''].filter(Boolean).join(' · ');
    return '<article class="card" translate="no" lang="en" aria-labelledby="cardh">' +
      '<p class="kick">FOR ER AND EMERGENCY STAFF</p><h1 id="cardh">Emergency health information</h1>' +
      (basics ? '<p class="basics">' + basics + '</p>' : '') +
      '<section class="sec allergy"><h2>⚠️ Allergies</h2>' + list(c.allergies) + '</section>' +
      '<section class="sec"><h2>💊 Medicines</h2>' + list(c.meds) + '</section>' +
      '<section class="sec"><h2>🩺 Conditions</h2>' + list(c.conditions) + '</section>' +
      (c.devices ? '<section class="sec"><h2>🔋 Implants and devices</h2>' + list(c.devices) + '</section>' : '') +
      '<section class="sec"><h2>📞 Emergency contacts</h2>' + (contacts.length ? '<ul>' + contacts.map(function (x) { return '<li><b>' + esc(x[0] || '') + '</b>' + (x[1] ? ' (' + esc(x[1]) + ')' : '') + ' ' + tel(x[2]) + '</li>'; }).join('') + '</ul>' : '<p class="none">None listed</p>') + '</section>' +
      (c.docn || c.docp ? '<section class="sec"><h2>👩‍⚕️ Doctor</h2><p>' + esc(c.docn || '') + ' ' + tel(c.docp) + '</p></section>' : '') +
      (c.notes ? '<section class="sec"><h2>📝 Notes</h2><p>' + esc(c.notes) + '</p></section>' : '') +
      '<p class="upd">Entered by the patient' + (c.updated ? ' on ' + esc(c.updated) : '') + '. Not verified by a doctor.</p></article>' +
      '<div class="acts noprint"><button type="button" class="btn" id="edit">Edit</button><button type="button" class="btn alt" id="print">Print or save as PDF</button><button type="button" class="btn alt del" id="del">Delete card</button></div>' +
      privacy();
  }
  function field(c, id, label, ph, area) {
    return '<label class="f"><span>' + label + '</span>' + (area ? '<textarea id="f_' + id + '" rows="3" maxlength="1200" placeholder="' + esc(ph) + '">' + esc(c[id] || '') + '</textarea>'
      : '<input id="f_' + id + '" maxlength="200" autocomplete="off" placeholder="' + esc(ph) + '" value="' + esc(c[id] || '') + '">') + '</label>';
  }
  function form(c) {
    return '<h1>My emergency health card</h1><p class="lede">The facts ER staff need if you can’t speak for yourself. Fill in only what you’re comfortable with.</p>' +
      '<p class="lock">🔒 Saved only on this device. This page can’t send anything over the internet, and there’s no name or date of birth on it.</p>' +
      '<form id="form" class="form" novalidate>' +
      '<label class="f"><span>Blood type</span><select id="f_blood">' + BLOOD.map(function (b) { return '<option value="' + esc(b) + '"' + (b === (c.blood || '') ? ' selected' : '') + '>' + (b || 'Choose (optional)') + '</option>'; }).join('') + '</select></label>' +
      field(c, 'allergies', '⚠️ Allergies (one per line)', 'Penicillin: hives\nPeanuts: severe', true) +
      field(c, 'meds', '💊 Medicines and dose (one per line)', 'Metformin 500 mg twice a day\nLisinopril 10 mg', true) +
      field(c, 'conditions', '🩺 Conditions (one per line)', 'Type 2 diabetes\nHigh blood pressure', true) +
      field(c, 'devices', '🔋 Implants or devices', 'Pacemaker, insulin pump') +
      '<fieldset><legend>📞 Emergency contact 1</legend>' + field(c, 'c1n', 'Name', 'Ana') + field(c, 'c1r', 'Relationship', 'Daughter') + field(c, 'c1p', 'Phone', '(555) 123-4567') + '</fieldset>' +
      '<fieldset><legend>📞 Emergency contact 2</legend>' + field(c, 'c2n', 'Name', '') + field(c, 'c2r', 'Relationship', '') + field(c, 'c2p', 'Phone', '') + '</fieldset>' +
      field(c, 'docn', '👩‍⚕️ Doctor', 'Dr. Patel') + field(c, 'docp', 'Doctor’s phone', '') + field(c, 'lang', 'Language you speak', 'Spanish') +
      field(c, 'notes', '📝 Other notes for ER staff', 'Uses a hearing aid. Has a living will.', true) +
      '<div class="acts"><button class="btn" type="submit">Save my card</button>' + (read() ? '<button type="button" class="btn alt" id="cancel">Cancel</button>' : '') + '</div></form>' +
      '<p class="meta">Please don’t enter your name, date of birth, insurance, Social Security or bank numbers. This card is for health facts only.</p>' + privacy();
  }
  function privacy() {
    return '<div class="priv noprint"><p>🔒 <b>Private by design.</b> Your card is saved only in this browser on this device. Sanivius never receives it, and this page is blocked from sending data anywhere. It isn’t backed up: if you clear your browser data or change phones, it’s gone, so print a copy for your wallet.</p>' +
      '<p>Also set up your phone’s own emergency card so responders can see it on the lock screen: iPhone <b>Health → Medical ID</b>; Android <b>Settings → Safety and emergency → Medical information</b>.</p>' +
      '<p><a href="privacy.html#health-card">Privacy details</a> · <a href="./">← Back to Sanivius Home</a></p></div>';
  }
  function render() {
    var c = read(), m = $('main');
    m.innerHTML = (c && !editing) ? view(c) : form(c || {});
    window.scrollTo(0, 0);
  }
  function toast(t) { var el = $('toast'); el.textContent = t; el.hidden = false; clearTimeout(toast.t); toast.t = setTimeout(function () { el.hidden = true; }, 2500); }

  document.addEventListener('submit', function (e) {
    if (!e.target || e.target.id !== 'form') return;
    e.preventDefault();
    var c = {};
    FIELDS.forEach(function (k) { var el = $('f_' + k); if (el && el.value.trim()) c[k] = el.value.trim().slice(0, 1200); });
    c.updated = new Date().toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric' });
    if (!write(c)) { toast('Couldn’t save: this browser is blocking storage'); return; }
    editing = false; render(); toast('Saved on this device');
  });
  document.addEventListener('click', function (e) {
    var t = e.target.closest && e.target.closest('#edit,#cancel,#print,#del'); if (!t) return;
    if (t.id === 'edit') { editing = true; render(); }
    else if (t.id === 'cancel') { editing = false; render(); }
    else if (t.id === 'print') { window.print(); }
    else if (t.id === 'del') {
      if (t.dataset.sure) { wipe(); editing = false; render(); toast('Card deleted from this device'); }
      else { t.dataset.sure = '1'; t.textContent = 'Tap again to delete'; }
    }
  });
  try {
    var th = JSON.parse(localStorage.getItem('sanivius.theme') || 'null');
    if (th === 'dark' || (!th && window.matchMedia && matchMedia('(prefers-color-scheme: dark)').matches)) document.documentElement.setAttribute('data-theme', 'dark');
    var z = +JSON.parse(localStorage.getItem('sanivius.size') || '0');
    document.documentElement.style.setProperty('--zoom', z >= 1.3 ? 1.35 : z >= 1.2 ? 1.25 : 1.15);
  } catch (e) {}
  render();
})();
