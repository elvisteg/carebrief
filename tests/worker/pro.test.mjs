// Run: node tests/worker/pro.test.mjs  (no network: KV, NHTSA/CPSC/FDA and OneSignal are stand-ins)
import assert from 'node:assert/strict';
import worker, { normItem, dueTimes, slotName, runWatch, runReminders, alertText, refillDue, refillText } from '../../pro/pro.js';

function KV() {
  const m = new Map();
  return { m,
    get: async (k) => (m.has(k) ? m.get(k).v : null),
    getWithMetadata: async (k) => (m.has(k) ? { value: m.get(k).v, metadata: m.get(k).meta } : { value: null, metadata: null }),
    put: async (k, v, o = {}) => { m.set(k, { v, meta: o.metadata }); },
    delete: async (k) => { m.delete(k); },
    list: async ({ prefix = '', limit = 1000 }) => ({ keys: [...m.keys()].filter((k) => k.startsWith(prefix)).sort().slice(0, limit).map((k) => ({ name: k, metadata: m.get(k).meta })), list_complete: true }),
  };
}
const kv = KV();
const env = { PRO_KV: kv, ONESIGNAL_API_KEY: 'k'.repeat(48), ONESIGNAL_APP_ID: '360b57a0-5127-494a-981d-f3fc5bceebc7' };
const pushes = [];
let nhtsa = [{ NHTSACampaignNumber: '20V314000', Component: 'FUEL SYSTEM', ReportReceivedDate: '28/05/2020' }];
globalThis.fetch = async (url, opts = {}) => {
  url = String(url);
  if (url.startsWith('https://api.onesignal.com/')) { pushes.push(JSON.parse(opts.body)); return new Response('{"id":"x"}'); }
  if (url.startsWith('https://api.nhtsa.gov/')) return new Response(JSON.stringify({ results: nhtsa }));
  if (url.startsWith('https://www.saferproducts.gov/')) return new Response(JSON.stringify([{ RecallID: 1, Title: 'Graco Recalls Cribs', Manufacturers: [{ Name: 'Graco' }] }, { RecallID: 2, Title: 'Other crib' }]));
  if (url.startsWith('https://api.fda.gov/')) return url.includes('reason_for_recall') ? new Response(JSON.stringify({ results: [{ recall_number: 'F-1', product_description: 'Cookies', reason_for_recall: 'Undeclared milk', status: 'Ongoing' }] })) : new Response('{}', { status: 404 });
  throw new Error('unexpected ' + url);
};
const SUB = '11111111-2222-4333-8444-555555555555', SUB2 = '66666666-7777-4888-9999-000000000000';
const call = (path, method = 'GET', body, origin = 'https://sanivius.com') => worker.fetch(new Request('https://pro.example' + path, { method, headers: { Origin: origin, 'CF-Connecting-IP': '1.2.3.4', 'content-type': 'application/json' }, body: body ? JSON.stringify(body) : undefined }), env);

// items: valid ones kept, medicines and junk refused
assert.equal(normItem({ t: 'car', year: '2018', make: 'Honda', model: 'Civic' }).key, 'car|2018|honda|civic');
assert.equal(normItem({ t: 'med', name: 'metformin' }), null, 'medicines never accepted');
assert.equal(normItem({ t: 'allergy', allergen: 'Milk' }).key, 'allergy|milk');
assert.equal(normItem({ t: 'allergy', allergen: 'gluten-ish' }), null);
assert.equal(normItem({ t: 'pet', brand: '' }), null);

