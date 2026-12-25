// Run: node tests/worker/pro.test.mjs  (no network: KV, NHTSA/CPSC/FDA and OneSignal are stand-ins)
import assert from 'node:assert/strict';
import worker, { normItem, dueTimes, slotName, runWatch, runReminders, alertText } from '../../pro/pro.js';

function KV() {
  const m = new Map();
  return { m,
    get: async (k) => (m.has(k) ? m.get(k).v : null),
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
assert.ok(pushes.some((p) => p.headings.en === 'Recall for your 2018 Honda Civic' && p.include_subscription_ids[0] === SUB));
assert.ok(pushes.some((p) => p.headings.en === 'Recall for your Our Civic' && p.include_subscription_ids[0] === SUB2));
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
assert.equal(pushes.length, 1); assert.equal(pushes[0].contents.en, 'Time for your morning medicines.');
await runReminders(env, new Date('2026-12-26T13:10:00Z')); assert.equal(pushes.length, 1, 'sent once per day per time');
r = await call('/remind', 'POST', { sub: SUB, tz: 'Nowhere/Land', times: ['08:00'] }); assert.equal(r.status, 400);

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
assert.equal(alertText({ t: 'allergy', allergen: 'milk' }, { title: 'Cookies' }).title, 'Allergy alert: undeclared milk');
console.log('all Pro server tests passed');
