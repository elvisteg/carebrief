// Sanivius Pro server (Cloudflare Worker "sanivius-pro"). Deployed by .github/workflows/pro-deploy.yml.
//
// What it stores (and nothing else):
//   w:<subscription>  the labels a phone watches for recalls: cars (year, make, model), baby gear and products,
//                     pet food and food brands, and food allergens. Never medicines. Keyed by the phone's push subscription ID,
//                     which is a random ID from the push service, not a name, email or phone number.
//   i:<item>          one shared record per watched thing: what to look up, which phones watch it, recalls already seen.
//   r:<subscription>  medicine reminder TIMES, the phone's time zone, and the DATES its medicines are expected to run out
//                     (for refill alerts at 7 and 3 days). Never medicine names.
//   f:<family id>     a family's list, encrypted on the phone with a key the server never sees.
//   p:<subscription>  the family places a phone wants early warnings for: state codes and counties or cities only
//                     ("FL", "FL|Miami-Dade County"), never names or addresses; and its time zone, for quiet hours.
//   ps:<subscription> which early warnings were already sent to that phone (so each is sent once, again only if it escalates).
// Recall checks call NHTSA, CPSC and openFDA. Alerts go out through OneSignal to the watching phones only.

const ORIGINS = ['https://sanivius.com', 'https://www.sanivius.com', 'https://elvisteg.github.io'];
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const FAMILY_ID = /^[A-Za-z0-9_-]{16,32}$/;
const ALLERGENS = { milk: ['milk'], eggs: ['egg'], peanuts: ['peanut'], 'tree nuts': ['almond', 'cashew', 'walnut', 'pecan', 'pistachio', 'hazelnut', 'tree nut'], soy: ['soy'], wheat: ['wheat'], fish: ['fish', 'anchov', 'tuna', 'cod', 'salmon'], shellfish: ['shellfish', 'shrimp', 'crab', 'lobster'], sesame: ['sesame'] };
const PET_RE = /\b(dog|dogs|cat|cats|pet|pets|canine|feline|kibble|puppy|kitten|animal food|pet food|treats?)\b/i;
const MAX_ITEMS = 30, MAX_BLOB = 96 * 1024, CHECK_EVERY = 6 * 3600e3, PER_RUN = 25;
const WARN_URL = 'https://sanivius.com/warnings.json', MAX_PLACES = 8, WARN_DAY_CAP = 3, URGENT_SCORE = 85;
const AREA = /^[A-Z]{2}\|[^|<>"\u0000-\u001f]{2,60}$/;

const clean = (s, n = 60) => String(s || '').replace(/[\u0000-\u001f<>"]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, n);
const low = (s) => clean(s).toLowerCase();

// One normalized watch item, or null if it isn't valid. Medicines are refused.
export function normItem(x) {
  if (!x || typeof x !== 'object') return null;
  const label = clean(x.label, 70);
  if (x.t === 'car') {
    const year = String(x.year || '').trim(), make = low(x.make), model = low(x.model);
    if (!/^(19|20)\d\d$/.test(year) || !make || !model) return null;
    return { key: `car|${year}|${make}|${model}`, t: 'car', year, make, model, label: label || `${year} ${make} ${model}` };
  }
  if (x.t === 'gear') {
    const product = low(x.product), brand = low(x.brand);
    if (!product) return null;
    return { key: `gear|${product}|${brand}`, t: 'gear', product, brand, label: label || product };
  }
  if (x.t === 'food') {
    const brand = low(x.brand), product = low(x.product);
    if (!brand) return null;
    return { key: `food|${brand}|${product}`, t: 'food', brand, product, label: label || brand };
  }
  if (x.t === 'pet') {
    const brand = low(x.brand);
    if (!brand) return null;  // without a brand there is nothing specific to watch
    return { key: `pet|${brand}`, t: 'pet', brand, label: label || `${brand} pet food` };
  }
  if (x.t === 'allergy') {
    const a = low(x.allergen);
    if (!ALLERGENS[a]) return null;
    return { key: `allergy|${a}`, t: 'allergy', allergen: a, label: label || `${a} allergy` };
  }
  return null;
}

const since = (days) => new Date(Date.now() - days * 864e5).toISOString().slice(0, 10).replace(/-/g, '');
const fdaTerm = (w) => '"' + String(w).replace(/["\\]/g, ' ').trim() + '"';
const nhtsaDate = (s) => { const m = /^(\d{2})\/(\d{2})\/(\d{4})$/.exec(s || ''); return m ? `${m[3]}-${m[2]}-${m[1]}` : ''; };

async function getJSON(url) {
  const r = await fetch(url, { headers: { 'User-Agent': 'Sanivius recall check (hello@sanivius.com)', Accept: 'application/json' } });
  if (r.status === 404) return null;
  if (!r.ok) throw new Error('HTTP ' + r.status);
  return r.json();
}

// Current recalls for an item: [{id, title}]
export async function checkItem(it) {
  if (it.t === 'car') {
    const j = await getJSON(`https://api.nhtsa.gov/recalls/recallsByVehicle?make=${encodeURIComponent(it.make)}&model=${encodeURIComponent(it.model)}&modelYear=${it.year}`);
    return ((j && j.results) || []).map((r) => ({ id: 'n:' + r.NHTSACampaignNumber, title: clean(r.Component || 'Safety recall', 60).toLowerCase(), date: nhtsaDate(r.ReportReceivedDate) }));
  }
  if (it.t === 'gear') {
    const start = new Date(Date.now() - 3 * 365 * 864e5).toISOString().slice(0, 10);
    const j = await getJSON(`https://www.saferproducts.gov/RestWebServices/Recall?format=json&ProductName=${encodeURIComponent(it.product)}&RecallDateStart=${start}`);
    return (Array.isArray(j) ? j : []).filter((r) => !it.brand || JSON.stringify([r.Title, r.Description, r.Manufacturers, r.Products]).toLowerCase().includes(it.brand))
      .map((r) => ({ id: 'c:' + r.RecallID, title: clean(r.Title, 120) }));
  }
  if (it.t === 'pet') {
    const q = `(product_description:${fdaTerm(it.brand)} OR recalling_firm:${fdaTerm(it.brand)}) AND report_date:[${since(730)} TO ${since(-1)}]`;
    const j = await getJSON(`https://api.fda.gov/food/enforcement.json?search=${encodeURIComponent(q)}&limit=20`);
    return ((j && j.results) || []).filter((r) => r.status !== 'Terminated' && PET_RE.test((r.product_description || '') + ' ' + (r.reason_for_recall || '')))
      .map((r) => ({ id: 'f:' + r.recall_number, title: clean(r.reason_for_recall, 120) }));
  }
  if (it.t === 'food') {
    const q = `(product_description:${fdaTerm(it.brand)} OR recalling_firm:${fdaTerm(it.brand)}) AND report_date:[${since(730)} TO ${since(-1)}]`;
    const j = await getJSON(`https://api.fda.gov/food/enforcement.json?search=${encodeURIComponent(q)}&limit=20`);
    const words = (it.product || '').split(/\s+/).filter((w) => w.length > 2);
    return ((j && j.results) || []).filter((r) => { const t = ((r.product_description || '') + ' ' + (r.reason_for_recall || '')).toLowerCase(); return r.status !== 'Terminated' && !PET_RE.test(t) && words.every((w) => t.includes(w) || t.includes(w.replace(/s$/, ''))); })
      .map((r) => ({ id: 'f:' + r.recall_number, title: clean(r.reason_for_recall, 120) }));
  }
  if (it.t === 'allergy') {
    const q = '(' + ALLERGENS[it.allergen].map((t) => 'reason_for_recall:' + fdaTerm('undeclared ' + t)).join(' OR ') + `) AND report_date:[${since(90)} TO ${since(-1)}]`;
    const j = await getJSON(`https://api.fda.gov/food/enforcement.json?search=${encodeURIComponent(q)}&limit=20&sort=report_date:desc`);
    return ((j && j.results) || []).filter((r) => r.status !== 'Terminated').map((r) => ({ id: 'f:' + r.recall_number, title: clean(r.product_description, 100) }));
  }
  return [];
}

export function alertText(it, rec) {
  const what = clean(rec.title, 120);
  if (it.t === 'car') return { title: `⚠ Recall: your ${clean(it.label, 50)}`, body: `${what}. The repair is free at any dealer.` };
  if (it.t === 'gear') return { title: `⚠ Recall: ${clean(it.label, 55)}`, body: `${what}. Stop using it until you check the model number.` };
  if (it.t === 'food') return { title: `⚠ Food recall: ${clean(it.label, 50)}`, body: `${what}. Check the label and lot code before eating it.` };
  if (it.t === 'pet') return { title: `⚠ Pet food recall: ${clean(it.label, 45)}`, body: `${what}. Check the best-by date and lot code on your bag.` };
  if (it.t === 'allergy') return { title: `⚠ Allergy alert: undeclared ${it.allergen}`, body: `${what}. Check your pantry before eating it.` };
  return { title: '⚠ New recall', body: what };
}

const SLOTS = [[5, 11, 'morning'], [11, 15, 'midday'], [15, 20, 'evening'], [20, 24, 'bedtime'], [0, 5, 'bedtime']];
export function slotName(hhmm) { const h = +hhmm.slice(0, 2); return (SLOTS.find(([a, b]) => h >= a && h < b) || [0, 0, ''])[2]; }
export function localNow(tz, d = new Date()) {
  const p = Object.fromEntries(new Intl.DateTimeFormat('en-US', { timeZone: tz, hour12: false, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' }).formatToParts(d).map((x) => [x.type, x.value]));
  return { date: `${p.year}-${p.month}-${p.day}`, hhmm: `${p.hour === '24' ? '00' : p.hour}:${p.minute}` };
}
// The reminder times due now (within the last 15 minutes) that were not sent yet today.
export function dueTimes(meta, d = new Date()) {
  let now; try { now = localNow(meta.tz, d); } catch { return []; }
  const toMin = (s) => +s.slice(0, 2) * 60 + +s.slice(3, 5), n = toMin(now.hhmm);
  return (meta.times || []).filter((t) => { const m = toMin(t); return n >= m && n - m < 15 && !(meta.sent || []).includes(now.date + ' ' + t); }).map((t) => ({ t, key: now.date + ' ' + t }));
}

// Refill alerts: the phone sends only the dates its medicines are expected to run out. One alert at 7 days left and one at
// 3 days left (or as soon as we learn of it, if later), sent between 9 am and 9 pm local time.
export const REFILL_AT = [7, 3];
export function refillDue(meta, d = new Date()) {
  let now; try { now = localNow(meta.tz, d); } catch { return []; }
  const hr = +now.hhmm.slice(0, 2); if (hr < 9 || hr >= 21) return [];
  const today = Date.UTC(+now.date.slice(0, 4), +now.date.slice(5, 7) - 1, +now.date.slice(8, 10)), out = [];
  for (const day of meta.refills || []) {
    const left = Math.round((Date.UTC(+day.slice(0, 4), +day.slice(5, 7) - 1, +day.slice(8, 10)) - today) / 864e5);
    if (left < 0) continue;
    const at = REFILL_AT.filter((n) => left <= n).pop(); if (at == null) continue;
    const key = day + '|' + at;
    if (!(meta.rsent || []).includes(key)) out.push({ key, left });
  }
  return out;
}
export function refillText(left) {
  return { title: left === 0 ? 'Medicine may run out today' : `Medicine running low: about ${left} ${left === 1 ? 'day' : 'days'} left`,
    body: 'One of your family’s medicines needs a refill. Open Sanivius to see which one, then call the pharmacy.', url: 'https://sanivius.com/#check', ttl: 6 * 3600 };
}

// ---- Early warnings for family places (built by early_warning.py into warnings.json) ----
export function normPlaces(raw) {
  return (Array.isArray(raw) ? raw : []).map((p) => {
    const st = String((p && p.state) || '').toUpperCase();
    if (!/^[A-Z]{2}$/.test(st)) return null;
    const county = AREA.test(String(p.county || '')) && String(p.county).startsWith(st + '|') ? String(p.county) : '';
    const city = AREA.test(String(p.city || '')) && String(p.city).startsWith(st + '|') ? String(p.city) : '';
    return { state: st, county, city };
  }).filter(Boolean).filter((p, i, a) => a.findIndex((q) => q.state === p.state && q.county === p.county && q.city === p.city) === i).slice(0, MAX_PLACES);
}
// Does a warning cover a place? Statewide warnings cover every place in the state; county or city warnings only
// places in those counties or cities. A place with no county set gets statewide warnings only (no guessing).
export function covers(w, p) {
  if (!w || w.state !== p.state) return false;
  const cs = w.counties || [], ci = w.cities || [];
  if (!cs.length && !ci.length) return true;
  return !!((p.county && cs.includes(p.county)) || (p.city && ci.includes(p.city)));
}
export function pushable(w) { return !!(w && w.push && !w.fast && (w.tier === 'Warning' || (w.tier === 'Watch' && w.kind !== 'wastewater'))); }
// Phone alert wording: the title says what and where in plain words; the body says when, who confirmed it, and one
// thing to do. Nothing else, so it reads on a lock screen.
const PLAIN = [[/excessive heat|extreme heat/i, 'Extreme heat'], [/heat/i, 'Heat'], [/blizzard/i, 'Blizzard'], [/ice storm/i, 'Ice storm'], [/winter storm|winter weather/i, 'Winter storm'],
  [/extreme cold|wind chill|cold weather|hard freeze|freeze/i, 'Dangerous cold'], [/flash flood/i, 'Flash flooding'], [/coastal flood|flood/i, 'Flooding'], [/storm surge/i, 'Storm surge'],
  [/hurricane/i, 'Hurricane'], [/tropical storm/i, 'Tropical storm'], [/tornado/i, 'Tornado'], [/red flag|fire weather/i, 'Fire danger'], [/air quality|smoke/i, 'Unhealthy air'],
  [/dust/i, 'Dust storm'], [/high wind|extreme wind|wind/i, 'High winds']];
export function hazardName(s) { for (const [re, n] of PLAIN) if (re.test(s || '')) return n; return clean(s).replace(/\s+(warning|watch|advisory|statement|emergency)$/i, ''); }
export function shortConf(c) { return clean(c).replace(/^Official warning from /, 'Confirmed by ').replace(/^Official watch from /, 'Watch issued by ').replace(/independent news outlets/, 'news outlets'); }
export function whenText(onset, tz = 'America/New_York', now = new Date()) {
  const t = new Date(onset || ''); if (isNaN(t)) return '';
  if (t <= now) return 'In effect now';
  try { return 'Starts ' + new Intl.DateTimeFormat('en-US', { timeZone: tz, weekday: 'short', hour: 'numeric' }).format(t).replace(',', ''); } catch { return ''; }
}
export function warnText(w, p, tz = 'America/New_York', now = new Date()) {
  const where = clean((p.city && (w.cities || []).includes(p.city)) ? p.city.split('|')[1] : (p.county && (w.counties || []).includes(p.county)) ? p.county.split('|')[1] : (w.state_name || w.state), 40);
  const watch = w.tier !== 'Warning';
  let head;
  if (w.kind === 'weather') head = (watch ? 'Possible ' + hazardName(w.subject).toLowerCase() : hazardName(w.subject)) + ' in ' + where;
  else if (w.kind === 'outbreak') head = /^travel/i.test(w.title || '') ? clean(w.title, 70) : clean(w.subject, 40) + (watch ? ' reported in ' : ' outbreak in ') + where;
  else head = clean(w.title || w.subject, 70);
  const trend = ((w.factors || []).find((f) => f[0] === 'Trend') || [])[1] || '';
  const first = w.kind === 'weather' ? whenText(w.onset, tz, now) : (/^rising/i.test(trend) ? 'Rising this week' : '');
  const facts = [first, shortConf(w.confidence)].filter(Boolean).join(' · ');
  const act = clean((w.actions || [])[0] || '', 110);
  const body = clean((facts ? facts + '. ' : '') + act, 170);
  return { title: (watch ? 'Heads-up: ' : '⚠ ') + head, body, url: 'https://sanivius.com/?from=ew#check', ttl: 12 * 3600 };
}
function quiet(tz, d) { try { const h = +localNow(tz, d).hhmm.slice(0, 2); return h >= 22 || h < 7; } catch { return false; } }

export async function runWarnings(env, d = new Date()) {
  let data;
  try { const r = await fetch(WARN_URL, { cf: { cacheTtl: 120 } }); if (!r.ok) return { sent: 0, skipped: 'fetch ' + r.status }; data = await r.json(); } catch (e) { return { sent: 0, skipped: 'fetch failed' }; }
  const stamp = String(data.generated_at || '');
  if (stamp && (await env.PRO_KV.get('ew:last')) === stamp) return { sent: 0, skipped: 'unchanged' };
  const ws = (data.warnings || []).filter(pushable);
  const groups = new Map(); let cursor;  // "warning id|tier|where" -> { w, p, subs }
  do {
    const page = await env.PRO_KV.list({ prefix: 'p:', cursor, limit: 1000 });
    for (const k of page.keys) {
      const sub = k.name.slice(2), rec = JSON.parse((await env.PRO_KV.get(k.name)) || 'null'); if (!rec) continue;
      const log = JSON.parse((await env.PRO_KV.get('ps:' + sub)) || 'null') || { sent: {}, day: '', n: 0 };
      let today; try { today = localNow(rec.tz || 'America/New_York', d).date; } catch { today = d.toISOString().slice(0, 10); }
      if (log.day !== today) { log.day = today; log.n = 0; }
      const hush = quiet(rec.tz || 'America/New_York', d);
      const mine = [];
      for (const p of rec.places || []) for (const w of ws) if (covers(w, p)) mine.push({ w, p });
      mine.sort((a, b) => b.w.score - a.w.score);
      let changed = false;
      for (const { w, p } of mine) {
        const prev = log.sent[w.key];
        if (prev === 'Warning' || prev === w.tier) continue;  // sent already; again only when a Watch becomes a Warning
        if (hush && !(w.tier === 'Warning' && w.score >= URGENT_SCORE)) continue;  // overnight: only the most urgent
        if (log.n >= WARN_DAY_CAP) break;
        const tz = rec.tz || 'America/New_York', gk = w.id + '|' + w.tier + '|' + tz + '|' + JSON.stringify(warnText(w, p, tz, d).title);
        if (!groups.has(gk)) groups.set(gk, { w, p, tz, subs: [] });
        groups.get(gk).subs.push(sub);
        log.sent[w.key] = w.tier; log.n++; changed = true;
      }
      if (changed) {
        const keys = Object.keys(log.sent); if (keys.length > 200) for (const x of keys.slice(0, keys.length - 200)) delete log.sent[x];
        await env.PRO_KV.put('ps:' + sub, JSON.stringify(log), { expirationTtl: 30 * 86400 });
      }
    }
    cursor = page.list_complete ? null : page.cursor;
  } while (cursor);
  let sent = 0;
  for (const g of groups.values()) if (await push(env, g.subs, warnText(g.w, g.p, g.tz, d))) sent += g.subs.length;
  if (stamp) await env.PRO_KV.put('ew:last', stamp);
  return { sent, warnings: ws.length };
}

// ---- Daily check-in: a gentle ladder, never blame ----
// The person checks in by marking a medicine or tapping "I'm OK" (their phone tells us only that it happened).
// At their chosen time we send them one friendly reminder; after the grace period, the family helpers who
// follow this check-in get one calm note. Helpers can say "I'll call" or "All good" so siblings don't pile on.
// After 3 days in a row with no check-in we pause it, so nobody gets nagged. We store: time zone, chosen time,
// a short name the person picked (like "Mom"), push subscription ids, and today's status. Never medicines.
const CHECKIN_ID = /^[A-Za-z0-9_-]{20,32}$/;
const HHMM = /^([01]\d|2[0-3]):[0-5]\d$/;
const mins = (t) => +t.slice(0, 2) * 60 + +t.slice(3, 5);
export function dayShift(date, n) { const d = new Date(date + 'T12:00:00Z'); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); }
const chkClock = (t) => { const h = +t.slice(0, 2), m = t.slice(3, 5); return (h % 12 || 12) + (m !== '00' ? ':' + m : '') + (h < 12 ? ' AM' : ' PM'); };
const shortName = (x, dflt) => clean(String(x || '').replace(/[<>]/g, ''), 24) || dflt;
export function checkinStatus(c, d = new Date()) {
  // Asked, not yet accepted: someone in the family sent a link and the person hasn't said yes yet.
  if (!c.by) return { status: 'asked', label: c.label, kid: !!c.kid, from: (c.req && c.req.from) || '', askedAt: (c.req && c.req.at) || 0, helpers: Object.keys(c.helpers || {}).length };
  let now; try { now = localNow(c.tz, d); } catch { now = localNow('America/New_York', d); }
  const paused = c.pausedUntil && c.pausedUntil > now.date ? c.pausedUntil : '';
  const late = mins(now.hhmm) >= mins(c.by) + (c.grace || 60);
  const status = c.ok === now.date ? 'ok' : paused ? 'paused' : c.skip === now.date ? 'skipped' : c.handled && c.handled.date === now.date ? 'handled' : late ? 'late' : mins(now.hhmm) >= mins(c.by) ? 'due' : 'waiting';
  return { status, today: now.date, by: c.by, label: c.label, okAt: c.ok === now.date ? c.okAt : 0, okHow: c.ok === now.date ? c.okHow : '', okBy: c.ok === now.date ? (c.okBy || '') : '',
    paused, auto: !!(paused && c.auto), kid: !!c.kid, emails: Object.values(c.emails || {}).filter((e) => e && e.ok).length, emailsPending: Object.values(c.emails || {}).filter((e) => e && !e.ok).length, handled: c.handled && c.handled.date === now.date ? { by: c.handled.by, what: c.handled.what, at: c.handled.at } : null, helpers: Object.keys(c.helpers || {}).length };
}
function helperSubs(c, except) { return Object.keys(c.helpers || {}).filter((s) => s !== except && UUID.test(s)); }
const CHK_URL = 'https://sanivius.com/?checkin=1#checkin';
export async function runCheckins(env, d = new Date()) {
  let cursor, sent = 0;
  do {
    const page = await env.PRO_KV.list({ prefix: 'c:', cursor, limit: 1000 });
    for (const k of page.keys) {
      const c = JSON.parse((await env.PRO_KV.get(k.name)) || 'null'); if (!c || !c.by) continue; c.cid = k.name.slice(2);
      let now; try { now = localNow(c.tz, d); } catch { continue; }
      let changed = false;
      if (c.pausedUntil && c.pausedUntil <= now.date) { c.pausedUntil = ''; c.auto = false; changed = true; }
      if (!(c.pausedUntil || c.skip === now.date || c.ok === now.date || (c.handled && c.handled.date === now.date))) {
        if (!c.sent || c.sent.date !== now.date) { c.sent = { date: now.date, remind: false, helpers: false }; changed = true; }
        const m = mins(now.hhmm);
        if (m >= mins(c.by) && !c.sent.remind) {
          c.sent.remind = true; changed = true;
          if (c.owner && UUID.test(c.owner) && await push(env, [c.owner], { title: 'Time for your daily check-in', body: 'Tap here to let your family know you’re OK. That’s all it takes.', url: 'https://sanivius.com/?checkin=ok#checkin', ttl: 4 * 3600 })) sent++;
        }
        if (m >= mins(c.by) + (c.grace || 60) && !c.sent.helpers) {
          c.sent.helpers = true; changed = true;
          c.miss = c.lastMiss === dayShift(now.date, -1) ? (c.miss || 0) + 1 : 1; c.lastMiss = now.date;
          const third = c.miss >= 3;
          if (await push(env, helperSubs(c), { title: `${c.label} hasn’t checked in yet`, body: third ? `It’s the third day in a row, so a call is a good idea. We’ll pause the daily check-in now so nobody gets nagged; ${c.label} can restart it anytime.` : c.kid ? `It’s past ${chkClock(c.by)}. Maybe still out, or the phone is on silent. A quick call or text? Tap to let the family know you’ve got it.` : 'Usually it’s nothing: a busy morning or a phone in another room. A quick call to say hi? Tap to let the family know you’ve got it.', url: CHK_URL, ttl: 8 * 3600 })) sent++;
          sent += await mailHelpers(env, c, 'late', { third }).catch(() => 0);
          if (third) { c.pausedUntil = '9999-12-31'; c.auto = true; if (c.owner && UUID.test(c.owner)) await push(env, [c.owner], { title: 'Daily check-in is paused', body: 'No worries. Tap “I’m OK” in Sanivius whenever you like to start it again.', url: 'https://sanivius.com/#checkin', ttl: 24 * 3600 }); }
        }
      }
      if (changed) await env.PRO_KV.put(k.name, JSON.stringify(c), { expirationTtl: 400 * 86400 });
    }
    cursor = page.list_complete ? null : page.cursor;
  } while (cursor);
  return sent;
}
// ---- Email backup for check-in notes: family members who don't have the app (or notifications) can get the
// same calm notes by email. Each address must be confirmed from the email itself, every email has a one-click
// stop link, and a check-in holds at most 5 addresses. Sent through Brevo, the same service as the daily email.
const EMAIL_RE = /^[^\s@<>"'(),;:]{1,64}@[A-Za-z0-9.-]{1,190}\.[A-Za-z]{2,24}$/;
function tok() { const a = new Uint8Array(18); crypto.getRandomValues(a); return btoa(String.fromCharCode(...a)).replace(/[+/=]/g, (x) => ({ '+': '-', '/': '_', '=': '' }[x])); }
const escH = (s) => String(s).replace(/[&<>"]/g, (x) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[x]));
function mailLink(base, cid, t, a) { return `${base}/m/${a}?c=${encodeURIComponent(cid)}&t=${encodeURIComponent(t)}`; }
export function checkinMail(kind, c, e, base, extra = {}) {
  const L = escH(c.label), stop = mailLink(base, c.cid, e.tok, 'stop');
  const btn = (href, txt, bg) => `<a href="${href}" style="display:inline-block;margin:6px 8px 6px 0;padding:12px 18px;border-radius:12px;background:${bg};color:#fff;font-weight:700;text-decoration:none;font-size:16px">${txt}</a>`;
  let subject, lead, body, actions = '';
  if (kind === 'confirm') {
    subject = `Confirm: check-in notes for ${c.label}`;
    lead = extra.by && extra.by === c.label ? `${L} added this email to their daily check-in on Sanivius.` : `${escH(extra.by || 'Someone in your family')} added this email to ${L}’s daily check-in on Sanivius.`;
    body = `If ${L} hasn’t checked in by ${chkClock(c.by)}, we’ll send you one calm note an hour later. Nothing else, and never ads.`;
    actions = btn(mailLink(base, c.cid, e.tok, 'confirm'), 'Yes, send me these notes', '#1F5FCC') + '<p style="font-size:15px;line-height:1.5;color:#5B6472;margin:10px 0 0">Didn’t expect this? Just ignore it. We won’t email you again.</p>';
  } else if (kind === 'late') {
    subject = `${c.label} hasn’t checked in yet`;
    lead = extra.third ? `It’s the third day in a row, so a call is a good idea.` : c.kid ? `It’s past ${chkClock(c.by)}. Maybe still out, or the phone is on silent.` : 'Usually it’s nothing: a busy morning or a phone in another room.';
    body = extra.third ? `We’ve paused the daily check-in so nobody gets nagged. ${L} can restart it anytime.` : (c.kid ? 'A quick call or text?' : 'A quick call to say hi?') + ' Tap below so the rest of the family knows, and nobody piles on.';
    actions = extra.third ? '' : btn(mailLink(base, c.cid, e.tok, 'calling'), `I’ll call ${L}`, '#B3261E') + btn(mailLink(base, c.cid, e.tok, 'fine'), 'All good, we talked', '#17603A');
  } else if (kind === 'calling') { subject = `${extra.by} is calling ${c.label}`; lead = 'No need for everyone to call.'; body = 'We’ll let you know when they’ve talked.'; }
  else { subject = `${c.label} is OK`; lead = extra.by ? `${escH(extra.by)} checked in with ${L}. All good.` : `${L} checked in. All good today.`; body = ''; }
  const html = `<!doctype html><html><body style="margin:0;background:#F5F7FA;font-family:-apple-system,Segoe UI,Roboto,Arial,sans-serif;color:#101828"><div style="max-width:520px;margin:0 auto;padding:24px 18px">` +
    `<p style="font-weight:800;font-size:18px;margin:0 0 14px;color:#1F5FCC">Sanivius</p><div style="background:#fff;border:1px solid #E4E7EC;border-radius:16px;padding:20px">` +
    `<h1 style="font-size:22px;line-height:1.25;margin:0 0 10px">${escH(subject)}</h1><p style="font-size:16px;line-height:1.5;margin:0 0 8px">${lead}</p>${body ? `<p style="font-size:16px;line-height:1.5;margin:0 0 8px">${body}</p>` : ''}${actions}</div>` +
    `<p style="font-size:13px;color:#5B6472;line-height:1.5;margin:16px 4px 0">` + (kind === 'confirm' ? 'Someone in your family entered this address on ' : `You get this because you follow ${L}’s daily check-in on `) + `<a href="https://sanivius.com/" style="color:#1F5FCC">Sanivius</a>. ` +
    (kind === 'confirm' ? '' : `<a href="${stop}" style="color:#5B6472">Stop these emails</a>.`) + ' Sanivius is not an emergency service. In an emergency, call 911.</p></div></body></html>';
  const text = `${subject}\n\n${lead.replace(/<[^>]+>/g, '')}\n${body.replace(/<br>/g, '\n').replace(/<[^>]+>/g, '')}\n\n` +
    (kind === 'confirm' ? `Confirm: ${mailLink(base, c.cid, e.tok, 'confirm')}\n` : kind === 'late' && !extra.third ? `I'll call: ${mailLink(base, c.cid, e.tok, 'calling')}\nAll good, we talked: ${mailLink(base, c.cid, e.tok, 'fine')}\n` : '') +
    (kind === 'confirm' ? '' : `\nStop these emails: ${stop}\n`) + 'Sanivius is not an emergency service. In an emergency, call 911.';
  return { subject, html, text, stop };
}
async function sendMail(env, to, m) {
  const key = (String(env.BREVO_API_KEY || '').match(/xkeysib-[A-Za-z0-9-]+/) || [String(env.BREVO_API_KEY || '').trim()])[0];
  if (!key) return false;
  const r = await fetch('https://api.brevo.com/v3/smtp/email', { method: 'POST', headers: { 'api-key': key, 'content-type': 'application/json', accept: 'application/json' },
    body: JSON.stringify({ sender: { name: 'Sanivius', email: 'alerts@sanivius.com' }, to: [{ email: to }], subject: m.subject, htmlContent: m.html, textContent: m.text, headers: { 'List-Unsubscribe': `<${m.stop}>` }, tags: ['checkin'] }) });
  return r.ok;
}
function mailBase(env) { return env.PUBLIC_URL || 'https://sanivius-pro.elvisteg.workers.dev'; }
async function mailHelpers(env, c, kind, extra = {}, exceptTok = '') {
  const base = mailBase(env); let n = 0;
  for (const [addr, e] of Object.entries(c.emails || {})) if (e && e.ok && e.tok !== exceptTok && await sendMail(env, addr, checkinMail(kind, c, e, base, extra))) n++;
  return n;
}
function mailPage(title, text) {
  return new Response(`<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>${escH(title)} · Sanivius</title></head>` +
    `<body style="margin:0;background:#F5F7FA;font-family:-apple-system,Segoe UI,Roboto,Arial,sans-serif;color:#101828"><main style="max-width:480px;margin:40px auto;padding:0 18px"><p style="font-weight:800;font-size:18px;color:#1F5FCC">Sanivius</p>` +
    `<div style="background:#fff;border:1px solid #E4E7EC;border-radius:16px;padding:22px"><h1 style="font-size:24px;margin:0 0 10px">${escH(title)}</h1><p style="font-size:17px;line-height:1.5;margin:0">${text}</p></div>` +
    `<p style="margin:18px 4px"><a href="https://sanivius.com/" style="color:#1F5FCC;font-weight:700">Open Sanivius</a></p></main></body></html>`, { status: 200, headers: { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-store', 'x-robots-tag': 'noindex' } });
}
// Links in the emails. They work without the app: confirm, "I'll call", "All good", stop.
async function mailLinkApi(env, url) {
  const a = url.pathname.slice(3), cid = url.searchParams.get('c') || '', t = url.searchParams.get('t') || '';
  if (!CHECKIN_ID.test(cid) || !/^[A-Za-z0-9_-]{16,40}$/.test(t)) return mailPage('This link has expired', 'Open Sanivius to see the latest.');
  const key = 'c:' + cid, c = JSON.parse((await env.PRO_KV.get(key)) || 'null'); if (c) c.cid = cid;
  const ent = c && Object.entries(c.emails || {}).find(([, e]) => e && e.tok === t);
  if (!c || !ent) return mailPage('This link has expired', 'You may have stopped these emails, or the check-in was turned off.');
  const [addr, e] = ent, L = escH(c.label);
  let now; try { now = localNow(c.tz); } catch { now = localNow('America/New_York'); }
  const save = () => env.PRO_KV.put(key, JSON.stringify(c), { expirationTtl: 400 * 86400 });
  if (a === 'confirm') { e.ok = true; await save(); return mailPage('You’re all set', `We’ll email you only if ${L} hasn’t checked in by ${chkClock(c.by)}, plus one line when it’s sorted. Every email has a stop link.`); }
  if (a === 'stop') { delete c.emails[addr]; await save(); return mailPage('Emails stopped', `You won’t get check-in emails for ${L} anymore.`); }
  if (a === 'calling' || a === 'fine') {
    if (!e.ok) { e.ok = true; }
    const name = e.name || 'Someone in the family', st = checkinStatus(c);
    if (st.status === 'ok') { await save(); return mailPage(`${c.label} is OK`, `${L} already checked in today. All good.`); }
    if (a === 'calling' && st.handled && st.handled.what === 'calling') { await save(); return mailPage(`${st.handled.by} is calling`, `${escH(st.handled.by)} is already calling ${L}. No need for everyone to call.`); }
    c.handled = { date: now.date, by: name, what: a, at: Date.now() };
    if (a === 'fine') { c.ok = now.date; c.okAt = Date.now(); c.okHow = 'helper'; c.okBy = name; c.miss = 0; if (c.auto) { c.pausedUntil = ''; c.auto = false; } }
    await save();
    await push(env, helperSubs(c), a === 'calling' ? { title: `${name} is calling ${c.label}`, body: 'No need for everyone to call. You’ll see the update in Sanivius.', url: CHK_URL, ttl: 4 * 3600 } : { title: `${c.label} is OK`, body: `${name} checked in with them. All good.`, url: CHK_URL, ttl: 8 * 3600 });
    await mailHelpers(env, c, a === 'calling' ? 'calling' : 'ok', { by: name }, e.tok);
    return mailPage(a === 'calling' ? 'Thanks for calling' : 'Thanks', a === 'calling' ? `The family knows you’re calling ${L}. When you’ve talked, tap “All good, we talked” in the email.` : `The family knows ${L} is OK.`);
  }
  return mailPage('This link has expired', 'Open Sanivius to see the latest.');
}
async function checkinApi(env, path, method, body, cors) {
  const g = /^\/checkin\/([A-Za-z0-9_-]+)$/.exec(path);
  if (g && method === 'GET') {
    if (!CHECKIN_ID.test(g[1])) return json({ error: 'Bad check-in' }, 400, cors);
    const c = JSON.parse((await env.PRO_KV.get('c:' + g[1])) || 'null');
    return c ? json(checkinStatus(c), 200, cors) : json({ error: 'Not found' }, 404, cors);
  }
  if (method !== 'POST') return null;
  const cid = String(body.cid || ''); if (!CHECKIN_ID.test(cid)) return json({ error: 'Bad check-in' }, 400, cors);
  const key = 'c:' + cid, c = JSON.parse((await env.PRO_KV.get(key)) || 'null'); if (c) c.cid = cid;
  const store = async (x) => { await env.PRO_KV.put(key, JSON.stringify(x), { expirationTtl: 400 * 86400 }); return json(checkinStatus(x), 200, cors); };
  if (path === '/checkin/ask') {
    // "Ask for check-ins": a family member makes a personal link for someone. Nothing runs (no reminders, no
    // notes) until that person opens the link and says yes. An unanswered request expires after 30 days.
    if (c && c.by) return json({ error: 'This check-in is already on' }, 409, cors);
    const sub = UUID.test(String(body.sub || '')) ? String(body.sub) : '', from = shortName(body.from, '');
    const x = { label: shortName(body.label, 'Your family member'), kid: body.kid === true, req: { from, at: Date.now() }, helpers: sub ? { [sub]: { name: from, daily: false } } : {}, miss: 0 };
    await env.PRO_KV.put(key, JSON.stringify(x), { expirationTtl: 30 * 86400 });
    return json(checkinStatus(x), 200, cors);
  }
  if (path === '/checkin') {
    if (body.on === false) { await env.PRO_KV.delete(key); return json({ ok: true, off: true }, 200, cors); }
    const tz = String(body.tz || ''); try { new Intl.DateTimeFormat('en-US', { timeZone: tz }); } catch { return json({ error: 'Bad time zone' }, 400, cors); }
    const by = String(body.by || ''); if (!HHMM.test(by)) return json({ error: 'Bad time' }, 400, cors);
    const owner = UUID.test(String(body.sub || '')) ? String(body.sub) : (c && c.owner) || '';
    const accepted = !!(c && !c.by && c.req);  // saying yes to a family member's link: keep the name they use
    const label = accepted ? c.label : shortName(body.label, 'Your family member');
    const res = await store({ ...(c || { helpers: {}, miss: 0 }), tz, by, grace: 60, label, owner, kid: accepted ? !!c.kid : body.kid === true });
    if (accepted) await push(env, helperSubs(c, owner), { title: `${label} said yes to daily check-ins`, body: `You’ll see each day when ${label} checks in, and get one calm note if not by ${chkClock(by)}.`, url: CHK_URL, ttl: 24 * 3600 }).catch(() => 0);
    return res;
  }
  if (!c) return json({ error: 'Not found' }, 404, cors);
  let now; try { now = localNow(c.tz); } catch { now = localNow('America/New_York'); }
  if (path === '/checkin/ok') {
    if (body.as === 'helper') {
      const what = body.what === 'calling' ? 'calling' : 'fine', name = shortName(body.name, 'Someone in the family'), from = UUID.test(String(body.sub || '')) ? String(body.sub) : '';
      c.handled = { date: now.date, by: name, what, at: Date.now() };
      if (what === 'fine') { c.ok = now.date; c.okAt = Date.now(); c.okHow = 'helper'; c.okBy = name; c.miss = 0; if (c.auto) { c.pausedUntil = ''; c.auto = false; } }
      await mailHelpers(env, c, what === 'calling' ? 'calling' : 'ok', { by: name }).catch(() => 0);
      await push(env, helperSubs(c, from), what === 'calling' ? { title: `${name} is calling ${c.label}`, body: 'No need for everyone to call. You’ll see the update in Sanivius.', url: CHK_URL, ttl: 4 * 3600 } : { title: `${c.label} is OK`, body: `${name} checked in with them. All good.`, url: CHK_URL, ttl: 8 * 3600 });
      return store(c);
    }
    const already = c.ok === now.date, wereTold = c.sent && c.sent.date === now.date && c.sent.helpers;
    c.ok = now.date; c.okAt = Date.now(); c.okHow = body.how === 'dose' || body.how === 'open' ? body.how : 'ok'; c.okBy = ''; c.miss = 0;
    if (c.pausedUntil && c.auto) { c.pausedUntil = ''; c.auto = false; }
    if (!already && wereTold) { await push(env, helperSubs(c), { title: `${c.label} checked in`, body: 'All good today.', url: CHK_URL, ttl: 8 * 3600 }); await mailHelpers(env, c, 'ok').catch(() => 0); }
    else if (!already) {  // helpers who asked for a quiet daily "all good"
      const daily = Object.entries(c.helpers || {}).filter(([s, h]) => h && h.daily && UUID.test(s)).map(([s]) => s);
      if (daily.length) await push(env, daily, { title: `${c.label} checked in ✓`, body: c.okHow === 'dose' ? 'Marked their medicines. All good today.' : c.okHow === 'open' ? 'Opened Sanivius. All good today.' : 'All good today.', url: CHK_URL, ttl: 8 * 3600 });
    }
    return store(c);
  }
  if (path === '/checkin/pause') {
    const days = Math.round(+body.days);
    if (days < 0) { c.pausedUntil = ''; c.auto = false; c.skip = ''; }
    else if (days === 0) c.skip = now.date;
    else c.pausedUntil = dayShift(now.date, Math.min(days, 30));
    return store(c);
  }
  if (path === '/checkin/email') {
    const addr = String(body.email || '').trim().toLowerCase(); if (!EMAIL_RE.test(addr)) return json({ error: 'Please check the email address' }, 400, cors);
    c.emails = c.emails || {};
    if (body.on === false) { delete c.emails[addr]; return store(c); }
    const had = c.emails[addr];
    if (!had && Object.keys(c.emails).length >= 5) return json({ error: 'This check-in already has 5 email addresses' }, 400, cors);
    if (had && had.ok) return store(c);
    if (had && Date.now() - (had.at || 0) < 10 * 60000) return json({ error: 'We just sent a confirmation. Please check that inbox (and spam).' }, 429, cors);
    const e = { name: shortName(body.name, ''), tok: tok(), ok: false, at: Date.now() };
    c.emails[addr] = e;
    const sentOk = await sendMail(env, addr, checkinMail('confirm', c, e, mailBase(env), { by: shortName(body.by || body.name, '') }));
    if (!sentOk) { delete c.emails[addr]; return json({ error: 'We couldn’t send the email just now. Please try again later.' }, 502, cors); }
    return store(c);
  }
  if (path === '/checkin/follow') {
    const sub = String(body.sub || ''); if (!UUID.test(sub)) return json({ error: 'Turn on notifications first' }, 400, cors);
    c.helpers = c.helpers || {};
    if (body.on === false) delete c.helpers[sub]; else if (Object.keys(c.helpers).length < 10 || c.helpers[sub]) c.helpers[sub] = { name: shortName(body.name, ''), daily: body.daily === true };
    return store(c);
  }
  return null;
}

async function push(env, subs, msg) {
  if (!subs.length || !env.ONESIGNAL_API_KEY || !env.ONESIGNAL_APP_ID) return false;
  const r = await fetch('https://api.onesignal.com/notifications', {
    method: 'POST', headers: { Authorization: 'Key ' + env.ONESIGNAL_API_KEY, 'Content-Type': 'application/json', Accept: 'application/json' },
    body: JSON.stringify({ app_id: env.ONESIGNAL_APP_ID, target_channel: 'push', include_subscription_ids: subs.slice(0, 2000), headings: { en: msg.title }, contents: { en: msg.body }, url: msg.url || 'https://sanivius.com/#check', ttl: msg.ttl || 86400 }),
  });
  return r.ok;
}

function json(body, status, cors) { return new Response(JSON.stringify(body), { status, headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store', ...cors } }); }

async function limited(env, ip, what, max) {
  const k = `rl:${what}:${ip}:${Math.floor(Date.now() / 60000)}`;
  const n = +(await env.PRO_KV.get(k)) || 0;
  if (n >= max) return true;
  await env.PRO_KV.put(k, String(n + 1), { expirationTtl: 120 });
  return false;
}

async function setWatch(env, sub, raw) {
  const items = (Array.isArray(raw) ? raw : []).map(normItem).filter(Boolean).filter((x, i, a) => a.findIndex((y) => y.key === x.key) === i).slice(0, MAX_ITEMS);
  const prev = JSON.parse((await env.PRO_KV.get('w:' + sub)) || '[]');
  const keys = items.map((x) => x.key);
  for (const k of prev.filter((k) => !keys.includes(k))) {  // stopped watching
    const rec = JSON.parse((await env.PRO_KV.get('i:' + k)) || 'null'); if (!rec) continue;
    rec.subs = rec.subs.filter((s) => s !== sub);
    if (rec.subs.length) await env.PRO_KV.put('i:' + k, JSON.stringify(rec)); else await env.PRO_KV.delete('i:' + k);
  }
  for (const it of items) {
    const rec = JSON.parse((await env.PRO_KV.get('i:' + it.key)) || 'null') || { it: { ...it, label: undefined }, subs: [], labels: {}, seen: null, last: 0 };
    if (!rec.subs.includes(sub)) rec.subs.push(sub);
    rec.labels = rec.labels || {}; rec.labels[sub] = it.label;
    await env.PRO_KV.put('i:' + it.key, JSON.stringify(rec));
  }
  if (keys.length) await env.PRO_KV.put('w:' + sub, JSON.stringify(keys)); else await env.PRO_KV.delete('w:' + sub);
  return keys.length;
}

// Check watched items that are due; push new recalls to the phones that watch them.
export async function runWatch(env, now = Date.now()) {
  let checked = 0, sent = 0, cursor;
  do {
    const page = await env.PRO_KV.list({ prefix: 'i:', cursor, limit: 500 });
    for (const k of page.keys) {
      if (checked >= PER_RUN) return { checked, sent };
      const rec = JSON.parse((await env.PRO_KV.get(k.name)) || 'null');
      if (!rec || now - (rec.last || 0) < CHECK_EVERY) continue;
      checked++;
      let rows;
      try { rows = await checkItem(rec.it); } catch { rec.last = now - CHECK_EVERY + 3600e3; await env.PRO_KV.put(k.name, JSON.stringify(rec)); continue; }  // try again in an hour
      const fresh = rec.seen ? rows.filter((r) => !rec.seen.includes(r.id)) : [];
      rec.seen = rows.map((r) => r.id).concat(rec.seen || []).filter((x, i, a) => a.indexOf(x) === i).slice(0, 300);
      rec.last = now;
      await env.PRO_KV.put(k.name, JSON.stringify(rec));
      for (const r of fresh.slice(0, 2)) {
        const groups = {};  // same text for phones that gave the same label
        for (const s of rec.subs) { const lab = (rec.labels || {})[s] || rec.it.key; (groups[lab] = groups[lab] || []).push(s); }
        for (const [lab, subs] of Object.entries(groups)) {
          if (await push(env, subs, alertText({ ...rec.it, label: lab }, r))) sent++;
          for (const s of subs) await env.PRO_KV.put('rl:' + s, JSON.stringify({ at: now, label: clean(lab, 40) }), { expirationTtl: 3 * 86400 });  // for the morning note
        }
      }
    }
    cursor = page.list_complete ? null : page.cursor;
  } while (cursor);
  return { checked, sent };
}

// ---- Morning note: one short note a day at the time the person picks. What's near their family today,
// whether anything they watch was recalled, and today's "Scam or real?". Built only from what the server
// already has: place codes, watch labels and the time of the last recall alert. Never medicines.
const ST_NAME = { AL: 'Alabama', AK: 'Alaska', AZ: 'Arizona', AR: 'Arkansas', CA: 'California', CO: 'Colorado', CT: 'Connecticut', DE: 'Delaware', DC: 'Washington, DC', FL: 'Florida', GA: 'Georgia', HI: 'Hawaii', ID: 'Idaho', IL: 'Illinois', IN: 'Indiana', IA: 'Iowa', KS: 'Kansas', KY: 'Kentucky', LA: 'Louisiana', ME: 'Maine', MD: 'Maryland', MA: 'Massachusetts', MI: 'Michigan', MN: 'Minnesota', MS: 'Mississippi', MO: 'Missouri', MT: 'Montana', NE: 'Nebraska', NV: 'Nevada', NH: 'New Hampshire', NJ: 'New Jersey', NM: 'New Mexico', NY: 'New York', NC: 'North Carolina', ND: 'North Dakota', OH: 'Ohio', OK: 'Oklahoma', OR: 'Oregon', PA: 'Pennsylvania', RI: 'Rhode Island', SC: 'South Carolina', SD: 'South Dakota', TN: 'Tennessee', TX: 'Texas', UT: 'Utah', VT: 'Vermont', VA: 'Virginia', WA: 'Washington', WV: 'West Virginia', WI: 'Wisconsin', WY: 'Wyoming', PR: 'Puerto Rico' };
export function placeName(p) {
  if (p.city) return p.city.split('|')[1] + ', ' + p.state;
  if (p.county) { const c = p.county.split('|')[1]; return (/(county|parish|borough|city)$/i.test(c) ? c : c + ' County') + ', ' + p.state; }
  return ST_NAME[p.state] || p.state;
}
const MORN_URL = 'https://sanivius.com/?am=1';
const SCAM_LINE = 'Today’s Scam or real? takes 10 seconds.';
export function morningText({ warns = [], places = [], nWatch = 0, recall = null, tz = 'America/New_York', now = new Date() }) {
  const names = places.map(placeName).filter((x, i, a) => a.indexOf(x) === i);
  const where = names.length ? names.slice(0, 2).join(' and ') + (names.length > 2 ? ` and ${names.length - 2} more` : '') : '';
  const recLine = recall ? `New recall for ${recall.label || 'something you watch'}. Tap to see what to do.` : nWatch ? `No new recalls for the ${nWatch} ${nWatch === 1 ? 'thing' : 'things'} you watch.` : '';
  if (warns.length) {
    const top = warnText(warns[0].w, warns[0].p, tz, now);
    const more = warns.length > 1 ? `And ${warns.length - 1} more where your family lives. ` : '';
    return { title: 'Good morning · ' + top.title.replace(/^⚠\s*/, '⚠ '), body: clean([top.body, more.trim(), recall ? recLine : ''].filter(Boolean).join(' '), 230), url: MORN_URL, ttl: 6 * 3600 };
  }
  const title = recall ? 'Good morning · 1 new recall' : places.length || nWatch ? 'Good morning · All clear today' : 'Good morning from Sanivius';
  const parts = [];
  if (where) parts.push(`No warnings near ${where}.`);
  if (recLine) parts.push(recLine);
  parts.push(SCAM_LINE);
  if (!places.length && !nWatch) parts.push('Add where your family lives to get local warnings here.');
  return { title, body: clean(parts.join(' '), 230), url: MORN_URL, ttl: 6 * 3600 };
}
export function morningDue(meta, d = new Date()) {
  if (!meta || !HHMM.test(meta.at || '')) return null;
  let now; try { now = localNow(meta.tz || 'America/New_York', d); } catch { return null; }
  if (meta.last === now.date) return null;
  const late = mins(now.hhmm) - mins(meta.at);
  return late >= 0 && late <= 180 ? now.date : null;  // send within 3 hours of the chosen time, once a day
}
export async function runMorning(env, d = new Date()) {
  let warnings = null, cursor, sent = 0; const groups = new Map();
  do {
    const page = await env.PRO_KV.list({ prefix: 'm:', cursor, limit: 1000 });
    for (const k of page.keys) {
      const meta = k.metadata || {}, date = morningDue(meta, d); if (!date) continue;
      const sub = k.name.slice(2);
      if (warnings === null) { try { const r = await fetch(WARN_URL, { cf: { cacheTtl: 120 } }); warnings = r.ok ? ((await r.json()).warnings || []).filter((w) => w.tier === 'Warning' || (w.tier === 'Watch' && w.kind !== 'wastewater')) : []; } catch { warnings = []; } }
      const pr = JSON.parse((await env.PRO_KV.get('p:' + sub)) || 'null'), places = (pr && pr.places) || [];
      const nWatch = (JSON.parse((await env.PRO_KV.get('w:' + sub)) || '[]') || []).length;
      const rl = JSON.parse((await env.PRO_KV.get('rl:' + sub)) || 'null'), recall = rl && d.getTime() - rl.at < 26 * 3600e3 ? rl : null;
      const warns = []; for (const p of places) for (const w of warnings) if (covers(w, p) && !warns.some((x) => x.w.key === w.key)) warns.push({ w, p });
      warns.sort((a, b) => b.w.score - a.w.score);
      const msg = morningText({ warns, places, nWatch, recall, tz: meta.tz, now: d }), gk = JSON.stringify(msg);
      if (!groups.has(gk)) groups.set(gk, { msg, subs: [] }); groups.get(gk).subs.push(sub);
      await env.PRO_KV.put(k.name, '', { metadata: { ...meta, last: date } });
    }
    cursor = page.list_complete ? null : page.cursor;
  } while (cursor);
  for (const g of groups.values()) if (await push(env, g.subs, g.msg)) sent += g.subs.length;
  return { sent };
}
export async function runReminders(env, d = new Date()) {
  const groups = {}, refill = {}; let cursor;
  do {
    const page = await env.PRO_KV.list({ prefix: 'r:', cursor, limit: 1000 });
    for (const k of page.keys) {
      const meta = k.metadata || {}; const due = dueTimes(meta, d), low = refillDue(meta, d); if (!due.length && !low.length) continue;
      const sub = k.name.slice(2);
      for (const x of due) { const nm = slotName(x.t); (groups[nm] = groups[nm] || []).push(sub); }
      if (low.length) { const n = Math.min(...low.map((x) => x.left)); (refill[n] = refill[n] || []).push(sub); }
      meta.sent = (meta.sent || []).concat(due.map((x) => x.key)).slice(-12);
      meta.rsent = (meta.rsent || []).concat(low.map((x) => x.key)).slice(-12);
      await env.PRO_KV.put(k.name, '', { metadata: meta });
    }
    cursor = page.list_complete ? null : page.cursor;
  } while (cursor);
  let sent = 0;
  for (const [nm, subs] of Object.entries(groups)) {
    if (await push(env, subs, { title: 'Medicine time', body: `${nm[0].toUpperCase() + nm.slice(1)} medicines are due. Open Sanivius to mark them taken.`, url: 'https://sanivius.com/#check', ttl: 3600 })) sent += subs.length;
  }
  for (const [n, subs] of Object.entries(refill)) { if (await push(env, subs, refillText(+n))) sent += subs.length; }
  return { sent };
}

export default {
  async fetch(req, env) {
    const origin = req.headers.get('Origin') || '', url = new URL(req.url);
    const cors = ORIGINS.includes(origin) ? { 'access-control-allow-origin': origin, 'access-control-allow-methods': 'GET, POST, PUT, DELETE, OPTIONS', 'access-control-allow-headers': 'content-type', vary: 'Origin' } : {};
    if (req.method === 'OPTIONS') return new Response(null, { status: 204, headers: cors });
    if (url.pathname === '/' || url.pathname === '/health') return json({ ok: true, service: 'sanivius-pro' }, 200, cors);
    if (req.method === 'GET' && /^\/m\/(confirm|stop|calling|fine)$/.test(url.pathname)) {  // links inside check-in emails
      if (await limited(env, req.headers.get('CF-Connecting-IP') || 'unknown', 'mail', 30)) return mailPage('Please wait a minute', 'Too many taps. Try again in a minute.');
      return mailLinkApi(env, url);
    }
    if (!cors['access-control-allow-origin']) return json({ error: 'Not allowed from this site' }, 403, cors);
    const ip = req.headers.get('CF-Connecting-IP') || 'unknown';
    if (await limited(env, ip, 'all', 60)) return json({ error: 'Too many requests. Try again in a minute.' }, 429, cors);
    let body = {};
    if (req.method === 'POST' || req.method === 'PUT') {
      const text = await req.text(); if (text.length > MAX_BLOB + 4096) return json({ error: 'Too large' }, 413, cors);
      try { body = JSON.parse(text || '{}'); } catch { return json({ error: 'Bad request' }, 400, cors); }
    }

    if (url.pathname === '/watch' && req.method === 'POST') {
      const sub = String(body.sub || ''); if (!UUID.test(sub)) return json({ error: 'Turn on notifications first' }, 400, cors);
      const n = await setWatch(env, sub, body.items);
      return json({ ok: true, watching: n }, 200, cors);
    }
    if (url.pathname === '/remind' && req.method === 'POST') {
      const sub = String(body.sub || ''); if (!UUID.test(sub)) return json({ error: 'Turn on notifications first' }, 400, cors);
      const tz = String(body.tz || ''); try { new Intl.DateTimeFormat('en-US', { timeZone: tz }); } catch { return json({ error: 'Bad time zone' }, 400, cors); }
      const times = (Array.isArray(body.times) ? body.times : []).map(String).filter((t) => /^([01]\d|2[0-3]):[0-5]\d$/.test(t)).filter((t, i, a) => a.indexOf(t) === i).sort().slice(0, 8);
      const refills = (Array.isArray(body.refills) ? body.refills : []).map(String).filter((t) => /^20\d\d-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$/.test(t)).filter((t, i, a) => a.indexOf(t) === i).sort().slice(0, 12);
      if (!times.length && !refills.length) { await env.PRO_KV.delete('r:' + sub); return json({ ok: true, reminders: 0, refills: 0 }, 200, cors); }
      const old = (await env.PRO_KV.getWithMetadata('r:' + sub)).metadata || {};
      await env.PRO_KV.put('r:' + sub, '', { metadata: { tz, times, sent: old.sent || [], refills, rsent: (old.rsent || []).filter((k) => refills.includes(k.slice(0, 10))) } });
      return json({ ok: true, reminders: times.length, refills: refills.length }, 200, cors);
    }
    if (url.pathname === '/places' && req.method === 'POST') {
      const sub = String(body.sub || ''); if (!UUID.test(sub)) return json({ error: 'Turn on notifications first' }, 400, cors);
      const tz = String(body.tz || 'America/New_York'); try { new Intl.DateTimeFormat('en-US', { timeZone: tz }); } catch { return json({ error: 'Bad time zone' }, 400, cors); }
      const places = normPlaces(body.places);
      if (!places.length) { await env.PRO_KV.delete('p:' + sub); return json({ ok: true, places: 0 }, 200, cors); }
      await env.PRO_KV.put('p:' + sub, JSON.stringify({ tz, places }));
      return json({ ok: true, places: places.length }, 200, cors);
    }
    if (url.pathname === '/morning' && req.method === 'POST') {
      const sub = String(body.sub || ''); if (!UUID.test(sub)) return json({ error: 'Turn on notifications first' }, 400, cors);
      if (body.on === false) { await env.PRO_KV.delete('m:' + sub); return json({ ok: true, on: false }, 200, cors); }
      const tz = String(body.tz || ''); try { new Intl.DateTimeFormat('en-US', { timeZone: tz }); } catch { return json({ error: 'Bad time zone' }, 400, cors); }
      const at = String(body.at || ''); if (!HHMM.test(at)) return json({ error: 'Bad time' }, 400, cors);
      const old = (await env.PRO_KV.getWithMetadata('m:' + sub)).metadata || {};
      await env.PRO_KV.put('m:' + sub, '', { metadata: { tz, at, last: old.last || '' } });
      return json({ ok: true, on: true, at }, 200, cors);
    }
    if (url.pathname === '/checkin' || url.pathname.startsWith('/checkin/')) {
      if (url.pathname === '/checkin/ask' && await limited(env, ip, 'cask', 12)) return json({ error: 'Too many requests. Try again in a minute.' }, 429, cors);
      if (url.pathname === '/checkin/email' && await limited(env, ip, 'cem', 3)) return json({ error: 'Too many requests. Try again in a minute.' }, 429, cors); const r = await checkinApi(env, url.pathname, req.method, body, cors); if (r) return r; }
    const fm = /^\/family\/([A-Za-z0-9_-]+)$/.exec(url.pathname);
    if (fm) {
      const id = fm[1]; if (!FAMILY_ID.test(id)) return json({ error: 'Bad family code' }, 400, cors);
      const cur = JSON.parse((await env.PRO_KV.get('f:' + id)) || 'null');
      if (req.method === 'GET') return cur ? json({ v: cur.v, blob: cur.blob }, 200, cors) : json({ error: 'Not found' }, 404, cors);
      if (req.method === 'PUT') {
        if (await limited(env, ip, 'fam', 20)) return json({ error: 'Too many changes. Try again in a minute.' }, 429, cors);
        const blob = String(body.blob || ''); if (!blob || blob.length > MAX_BLOB || !/^[A-Za-z0-9+/=._-]+$/.test(blob)) return json({ error: 'Bad data' }, 400, cors);
        const v = +body.v || 0;
        if (cur && cur.v !== v - 1) return json({ error: 'conflict', v: cur.v, blob: cur.blob }, 409, cors);
        await env.PRO_KV.put('f:' + id, JSON.stringify({ v, blob, t: Date.now() }), { expirationTtl: 400 * 86400 });
        return json({ ok: true, v }, 200, cors);
      }
      if (req.method === 'DELETE') { await env.PRO_KV.delete('f:' + id); return json({ ok: true }, 200, cors); }
    }
    return json({ error: 'Not found' }, 404, cors);
  },
  async scheduled(event, env, ctx) {
    ctx.waitUntil((async () => { await runReminders(env); await runCheckins(env).catch(() => {}); await runMorning(env).catch(() => {}); await runWarnings(env).catch(() => {}); await runWatch(env); })());
  },
};