// watch
let r = await call('/watch', 'POST', { sub: SUB, items: [{ t: 'car', year: '2018', make: 'Honda', model: 'Civic', label: '2018 Honda Civic' }, { t: 'gear', product: 'crib', brand: 'Graco', label: 'Graco crib' }, { t: 'allergy', allergen: 'Milk' }, { t: 'med', name: 'Lipitor' }] });
assert.equal(r.status, 200); assert.equal((await r.json()).watching, 3);
assert.ok(![...kv.m.keys()].some((k) => /lipitor/i.test(k + JSON.stringify(kv.m.get(k)))), 'no medicine stored');
await call('/watch', 'POST', { sub: SUB2, items: [{ t: 'car', year: '2018', make: 'honda', model: 'civic', label: 'Our Civic' }] });
assert.equal(JSON.parse(kv.m.get('i:car|2018|honda|civic').v).subs.length, 2, 'one shared record per car');
r = await call('/watch', 'POST', { sub: 'not-a-sub', items: [] }); assert.equal(r.status, 400);
r = await call('/watch', 'POST', { sub: SUB, items: [] }, 'https://evil.example'); assert.equal(r.status, 403);

// first check: remembers current recalls, sends nothing
let w = await runWatch(env); assert.equal(w.checked, 3); assert.equal(pushes.length, 0, 'no alerts for old recalls');
// a new car recall appears; checks are due again
nhtsa = nhtsa.concat([{ NHTSACampaignNumber: '26V900000', Component: 'AIR BAGS', ReportReceivedDate: '20/12/2026' }]);
w = await runWatch(env, Date.now() + 7 * 3600e3);
assert.equal(pushes.length, 2, 'one push per label group');
assert.ok(pushes.some((p) => p.headings.en === '⚠ Recall: your 2018 Honda Civic' && p.include_subscription_ids[0] === SUB));
assert.ok(pushes.some((p) => p.headings.en === '⚠ Recall: your Our Civic' && p.include_subscription_ids[0] === SUB2));
assert.ok(/air bags/i.test(pushes[0].contents.en) && /free/.test(pushes[0].contents.en));
pushes.length = 0; w = await runWatch(env, Date.now() + 14 * 3600e3); assert.equal(pushes.length, 0, 'no repeats');
// stop watching: SUB removed everywhere, records with no phones deleted
await call('/watch', 'POST', { sub: SUB, items: [] });
assert.ok(!kv.m.has('w:' + SUB) && !kv.m.has('i:gear|crib|graco') && kv.m.has('i:car|2018|honda|civic'));

// reminders: times only
r = await call('/remind', 'POST', { sub: SUB, tz: 'America/New_York', times: ['08:00', '20:00', '20:00', 'bad'] });
assert.equal((await r.json()).reminders, 2);
assert.deepEqual(kv.m.get('r:' + SUB).meta.times, ['08:00', '20:00']);
assert.equal(slotName('08:00'), 'morning'); assert.equal(slotName('20:00'), 'bedtime'); assert.equal(slotName('17:30'), 'evening');
const at = new Date('2026-12-26T13:05:00Z');  // 8:05 AM in New York
assert.deepEqual(dueTimes({ tz: 'America/New_York', times: ['08:00', '20:00'] }, at).map((x) => x.t), ['08:00']);
pushes.length = 0; await runReminders(env, at);
assert.equal(pushes.length, 1); assert.equal(pushes[0].contents.en, 'Morning medicines are due. Open Sanivius to mark them taken.');
await runReminders(env, new Date('2026-12-26T13:10:00Z')); assert.equal(pushes.length, 1, 'sent once per day per time');
r = await call('/remind', 'POST', { sub: SUB, tz: 'Nowhere/Land', times: ['08:00'] }); assert.equal(r.status, 400);

