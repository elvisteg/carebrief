/* Sanivius emergency health card.
   Everything stays in this browser (localStorage). This page loads no outside code, and its Content-Security-Policy
   (connect-src 'none', form-action 'none') stops it from sending anything over the network.
   No name or date of birth is collected, so the card does not identify its owner. */
(function () {
  'use strict';
  var KEY = 'sanivius.hcard', HAS = 'sanivius.hcard.has';
  var FIELDS = ['blood', 'allergies', 'meds', 'conditions', 'devices', 'doctor', 'docphone', 'lang', 'notes', 'updated'];
  var BLOOD = ['', 'A+', 'A−', 'B+', 'B−', 'AB+', 'AB−', 'O+', 'O−', 'Not sure'];
  var editing = false;
  var $ = function (id) { return document.getElementById(id); };
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function read() {
    try {
      var c = JSON.parse(localStorage.getItem(KEY) || 'null');
      if (!c || typeof c !== 'object') return null;
      var out = {}; FIELDS.forEach(function (k) { if (c[k]) out[k] = String(c[k]); });  // drops name, date of birth and emergency contacts from older cards
      if (c.docn && !out.doctor) out.doctor = String(c.docn); if (c.docp && !out.docphone) out.docphone = String(c.docp);
      if (c.name || c.dob || c.c1n || c.c1r || c.c1p || c.c2n || c.c2r || c.c2p || c.docn || c.docp) { localStorage.setItem(KEY, JSON.stringify(out)); }
      return (out.allergies || out.meds || out.conditions || out.devices || out.notes || out.blood) ? out : null;
    } catch (e) { return null; }
  }
  function write(c) { try { localStorage.setItem(KEY, JSON.stringify(c)); localStorage.setItem(HAS, '1'); return true; } catch (e) { return false; } }
  function wipe() { try { localStorage.removeItem(KEY); localStorage.removeItem(HAS); } catch (e) {} }
  function lines(t) { return String(t || '').split(/\n|;/).map(function (x) { return x.trim(); }).filter(Boolean); }
  function list(t) { var l = lines(t); return l.length ? '<ul>' + l.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul>' : '<p class="none">None listed</p>'; }

  function view(c) {
    var basics = [c.blood ? 'Blood type <b>' + esc(c.blood) + '</b>' : '', c.lang ? 'Speaks <b>' + esc(c.lang) + '</b>' : ''].filter(Boolean).join(' · ');
    return '<article class="card" translate="no" lang="en" aria-labelledby="cardh">' +
      '<p class="kick">FOR ER AND EMERGENCY STAFF</p><h1 id="cardh">Emergency health information</h1>' +
      (basics ? '<p class="basics">' + basics + '</p>' : '') +
      '<section class="sec allergy"><h2>Allergies</h2>' + list(c.allergies) + '</section>' +
      '<section class="sec"><h2>Medicines</h2>' + list(c.meds) + '</section>' +
      '<section class="sec"><h2>Conditions</h2>' + list(c.conditions) + '</section>' +
      (c.devices ? '<section class="sec"><h2>Implants and devices</h2>' + list(c.devices) + '</section>' : '') +
      (c.doctor || c.docphone ? '<section class="sec"><h2>Doctor</h2><p>' + esc(c.doctor || '') + (c.docphone ? (c.doctor ? '<br>' : '') + '<a href="tel:' + esc(c.docphone.replace(/[^\d+]/g, '')) + '">' + esc(c.docphone) + '</a>' : '') + '</p></section>' : '') +
      (c.notes ? '<section class="sec"><h2>Notes</h2><p>' + esc(c.notes) + '</p></section>' : '') +
      '<p class="upd">Entered by the patient' + (c.updated ? ' on ' + esc(c.updated) : '') + '. Not verified by a doctor.</p></article>' +
      '<div class="acts noprint"><button type="button" class="btn" id="edit">Edit</button><button type="button" class="btn alt" id="print">Print or save as PDF</button><button type="button" class="btn alt del" id="del">Delete card</button></div>' +
      lockHtml(c) + findHtml() + privacy();
  }
  function field(c, id, label, ph, area) {
    return '<label class="f"><span>' + label + '</span>' + (area ? '<textarea id="f_' + id + '" rows="3" maxlength="1200" placeholder="' + esc(ph) + '">' + esc(c[id] || '') + '</textarea>'
      : '<input id="f_' + id + '" maxlength="200" autocomplete="off" placeholder="' + esc(ph) + '" value="' + esc(c[id] || '') + '">') + '</label>';
  }
  function form(c) {
    return '<h1>My emergency health card</h1><p class="lede">The facts ER staff need if you can’t speak for yourself. Fill in only what you’re comfortable with.</p>' +
      '<p class="lock">Saved only on this device. This page can’t send anything over the internet, and there’s no name or date of birth on it.</p>' +
      '<form id="form" class="form" novalidate>' +
      '<label class="f"><span>Blood type</span><select id="f_blood">' + BLOOD.map(function (b) { return '<option value="' + esc(b) + '"' + (b === (c.blood || '') ? ' selected' : '') + '>' + (b || 'Choose (optional)') + '</option>'; }).join('') + '</select></label>' +
      field(c, 'allergies', 'Allergies (one per line)', 'Penicillin: hives\nPeanuts: severe', true) +
      field(c, 'meds', 'Medicines and dose (one per line)', 'Metformin 500 mg twice a day\nLisinopril 10 mg', true) +
      field(c, 'conditions', 'Conditions (one per line)', 'Type 2 diabetes\nHigh blood pressure', true) +
      field(c, 'devices', 'Implants or devices', 'Pacemaker, insulin pump') +
      field(c, 'doctor', 'Doctor’s name', 'Dr. Maria Lopez, family doctor') +
      '<label class="f"><span>Doctor’s office phone</span><input id="f_docphone" type="tel" inputmode="tel" maxlength="30" autocomplete="off" placeholder="(555) 123-4567" value="' + esc(c.docphone || '') + '"></label>' +
      field(c, 'notes', 'Other notes for ER staff', 'Uses a hearing aid. Has a living will.', true) +
      '<div class="acts"><button class="btn" type="submit">Save my card</button>' + (read() ? '<button type="button" class="btn alt" id="cancel">Cancel</button>' : '') + '</div></form>' +
      '<p class="meta">Please don’t enter your name, date of birth, personal phone numbers (only your doctor’s office), insurance, Social Security or bank numbers. This card is for health facts only.</p>' + privacy();
  }
  // The phone's own emergency card shows on the lock screen without unlocking, and responders know to look there.
  // We can't put anything on a lock screen, so we help people copy their card into it. Nothing leaves the phone.
  var COPY = [['allergies', 'Allergies'], ['meds', 'Medicines'], ['conditions', 'Conditions'], ['devices', 'Implants and devices'], ['blood', 'Blood type'], ['doctor', 'Doctor']];
  function copyText(c, k) { return k === 'doctor' ? [c.doctor, c.docphone].filter(Boolean).join(', ') : String(c[k] || '').trim(); }
  function lockHtml(c) {
    var rows = COPY.filter(function (x) { return copyText(c, x[0]); }).map(function (x) {
      var v = copyText(c, x[0]).replace(/\s*\n\s*/g, ', ');
      return '<li><span><b>' + x[1] + '</b><span>' + esc(v.length > 70 ? v.slice(0, 68) + '…' : v) + '</span></span><button type="button" class="btn alt cp" data-copy="' + x[0] + '" aria-label="Copy ' + x[1].toLowerCase() + '">Copy</button></li>';
    }).join('');
    return '<section class="lock2 noprint" aria-labelledby="lk-h"><h2 id="lk-h">Show it on your lock screen</h2>' +
      '<p>Your phone has its own emergency card that responders can open <b>without unlocking</b> it, and they’re trained to look there. Copy each part below, then paste it in.</p>' +
      (rows ? '<ul class="cplist">' + rows + '</ul>' : '') +
      '<details class="how" open><summary>iPhone</summary><ol><li>Open the <b>Health</b> app. Tap your picture or initials at the top right, then <b>Medical ID</b>.</li><li>Tap <b>Edit</b> (or <b>Get Started</b>).</li><li>Paste into <b>Medical Conditions</b>, <b>Medications</b> and <b>Allergies &amp; Reactions</b>, and pick your <b>Blood Type</b>. Add an emergency contact too.</li><li>Turn on <b>Show When Locked</b>, then tap <b>Done</b>.</li></ol><p class="meta">To check it: lock the phone, swipe up, tap <b>Emergency</b>, then <b>Medical ID</b>.</p></details>' +
      '<details class="how"><summary>Android</summary><ol><li>Open <b>Settings</b>, then <b>Safety &amp; emergency</b>, then <b>Medical information</b> (on Samsung: <b>Medical info</b>). Names can differ a little by phone.</li><li>Paste into <b>Allergies</b>, <b>Medications</b> and <b>Medical conditions</b> (or <b>Notes</b>), and add your blood type.</li><li>Add an emergency contact.</li></ol><p class="meta">To check it: on the lock screen, tap <b>Emergency</b>, then the medical information button.</p></details></section>';
  }
  function findHtml() {
    return '<section class="lock2 noprint" aria-labelledby="fd-h"><h2 id="fd-h">If the phone dies or gets lost</h2>' +
      '<p>Phones can save their last location just before the battery runs out. Only you, signed in to your Apple or Google account, can see it. Sanivius never does.</p>' +
      '<details class="how" open><summary>iPhone</summary><ol><li>Open <b>Settings</b> and tap your name, then <b>Find My</b>, then <b>Find My iPhone</b>.</li><li>Turn on <b>Find My iPhone</b>, <b>Find My network</b> and <b>Send Last Location</b>.</li></ol><p class="meta">To find it from another phone or a computer: <b>icloud.com/find</b>.</p></details>' +
      '<details class="how"><summary>Android</summary><ol><li>Open <b>Settings</b>, then <b>Google</b>, then <b>Find Hub</b> (on some phones: <b>Security</b>, then <b>Find Hub</b>).</li><li>Check that <b>Allow device to be located</b> and <b>Store recent location</b> are on.</li><li>Tap <b>Find your offline devices</b> and choose <b>With network everywhere</b>. Newer phones, like Pixel 8 and later, can then be found for several hours after the battery dies.</li></ol><p class="meta">To find it from another phone or a computer: <b>google.com/android/find</b>.</p></details>' +
      '<p class="meta">Caring for a parent? Set both up on their phone at your next visit. It takes 5 minutes.</p></section>';
  }
  function privacy() {
    return '<div class="priv noprint"><p><b>Private by design.</b> Your card is saved only in this browser on this device. Sanivius never receives it, and this page is blocked from sending data anywhere. It isn’t backed up: if you clear your browser data or change phones, it’s gone, so print a copy for your wallet.</p>' +
      '<p><a href="privacy.html#health-card">Privacy details</a></p></div>';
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
    var cp = e.target.closest && e.target.closest('[data-copy]');
    if (cp) { var c0 = read() || {}, v = copyText(c0, cp.dataset.copy); var done = function () { toast('Copied. Now paste it in your phone’s medical card.'); };
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(v).then(done, function () { toast('Couldn’t copy. Press and hold the text instead.'); }); else toast('Couldn’t copy. Press and hold the text instead.'); return; }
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
