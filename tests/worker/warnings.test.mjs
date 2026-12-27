// Run: node tests/worker/warnings.test.mjs  (no network: KV, warnings.json and OneSignal are stand-ins)
import assert from 'node:assert/strict';
import worker, { normPlaces, covers, pushable, warnText, runWarnings } from '../../pro/pro.js';

const m = new Map();
const kv = { m, get: async (k) => (m.has(k) ? m.get(k) : null), put: async (k, v) => { m.set(k, v); }, delete: async (k) => { m.delete(k); },
  list: async ({ prefix = '' }) => ({ keys: [...m.keys()].filter((k) => k.startsWith(prefix)).sort().map((name) => ({ name })), list_complete: true }) };
const env = { PRO_KV: kv, ONESIGNAL_API_KEY: 'k'.repeat(48), ONESIGNAL_APP_ID: '360b57a0-5127-494a-981d-f3fc5bceebc7' };
const pushes = [];
const W = (o) => ({ id: o.key, key: o.key, tier: 'Warning', score: 76, kind: 'weather', subject: 'Winter Storm Warning', state: 'OR', state_name: 'Oregon',
  counties: [], cities: [], push: true, fast: false, confidence: 'Official warning from the National Weather Service', actions: ['Refill medicines now.'], ...o });
let data = { generated_at: 't1', warnings: [
  W({ key: 'weather|winter storm warning|OR', counties: ['OR|Lane County'] }),
  W({ key: 'outbreak|measles|OR', kind: 'outbreak', subject: 'Measles', title: 'Measles outbreak reported in Oregon', tier: 'Watch', score: 60 }),
  W({ key: 'weather|tornado warning|OR', subject: 'Tornado Warning', fast: true, push: false, score: 95 }),
  W({ key: 'wastewater|measles|OR', kind: 'wastewater', tier: 'Watch', push: false, score: 54 }),
  W({ key: 'weather|flood warning|FL', state: 'FL', counties: ['FL|Brevard County'] }),
] };
globalThis.fetch = async (url, opts = {}) => {
  url = String(url);
  if (url === 'https://sanivius.com/warnings.json') return new Response(JSON.stringify(data));
  if (url.startsWith('https://api.onesignal.com/')) { pushes.push(JSON.parse(opts.body)); return new Response('{"id":"x"}'); }
  throw new Error('unexpected ' + url);
};
const SUB = '11111111-2222-4333-8444-555555555555', SUB2 = '66666666-7777-4888-9999-000000000000';
const call = (path, body) => worker.fetch(new Request('https://pro.example' + path, { method: 'POST', headers: { Origin: 'https://sanivius.com', 'CF-Connecting-IP': '9.9.9.9', 'content-type': 'application/json' }, body: JSON.stringify(body) }), env);

// places: only state codes and counties or cities in that state; junk refused
assert.deepEqual(normPlaces([{ state: 'or', county: 'OR|Lane County', city: 'OR|Eugene' }, { state: 'XX1' }, { state: 'FL', county: 'TX|Harris County' }, { state: 'FL', county: '<b>' }]),
  [{ state: 'OR', county: 'OR|Lane County', city: 'OR|Eugene' }, { state: 'FL', county: '', city: '' }]);