// refill alerts: only run-out dates (never medicine names); one alert at 7 days left and one at 3, 9 am to 9 pm local
r = await call('/remind', 'POST', { sub: SUB2, tz: 'America/New_York', times: [], refills: ['2027-01-09', '2027-01-09', 'Lipitor', '2027-02-30x'] });
assert.deepEqual(await r.json(), { ok: true, reminders: 0, refills: 1 });
assert.ok(!JSON.stringify(kv.m.get('r:' + SUB2)).match(/lipitor/i), 'no medicine names stored');
const m2 = () => kv.m.get('r:' + SUB2).meta;
assert.deepEqual(refillDue(m2(), new Date('2027-01-01T15:00:00Z')), [], 'nothing at 8 days');
assert.deepEqual(refillDue(m2(), new Date('2027-01-02T12:00:00Z')), [], 'not before 9 am local');
assert.deepEqual(refillDue(m2(), new Date('2027-01-02T15:00:00Z')).map((x) => [x.key, x.left]), [['2027-01-09|7', 7]]);
pushes.length = 0; await runReminders(env, new Date('2027-01-02T15:00:00Z'));
assert.equal(pushes.length, 1); assert.equal(pushes[0].headings.en, 'Medicine running low: about 7 days left'); assert.match(pushes[0].contents.en, /call the pharmacy/);
assert.deepEqual(pushes[0].include_subscription_ids, [SUB2]);
await runReminders(env, new Date('2027-01-03T15:00:00Z')); assert.equal(pushes.length, 1, '7-day alert sent once');
await runReminders(env, new Date('2027-01-06T15:00:00Z')); assert.equal(pushes.length, 2); assert.match(pushes[1].headings.en, /about 3 days left/);
await runReminders(env, new Date('2027-01-08T15:00:00Z')); assert.equal(pushes.length, 2, '3-day alert sent once');
// re-sending the same dates keeps what was already sent; a refill (new date) starts fresh
await call('/remind', 'POST', { sub: SUB2, tz: 'America/New_York', refills: ['2027-01-09'] });
assert.deepEqual(m2().rsent, ['2027-01-09|7', '2027-01-09|3']);
await call('/remind', 'POST', { sub: SUB2, tz: 'America/New_York', refills: ['2027-02-08'] });
assert.deepEqual(m2().rsent, []);
// learned late (2 days left): one alert right away
assert.deepEqual(refillDue({ tz: 'America/New_York', refills: ['2027-02-08'] }, new Date('2027-02-06T15:00:00Z')).map((x) => x.key), ['2027-02-08|3']);
assert.match(refillText(0).title, /may run out today/); assert.match(refillText(1).title, /about 1 day left/);
await call('/remind', 'POST', { sub: SUB2, tz: 'America/New_York', times: [], refills: [] }); assert.ok(!kv.m.has('r:' + SUB2));

// family: encrypted blobs with versions
const FID = 'AbCdEfGhIjKlMnOpQrStUv';
r = await call('/family/' + FID); assert.equal(r.status, 404);
r = await call('/family/' + FID, 'PUT', { v: 1, blob: 'c2NyYW1ibGVk.aXY' }); assert.equal(r.status, 200);
r = await call('/family/' + FID, 'PUT', { v: 1, blob: 'b3RoZXI' }); assert.equal(r.status, 409, 'stale version is refused');
assert.equal((await r.json()).v, 1);
r = await call('/family/' + FID, 'PUT', { v: 2, blob: 'bmV3ZXI' }); assert.equal(r.status, 200);
r = await call('/family/' + FID); assert.deepEqual(await r.json(), { v: 2, blob: 'bmV3ZXI' });
r = await call('/family/' + FID, 'PUT', { v: 3, blob: '<script>' }); assert.equal(r.status, 400);
r = await call('/family/short'); assert.equal(r.status, 400);
assert.equal(alertText({ t: 'allergy', allergen: 'milk' }, { title: 'Cookies' }).title, '⚠ Allergy alert: undeclared milk');
console.log('all Pro server tests passed');

