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
