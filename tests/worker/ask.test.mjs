// Run: node tests/worker/ask.test.mjs  (no network: data, AI and KV are stand-ins)
import assert from 'node:assert/strict';
import fs from 'node:fs';
import worker, { pickItems, findState, words, buildData, SYSTEM, tierFor, pickGuidance, buildGuidance } from '../../worker/ask.js';

const news = JSON.parse(fs.readFileSync(process.env.NEWS || '/tmp/fc/news.json', 'utf8'));
const NOW = Date.parse(news.generated_at);
const widget = { updated: news.generated_at, us: { alerts: 80, high: 27, resp: [{ virus: 'Flu', outlook: 'may_rise' }] }, states: { Texas: { alerts: 1, high: 1, resp: [{ virus: 'Flu', outlook: 'rise' }] } } };

// retrieval
assert.equal(findState('any recalls in new york?', ''), 'New York');
assert.equal(findState('flu near me', 'Texas'), 'Texas');
assert.ok(words('Any recall on baby formula?').includes('infant'));
const wx = pickItems(news, 'winter storm warnings', 'Washington', NOW);
console.log('storm ->', wx.slice(0, 3).map(i => i.title.slice(0, 60)));
assert.ok(wx.length && /storm|winter/i.test(wx[0].title));
const food = pickItems(news, 'food recalls this week', '', NOW);
console.log('food  ->', food.slice(0, 3).map(i => i.title.slice(0, 60)));
assert.ok(food.every(i => i.category === 'Alerts'));
assert.ok(!pickItems(news, 'Singapore flood', '', NOW).some(i => /Singapore/.test(i.title)), 'non-US items stay out');
const d = buildData(wx.slice(0, 2), widget, 'Texas');
assert.ok(d.includes('[1]') && d.includes('Texas: 1 alerts') && d.includes('Flu rising'));
assert.ok(SYSTEM.includes('911') && SYSTEM.includes('988'));