// food brands: normalized, checked against FDA food recalls (not pet food), clear alert text
{
  const { checkItem } = await import('../../pro/pro.js');
  assert.equal(normItem({ t: 'food', brand: '' }), null);
  const f = normItem({ t: 'food', brand: 'Gerber', product: 'Puffs', label: 'Gerber puffs' });
  assert.equal(f.key, 'food|gerber|puffs');
  const old = globalThis.fetch;
  globalThis.fetch = async () => new Response(JSON.stringify({ results: [
    { recall_number: 'F-9', status: 'Ongoing', product_description: 'Gerber puffs cereal snack', reason_for_recall: 'Possible foreign material' },
    { recall_number: 'F-8', status: 'Ongoing', product_description: 'Gerber oatmeal', reason_for_recall: 'Undeclared milk' },
    { recall_number: 'F-7', status: 'Ongoing', product_description: 'Gerber puffs dog treats', reason_for_recall: 'Salmonella' }] }), { status: 200 });
  const rows = await checkItem(f);
  globalThis.fetch = old;
  assert.deepEqual(rows.map((r) => r.id), ['f:F-9']);
  assert.equal(alertText(f, { title: 'Possible foreign material' }).title, '⚠ Food recall: Gerber puffs');
}
console.log('food ok');

// daily check-in: one friendly reminder, then one calm note to helpers, "I'll call" / "All good", auto-pause after 3 days
{
  const { runCheckins, dayShift, localNow } = await import('../../pro/pro.js');
  const CID = 'chkABCDEFGHIJKLMNOPQRSTUV', SUB3 = 'aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee';
  const today = localNow('America/New_York').date;
  const at = (hhmm, off = 0) => new Date(`${dayShift(today, off)}T${hhmm}:00-05:00`);
  const post = async (path, body) => (await call(path, 'POST', body)).json();
  let r = await post('/checkin', { cid: CID, sub: SUB, tz: 'America/New_York', by: '10:00', label: 'Papi' });
  assert.equal(r.label, 'Papi');
  assert.equal((await post('/checkin', { cid: 'bad', tz: 'America/New_York', by: '10:00' })).error, 'Bad check-in');
  await post('/checkin/follow', { cid: CID, sub: SUB2, name: 'Ana' });
  await post('/checkin/follow', { cid: CID, sub: SUB3, name: 'Luis' });
  pushes.length = 0;
  await runCheckins(env, at('09:00')); assert.equal(pushes.length, 0);
  await runCheckins(env, at('10:05')); assert.equal(pushes.length, 1); assert.equal(pushes[0].headings.en, 'Time for your daily check-in'); assert.deepEqual(pushes[0].include_subscription_ids, [SUB]);
  await runCheckins(env, at('10:20')); assert.equal(pushes.length, 1, 'the reminder goes once');
  await runCheckins(env, at('11:05')); assert.equal(pushes.length, 2); assert.equal(pushes[1].headings.en, 'Papi hasn’t checked in yet'); assert.deepEqual(pushes[1].include_subscription_ids.sort(), [SUB2, SUB3].sort());
  assert.doesNotMatch(pushes[1].contents.en, /miss|fail/i);
  await runCheckins(env, at('11:30')); assert.equal(pushes.length, 2, 'helpers are told once');
  r = await post('/checkin/ok', { cid: CID, as: 'helper', what: 'calling', name: 'Ana', sub: SUB2 });
  assert.equal(pushes[2].headings.en, 'Ana is calling Papi'); assert.deepEqual(pushes[2].include_subscription_ids, [SUB3], 'the one calling is not pinged');
  r = await post('/checkin/ok', { cid: CID, how: 'ok' });
  assert.equal(r.status, 'ok'); assert.equal(pushes[3].headings.en, 'Papi checked in'); assert.equal(pushes[3].include_subscription_ids.length, 2);
  await post('/checkin/ok', { cid: CID, how: 'dose' }); assert.equal(pushes.length, 4, 'a second check-in the same day is quiet');
  // three days in a row without a check-in: helpers each day, then a pause so nobody is nagged
  await post('/checkin', { cid: CID, on: false });
  const CID2 = 'chk2ABCDEFGHIJKLMNOPQRSTU';
  await post('/checkin', { cid: CID2, sub: SUB, tz: 'America/New_York', by: '09:00', label: 'Mom' });
  await post('/checkin/follow', { cid: CID2, sub: SUB2, name: 'Ana' });
  pushes.length = 0;
  for (const off of [1, 2, 3]) { await runCheckins(env, at('09:01', off)); await runCheckins(env, at('10:01', off)); }
  const helperNotes = pushes.filter((p) => p.headings.en === 'Mom hasn’t checked in yet');
  assert.equal(helperNotes.length, 3); assert.match(helperNotes[2].contents.en, /pause/);
  assert.ok(pushes.some((p) => p.headings.en === 'Daily check-in is paused'));
  pushes.length = 0; await runCheckins(env, at('09:01', 4)); await runCheckins(env, at('10:01', 4)); assert.equal(pushes.length, 0, 'paused: quiet');
  r = await (await call('/checkin/' + CID2)).json(); assert.equal(r.status, 'paused'); assert.equal(r.auto, true);
  r = await post('/checkin/ok', { cid: CID2, how: 'ok' }); assert.equal(r.status, 'ok'); assert.equal(r.paused, '');
  // skip today and pause a few days
  r = await post('/checkin/pause', { cid: CID2, days: 3 }); assert.equal(r.paused, dayShift(today, 3));
  r = await post('/checkin/pause', { cid: CID2, days: -1 }); assert.equal(r.paused, '');
  await post('/checkin/follow', { cid: CID2, sub: SUB2, on: false });
  r = await (await call('/checkin/' + CID2)).json(); assert.equal(r.helpers, 0);
  assert.equal((await post('/checkin', { cid: CID2, on: false })).off, true);
  assert.equal((await call('/checkin/' + CID2)).status, 404);
}
console.log('checkin ok');

