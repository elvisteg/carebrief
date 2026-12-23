// node tests/worker/feed.test.mjs  — checks keys, tables, filters, CSV and history with a fake store
import assert from "node:assert/strict";
import worker, { orgForKey, toCSV } from "../../feed/feed.js";

const KEY = "k_test_0123456789abcdef";
const feed = { generated_at: "2026-12-23T12:00:00Z", data_as_of: "2026-12-23T11:50:00Z", notes: "n",
  illness: [{ geo: "state", state: "Ohio", county: null, virus: "Influenza", er_level: "High" }, { geo: "state", state: "Texas", county: null, virus: "RSV", er_level: "Low" }],
  alerts: [{ id: "a", published: "2026-12-22T10:00:00Z", kind: "Recall", confirmation: "Official", title: 'Acme "peanut" butter, lot 1', states: ["Ohio", "Iowa"] },
           { id: "b", published: "2026-12-01T10:00:00Z", kind: "Outbreak notice", confirmation: "Unconfirmed", title: "Old", states: ["Texas"] }],
  signals: [], outbreaks: [], shortages: [{ drug: "Amoxicillin", status: "Limited" }] };
const store = new Map([["latest", JSON.stringify(feed)], ["day:2026-12-22", JSON.stringify({ ...feed, alerts: [] })]]);
const env = { FEED_KEYS: "acme-pharma:" + KEY + ", other:k_other_0000000000000", FEED_KV: {
  get: async (k) => store.get(k) ?? null,
  list: async ({ prefix }) => ({ keys: [...store.keys()].filter((k) => k.startsWith(prefix)).map((name) => ({ name })) }) } };
const get = (p, h = {}) => worker.fetch(new Request("https://x.dev" + p, { headers: h }), env);

assert.equal(orgForKey(env.FEED_KEYS, KEY), "acme-pharma");
assert.equal(orgForKey(env.FEED_KEYS, KEY.slice(0, -1) + "x"), null);
assert.equal(orgForKey(env.FEED_KEYS, "short"), null);

let r = await get("/v1"); assert.equal(r.status, 200); assert.ok((await r.json()).tables.includes("alerts"));
r = await get("/v1/alerts"); assert.equal(r.status, 401);
r = await get("/v1/alerts?key=wrong_key_0000000000"); assert.equal(r.status, 401);

r = await get("/v1/alerts", { Authorization: "Bearer " + KEY }); let j = await r.json();
assert.equal(r.status, 200); assert.equal(j.count, 2);
r = await get("/v1/alerts?state=iowa", { "X-API-Key": KEY }); assert.equal((await r.json()).count, 1);
r = await get("/v1/alerts?since=2026-12-15&key=" + KEY); assert.deepEqual((await r.json()).rows.map((x) => x.id), ["a"]);
r = await get("/v1/alerts?confirmation=official&kind=recall&key=" + KEY); assert.equal((await r.json()).count, 1);
r = await get("/v1/illness?virus=rsv&key=" + KEY); assert.deepEqual((await r.json()).rows.map((x) => x.state), ["Texas"]);

r = await get("/v1/alerts.csv?state=Ohio&key=" + KEY); const csv = await r.text();
assert.equal(r.headers.get("Content-Type"), "text/csv; charset=utf-8");
assert.ok(csv.startsWith("id,published,kind,confirmation,title,states\n"));
assert.ok(csv.includes('"Acme ""peanut"" butter, lot 1"') && csv.includes("Ohio; Iowa"));

r = await get("/v1/history?key=" + KEY); assert.deepEqual((await r.json()).dates, ["2026-12-22"]);
r = await get("/v1/history/2026-12-22/alerts?key=" + KEY); assert.equal((await r.json()).count, 0);
r = await get("/v1/history/2026-01-01/alerts?key=" + KEY); assert.equal(r.status, 404);
r = await get("/v1/nope?key=" + KEY); assert.equal(r.status, 404);
assert.equal(toCSV([]), "");
console.log("feed worker: all checks passed");