// guidance library
const guide = JSON.parse(fs.readFileSync(new URL('../../site/guidance.json', import.meta.url), 'utf8'));
const gid = q => pickGuidance(guide, q).map(g => g.id);
const expect = {
  'What should I do in a heat wave?': 'heat', 'how long is food safe in the fridge during a power outage': 'outage',
  'is it safe to run a generator in my garage': 'co', 'my grandma takes 9 pills, how do I keep track': 'med-list',
  'what do I do with a recalled medicine': 'drug-recall', 'how do I remove a tick': 'ticks', 'wildfire smoke outside, what should we do': 'smoke',
  'boil water notice in my town': 'boil', 'how to get rid of old pills': 'disposal', 'medicare called asking for my number': 'scams',
  'how should my baby sleep': 'safe-sleep', 'keep grandpa from falling': 'falls', 'my pharmacy is out of my medicine': 'shortage',
  'bitten by a bat': 'rabies', 'tornado warning what do I do': 'tornado', 'measles exposure at school': 'measles',
};
for (const [q, id] of Object.entries(expect)) assert.equal(gid(q)[0], id, q + ' -> ' + gid(q).join(','));
assert.deepEqual(gid('hello there'), []);
assert.ok(buildGuidance(pickGuidance(guide, 'heat wave')).startsWith('[G1] Extreme heat'));
for (const g of guide.items) assert.ok(/^https:\/\//.test(g.url) && g.steps.length >= 2 && g.summary.length < 260, g.id);
console.log('guidance: all', Object.keys(expect).length, 'questions matched');

// the whole relay with stand-ins
const kv = new Map();
const env = { ANTHROPIC_API_KEY: 'test', SALT: 's', FREE_AI: '1', PRO_CODES: 'SANI-PRO-7Q4K, other-code-99', ASK_KV: { get: async k => kv.get(k) ?? null, put: async (k, v) => kv.set(k, v) } };
let lastAI = null;
globalThis.fetch = async (url, opts) => {
  url = String(url);
  if (url.endsWith('/news.json')) return new Response(JSON.stringify({ ...news, items: news.items.map(i => ({ ...i, published: new Date(Date.parse(i.published) + (Date.now() - NOW)).toISOString() })) }));
  if (url.endsWith('/widget.json')) return new Response(JSON.stringify(widget));
  if (url.endsWith('/guidance.json')) return new Response(JSON.stringify(guide));
  if (url.startsWith('https://api.anthropic.com/')) { lastAI = JSON.parse(opts.body); return new Response(JSON.stringify({ content: [{ type: 'text', text: 'Winter storm warnings are out in Washington and Oregon [1][2]. Stay off the roads. Not real [99].' }] })); }
  throw new Error('unexpected fetch ' + url);
};
const ask = (body, origin = 'https://sanivius.com', ip = '1.2.3.4') => worker.fetch(new Request('https://ask.example/ask', { method: 'POST', headers: { Origin: origin, 'CF-Connecting-IP': ip, 'content-type': 'application/json' }, body: JSON.stringify(body) }), env);

let r = await ask({ q: 'Are there winter storm warnings?', state: 'Washington', lang: 'es' });
let j = await r.json();
console.log('status', r.status, '| left', j.left, '| sources', j.sources.map(s => s.n + ':' + s.title.slice(0, 40)));
assert.equal(r.status, 200); assert.equal(j.left, 4); assert.equal(j.sources.length, 2, 'unknown [99] is dropped');
assert.equal(r.headers.get('access-control-allow-origin'), 'https://sanivius.com');
assert.ok(lastAI.system.includes('Answer in Spanish'));
assert.equal(lastAI.model, 'claude-haiku-5-5'); assert.equal(j.tier, 'free');
assert.ok(lastAI.system.includes('At most 120 words') && !lastAI.system.includes('Sanivius Pro'));
assert.ok(lastAI.messages.at(-1).content.includes('QUESTION:\nAre there winter storm warnings?'));
assert.ok(lastAI.messages.at(-1).content.includes("the person's state: Washington"));

// follow-up with history
r = await ask({ q: 'what should I do?', state: 'Washington', history: [{ role: 'user', text: 'winter storm warnings?' }, { role: 'assistant', text: 'Yes [1].' }] });
assert.equal(r.status, 200); assert.equal(lastAI.messages.length, 3);

// limit
for (let k = 0; k < 3; k++) await ask({ q: 'storm?' });
r = await ask({ q: 'storm?' }); j = await r.json();
assert.equal(r.status, 429); assert.equal(j.error, 'limit');
r = await ask({ q: 'storm?' }, 'https://sanivius.com', '9.9.9.9'); assert.equal(r.status, 200, 'another visitor has their own limit');
assert.ok([...kv.keys()].every(k => !k.includes('1.2.3.4')), 'addresses are not stored');

// other websites and bad requests
r = await ask({ q: 'storm?' }, 'https://evil.example'); assert.equal(r.status, 403);
r = await ask({ q: '' }); assert.equal(r.status, 400);
r = await worker.fetch(new Request('https://ask.example/ask', { method: 'OPTIONS', headers: { Origin: 'https://sanivius-com.translate.goog' } }), env);
assert.equal(r.status, 204); assert.equal(r.headers.get('access-control-allow-origin'), 'https://sanivius-com.translate.goog');
// Pro: access code -> deeper model, more alerts, its own 50-a-day count
assert.equal(tierFor('sani-pro-7q4k', env), 'pro'); assert.equal(tierFor('nope', env), 'free'); assert.equal(tierFor('', env), 'free');
r = await ask({ q: 'winter storm warnings in Washington?', pro: 'sani-pro-7q4k' }); j = await r.json();
assert.equal(r.status, 200); assert.equal(j.tier, 'pro'); assert.equal(j.left, 49); assert.equal(j.limit, 50);
assert.equal(lastAI.model, 'claude-sonnet-5-5'); assert.ok(lastAI.system.includes('Sanivius Pro') && lastAI.system.includes('At most 260 words'));
assert.equal(lastAI.max_tokens, 1400);
r = await ask({ q: 'storm?', pro: 'WRONG-CODE-1' }); assert.equal(r.status, 403); assert.equal((await r.json()).error, 'pro_code');
r = await ask({ q: 'storm?', pro: 'SANI-PRO-7Q4K' }, 'https://sanivius.com', '5.5.5.5'); j = await r.json();
assert.equal(j.left, 48, 'Pro count follows the code, not the device');
const env2 = { ...env, PRO_MODEL: 'claude-opus-5-5' };
await worker.fetch(new Request('https://ask.example/ask', { method: 'POST', headers: { Origin: 'https://sanivius.com', 'CF-Connecting-IP': '7.7.7.7' }, body: JSON.stringify({ q: 'storm?', pro: 'SANI-PRO-7Q4K' }) }), env2);
assert.equal(lastAI.model, 'claude-opus-5-5', 'Pro model can be switched with one setting');
// by default (no FREE_AI) the relay answers Pro only, so free use never costs anything
const envPro = { ...env, FREE_AI: undefined };
r = await worker.fetch(new Request('https://ask.example/ask', { method: 'POST', headers: { Origin: 'https://sanivius.com', 'CF-Connecting-IP': '8.8.8.8' }, body: JSON.stringify({ q: 'storm?' }) }), envPro);
assert.equal(r.status, 403); assert.equal((await r.json()).error, 'pro_only');
// guidance reaches the AI and [G1] comes back as a linked source
globalThis.fetch = ((f) => async (url, opts) => {
  if (String(url).startsWith('https://api.anthropic.com/')) { lastAI = JSON.parse(opts.body); return new Response(JSON.stringify({ content: [{ type: 'text', text: 'Stay cool and drink water [G1]. Check on neighbors [G9].' }] })); }
  return f(url, opts);
})(globalThis.fetch);
r = await ask({ q: 'What should I do in a heat wave?', pro: 'SANI-PRO-7Q4K' }, 'https://sanivius.com', '6.6.6.6'); j = await r.json();
assert.equal(r.status, 200);
assert.ok(lastAI.messages.at(-1).content.includes('GUIDANCE:\n[G1] Extreme heat'));
assert.ok(lastAI.system.includes('[G1]') && lastAI.system.includes('Never say whether a medicine is right'));
const gs = j.sources.filter(x => x.guide);
assert.equal(gs.length, 1, 'unknown [G9] is dropped'); assert.equal(gs[0].guide, 'heat'); assert.ok(gs[0].url.startsWith('https://www.ready.gov'));
console.log('all relay tests passed');