// ---- Morning note ----
{
  const { morningText, morningDue, placeName, runMorning } = await import('../../pro/pro.js');
  assert.equal(placeName({ state: 'FL', county: 'FL|Pinellas', city: '' }), 'Pinellas County, FL');
  assert.equal(placeName({ state: 'TX', county: '', city: 'TX|Austin' }), 'Austin, TX');
  assert.equal(placeName({ state: 'OH', county: '', city: '' }), 'Ohio');
  // all clear, with places and watches
  let m = morningText({ places: [{ state: 'FL', county: 'FL|Pinellas', city: '' }], nWatch: 5 });
  assert.equal(m.title, 'Good morning · All clear today');
  assert.match(m.body, /No warnings near Pinellas County, FL\. No new recalls for the 5 things you watch\. Today’s Scam or real\?/);
  assert.ok(!/medic/i.test(m.body));
  // a recall in the last day
  m = morningText({ places: [], nWatch: 2, recall: { label: 'Graco car seat' } });
  assert.equal(m.title, 'Good morning · 1 new recall'); assert.match(m.body, /New recall for Graco car seat/);
  // nothing set up yet
  m = morningText({});
  assert.equal(m.title, 'Good morning from Sanivius'); assert.match(m.body, /Add where your family lives/);
  // due once, within 3 hours of the chosen time, in the person's time zone
  const at8 = { tz: 'America/New_York', at: '08:00', last: '' };
  assert.equal(morningDue(at8, new Date('2027-01-05T12:59:00Z')), null);          // 7:59 AM
  assert.equal(morningDue(at8, new Date('2027-01-05T13:05:00Z')), '2027-01-05'); // 8:05 AM
  assert.equal(morningDue({ ...at8, last: '2027-01-05' }, new Date('2027-01-05T13:20:00Z')), null);
  assert.equal(morningDue(at8, new Date('2027-01-05T16:30:00Z')), null);          // 11:30 AM: too late, skip today
  // API + run: one note, then none until tomorrow
  let r = await call('/morning', 'POST', { sub: SUB2, tz: 'America/New_York', at: '08:00' });
  assert.equal(r.status, 200);
  assert.equal((await call('/morning', 'POST', { sub: SUB2, tz: 'America/New_York', at: '25:00' })).status, 400);
  assert.equal((await call('/morning', 'POST', { sub: 'nope', tz: 'America/New_York', at: '08:00' })).status, 400);
  await kv.put('p:' + SUB2, JSON.stringify({ tz: 'America/New_York', places: [{ state: 'FL', county: 'FL|Pinellas', city: '' }] }));
  const old = globalThis.fetch, seen = [];
  globalThis.fetch = async (url, opts = {}) => {
    url = String(url);
    if (url.startsWith('https://sanivius.com/warnings.json')) return new Response(JSON.stringify({ warnings: [{ key: 'k1', id: 'w1', state: 'FL', counties: ['FL|Pinellas'], tier: 'Warning', kind: 'weather', score: 90, title: 'Excessive Heat Warning', subject: 'Excessive Heat Warning', actions: ['Stay in air conditioning and check on older relatives.'], push: true, confidence: 'Official warning from the National Weather Service', action: 'Stay cool.' }] }));
    if (url.startsWith('https://api.onesignal.com/')) { seen.push(JSON.parse(opts.body)); return new Response('{"id":"x"}'); }
    throw new Error('unexpected ' + url);
  };
  const d = new Date('2027-01-05T13:10:00Z');
  await runMorning(env, d);
  const mine = seen.filter((x) => (x.include_subscription_ids || []).includes(SUB2));
  assert.equal(mine.length, 1);
  assert.match(mine[0].headings.en, /^Good morning · ⚠ Extreme heat in Pinellas/); assert.match(mine[0].contents.en, /air conditioning/); console.log('   ', mine[0].headings.en, '|', mine[0].contents.en);
  seen.length = 0; await runMorning(env, new Date('2027-01-05T14:10:00Z'));
  assert.equal(seen.filter((x) => (x.include_subscription_ids || []).includes(SUB2)).length, 0);
  // turn off
  await call('/morning', 'POST', { sub: SUB2, on: false }); assert.equal(await kv.get('m:' + SUB2), null);
  globalThis.fetch = old;
  console.log('morning note ok');
}