// coverage: county warnings only reach places in those counties; a place without a county gets statewide ones only
assert.ok(covers(data.warnings[0], { state: 'OR', county: 'OR|Lane County', city: '' }));
assert.ok(!covers(data.warnings[0], { state: 'OR', county: 'OR|Multnomah County', city: '' }));
assert.ok(!covers(data.warnings[0], { state: 'OR', county: '', city: '' }));
assert.ok(covers(data.warnings[1], { state: 'OR', county: '', city: '' }));
// never pushed: fast-moving dangers (emergency alerts are faster) and wastewater signals
assert.ok(!pushable(data.warnings[2])); assert.ok(!pushable(data.warnings[3])); assert.ok(pushable(data.warnings[0]));
assert.match(warnText(data.warnings[0], { state: 'OR', county: 'OR|Lane County', city: '' }).title, /^⚠ Winter storm in Lane County$/);
assert.match(warnText(data.warnings[1], { state: 'OR', county: '', city: '' }).title, /^Heads-up: Measles reported in Oregon$/);
assert.doesNotMatch(warnText(data.warnings[0], { state: 'OR', county: 'OR|Lane County', city: '' }).body, /Tap/);
assert.match(warnText(data.warnings[0], { state: 'OR', county: 'OR|Lane County', city: '' }).body, /^Confirmed by the National Weather Service\. Refill/);
assert.match(warnText({ ...data.warnings[0], onset: '2027-01-05T16:00:00Z' }, { state: 'OR', county: 'OR|Lane County', city: '' }, 'America/New_York', new Date('2027-01-04T00:00:00Z')).body, /^Starts Tue 11 AM · Confirmed/);

// register places, then run at midday Eugene time
let r = await call('/places', { sub: SUB, tz: 'America/Los_Angeles', places: [{ state: 'OR', county: 'OR|Lane County', city: 'OR|Eugene' }] });
assert.equal((await r.json()).places, 1);
r = await call('/places', { sub: SUB2, tz: 'America/Los_Angeles', places: [{ state: 'OR' }] });
assert.equal((await r.json()).places, 1);
assert.ok(![...m.values()].some((v) => /mom|street|avenue/i.test(String(v))), 'no names or addresses stored');
const noon = new Date('2026-12-26T20:00:00Z');  // noon in Oregon
let out = await runWarnings(env, noon);
const to = (sub) => pushes.filter((p) => p.include_subscription_ids.includes(sub)).map((p) => p.headings.en);
assert.deepEqual(to(SUB).sort(), ['⚠ Winter storm in Lane County', 'Heads-up: Measles reported in Oregon'].sort());
assert.deepEqual(to(SUB2), ['Heads-up: Measles reported in Oregon'], 'statewide only without a county');
assert.ok(!pushes.some((p) => /Tornado|Flood/.test(p.headings.en)), 'no fast-moving or other-state warnings');

// same file again: nothing new
pushes.length = 0; out = await runWarnings(env, noon); assert.equal(out.skipped, 'unchanged'); assert.equal(pushes.length, 0);
// new run, same warnings: each sent once
data = { ...data, generated_at: 't2' }; out = await runWarnings(env, noon); assert.equal(pushes.length, 0);
// escalation: the measles Watch becomes a Warning -> sent again
data = { ...data, generated_at: 't3', warnings: data.warnings.map((w) => w.key === 'outbreak|measles|OR' ? { ...w, tier: 'Warning', score: 85 } : w) };
out = await runWarnings(env, noon); assert.deepEqual(to(SUB2), ['⚠ Measles outbreak in Oregon']);
// quiet hours: a new non-urgent warning at 2 AM waits; a new urgent one goes out
pushes.length = 0;
data = { generated_at: 't4', warnings: [W({ key: 'weather|high wind warning|OR', subject: 'High Wind Warning', score: 70 }), W({ key: 'weather|extreme heat warning|OR', subject: 'Extreme Heat Warning', score: 90 })] };
await runWarnings(env, new Date('2026-12-27T10:00:00Z'));  // 2 AM in Oregon
assert.deepEqual(to(SUB2), ['⚠ Extreme heat in Oregon']);
// daily cap: at most 3 early warnings per phone per day
pushes.length = 0;
data = { generated_at: 't5', warnings: [1, 2, 3, 4, 5].map((i) => W({ key: 'safety|x' + i + '|OR', kind: 'safety', subject: 'Notice ' + i, title: 'Notice ' + i, score: 80 - i })) };
await runWarnings(env, new Date('2026-12-28T20:00:00Z'));  // a new day in Oregon
assert.equal(to(SUB2).length, 3);
// turning off: empty places removes the record
r = await call('/places', { sub: SUB2, places: [] }); assert.equal((await r.json()).places, 0); assert.ok(!m.has('p:' + SUB2));
console.log('all early-warning worker tests passed');