// ---- Daily check-in: helpers who opt in get a quiet "checked in" note ----
{
  const cid = 'dailyTestCheckin_abcdefgh';
  const H1 = '11111111-1111-4111-8111-111111111111', H2 = '22222222-2222-4222-8222-222222222222', OW = '33333333-3333-4333-8333-333333333333';
  await call('/checkin', 'POST', { cid, tz: 'America/New_York', by: '10:00', label: 'Mom', sub: OW });
  await call('/checkin/follow', 'POST', { cid, sub: H1, name: 'Ana', daily: true });
  await call('/checkin/follow', 'POST', { cid, sub: H2, name: 'Luis' });
  const old = globalThis.fetch, seen = [];
  globalThis.fetch = async (url, opts = {}) => { if (String(url).startsWith('https://api.onesignal.com/')) { seen.push(JSON.parse(opts.body)); return new Response('{}'); } throw new Error('unexpected ' + url); };
  await call('/checkin/ok', 'POST', { cid, how: 'dose' });
  assert.equal(seen.length, 1); assert.deepEqual(seen[0].include_subscription_ids, [H1]);
  assert.equal(seen[0].headings.en, 'Mom checked in ✓'); assert.match(seen[0].contents.en, /Marked their medicines/);
  seen.length = 0; await call('/checkin/ok', 'POST', { cid, how: 'ok' }); assert.equal(seen.length, 0);  // only once a day
  await call('/checkin/follow', 'POST', { cid, sub: H1, name: 'Ana', daily: false });
  globalThis.fetch = old;
  {  // opening Sanivius checks in automatically, and the daily note says so
    const cid2 = 'openTestCheckin_abcdefghij';
    await call('/checkin', 'POST', { cid: cid2, tz: 'America/New_York', by: '10:00', label: 'Dad', sub: OW });
    await call('/checkin/follow', 'POST', { cid: cid2, sub: H1, name: 'Ana', daily: true });
    seen.length = 0; globalThis.fetch = async (url, opts = {}) => { if (String(url).startsWith('https://api.onesignal.com/')) { seen.push(JSON.parse(opts.body)); return new Response('{}'); } throw new Error('unexpected ' + url); };
    const r = await (await call('/checkin/ok', 'POST', { cid: cid2, how: 'open' })).json();
    assert.equal(r.okHow, 'open'); assert.equal(seen.length, 1); assert.match(seen[0].contents.en, /Opened Sanivius/);
    const r2 = await (await call('/checkin/ok', 'POST', { cid: cid2, how: 'sneaky' })).json(); assert.equal(r2.okHow, 'ok', 'unknown ways count as a plain check-in');
    globalThis.fetch = old;
  }
  console.log('daily all-good note ok');
}

// ---- Ask for check-ins: a family member sends a link; nothing runs until the person says yes ----
{
  const { runCheckins } = await import('../../pro/pro.js');
  const cid = 'askTestCheckin_abcdefghijk', ASKER = '66666666-6666-4666-8666-666666666666', AUNT = '77777777-7777-4777-8777-777777777777';
  let j = await (await call('/checkin/ask', 'POST', { cid, label: 'Aunt Rosa', kid: false, from: 'Ana', sub: ASKER })).json();
  assert.equal(j.status, 'asked'); assert.equal(j.from, 'Ana'); assert.equal(j.label, 'Aunt Rosa');
  j = await (await call('/checkin/' + cid)).json(); assert.equal(j.status, 'asked', 'the link shows who asked');
  const old = globalThis.fetch, seen = [];
  globalThis.fetch = async (url, opts = {}) => { if (String(url).startsWith('https://api.onesignal.com/')) { seen.push(JSON.parse(opts.body)); return new Response('{}'); } throw new Error('unexpected ' + url); };
  await runCheckins(env, new Date('2027-01-05T20:00:00Z')); assert.ok(!seen.some((m) => m.include_subscription_ids.includes(ASKER)), 'no reminders or notes before yes'); seen.length = 0;
  j = await (await call('/checkin', 'POST', { cid, tz: 'America/New_York', by: '10:00', label: 'Rosa', sub: AUNT })).json();
  assert.equal(j.label, 'Aunt Rosa', 'keeps the name the family uses'); assert.notEqual(j.status, 'asked'); assert.equal(j.helpers, 1);
  assert.equal(seen.length, 1); assert.deepEqual(seen[0].include_subscription_ids, [ASKER]); assert.match(seen[0].headings.en, /Aunt Rosa said yes/);
  const again = await call('/checkin/ask', 'POST', { cid, label: 'X', from: 'Bob' }); assert.equal(again.status, 409, 'an active check-in cannot be re-asked');
  globalThis.fetch = old;
  console.log('ask for check-ins ok');
}

// ---- A child's check-in: kid-friendly note to family ----
{
  const { runCheckins } = await import('../../pro/pro.js');
  const cid = 'kidTestCheckin_abcdefghij', H = '55555555-5555-4555-8555-555555555555';
  let r = await call('/checkin', 'POST', { cid, tz: 'America/New_York', by: '15:30', label: 'Emma', kid: true });
  assert.equal((await r.json()).kid, true);
  await call('/checkin/follow', 'POST', { cid, sub: H, name: 'Ana' });
  const old = globalThis.fetch, seen = [];
  globalThis.fetch = async (url, opts = {}) => { if (String(url).startsWith('https://api.onesignal.com/')) { seen.push(JSON.parse(opts.body)); return new Response('{}'); } throw new Error('unexpected ' + url); };
  await runCheckins(env, new Date('2027-01-05T21:35:00Z'));  // 4:35 PM in New York
  const note = seen.find((x) => (x.include_subscription_ids || []).includes(H));
  assert.ok(note); assert.equal(note.headings.en, 'Emma hasn’t checked in yet'); assert.match(note.contents.en, /past 3:30 PM\. Maybe still out/);
  globalThis.fetch = old;
  console.log('kid check-in ok');
}

// ---- Email backup for check-in notes ----
{
  const { runCheckins, checkinMail } = await import('../../pro/pro.js');
  env.BREVO_API_KEY = 'xkeysib-test';
  const cid = 'mailTestCheckin_abcdefghi', mails = [], pushes = [];
  const old = globalThis.fetch;
  globalThis.fetch = async (url, opts = {}) => {
    url = String(url);
    if (url.startsWith('https://api.brevo.com/')) { mails.push(JSON.parse(opts.body)); return new Response('{}', { status: 201 }); }
    if (url.startsWith('https://api.onesignal.com/')) { pushes.push(JSON.parse(opts.body)); return new Response('{}'); }
    throw new Error('unexpected ' + url);
  };
  await call('/checkin', 'POST', { cid, tz: 'America/New_York', by: '10:00', label: 'Mom' });
  assert.equal((await call('/checkin/email', 'POST', { cid, email: 'not-an-email', name: 'Luis' })).status, 400);
  let r = await call('/checkin/email', 'POST', { cid, email: 'Luis@Example.com', name: 'Luis' });
  assert.equal(r.status, 200); const st = await r.json(); assert.equal(st.emails, 0); assert.equal(st.emailsPending, 1);
  assert.equal(mails.length, 1); assert.equal(mails[0].to[0].email, 'luis@example.com'); assert.match(mails[0].subject, /^Confirm: check-in notes for Mom/);
  const link = mails[0].textContent.match(/https:\/\/\S+\/m\/confirm\?\S+/)[0];
  // an unconfirmed address gets nothing when Mom is late
  mails.length = 0; await runCheckins(env, new Date('2027-01-05T16:05:00Z')); assert.equal(mails.length, 0);
  // confirm from the email link (no Origin header, like a mail app)
  const u = new URL(link); let page = await worker.fetch(new Request('https://x' + u.pathname + u.search), env);
  assert.equal(page.status, 200); assert.match(await page.text(), /You’re all set/);
  // late the next day: one email, with I'll call / All good / stop links
  await runCheckins(env, new Date('2027-01-06T16:05:00Z'));
  const late = mails.find((m) => /hasn’t checked in yet/.test(m.subject)); assert.ok(late, 'late email');
  assert.match(late.textContent, /I'll call: https/); assert.match(late.htmlContent, /Stop these emails/); assert.match(late.htmlContent, /911/);
  // "I'll call" from the email tells app helpers too
  const call1 = new URL(late.textContent.match(/I'll call: (\S+)/)[1]);
  pushes.length = 0; page = await worker.fetch(new Request('https://x' + call1.pathname + call1.search), env);
  assert.match(await page.text(), /Thanks for calling/);
  let s2 = await (await call('/checkin/' + cid, 'GET')).json(); assert.equal(s2.status, 'handled'); assert.equal(s2.handled.by, 'Luis');
  // stop link removes the address
  const stop = new URL(late.textContent.match(/Stop these emails: (\S+)/)[1]);
  page = await worker.fetch(new Request('https://x' + stop.pathname + stop.search), env); assert.match(await page.text(), /Emails stopped/);
  s2 = await (await call('/checkin/' + cid, 'GET')).json(); assert.equal(s2.emails, 0);
  // bad token
  page = await worker.fetch(new Request('https://x/m/fine?c=' + cid + '&t=AAAAAAAAAAAAAAAAAAAA'), env); assert.match(await page.text(), /expired/);
  globalThis.fetch = old; delete env.BREVO_API_KEY;
  console.log('email backup ok');
}
