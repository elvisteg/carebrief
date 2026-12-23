// Sanivius Data: the private feed for organizations.
// Each organization has its own key (secret FEED_KEYS, "org-name:key" pairs separated by commas).
// Data comes from FEED_KV, uploaded by the 30-minute build: "latest" and one "day:YYYY-MM-DD" per day.
//
//   GET /v1                               what's available (no key needed)
//   GET /v1/{table}[.csv]                 illness | alerts | signals | outbreaks | shortages
//   GET /v1/history                       dates with a saved daily snapshot
//   GET /v1/history/{date}/{table}[.csv]  a past day
// Key: header "Authorization: Bearer <key>", header "X-API-Key: <key>", or ?key=<key> (for spreadsheets).
// Filters: state, county, virus, kind, topic, confirmation, since (YYYY-MM-DD), limit.

const TABLES = ["illness", "alerts", "signals", "outbreaks", "shortages"];
const DOCS = "https://sanivius.com/data.html";

function json(body, status = 200, extra = {}) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json; charset=utf-8", "Access-Control-Allow-Origin": "*", "Cache-Control": "private, max-age=300", ...extra },
  });
}

export function orgForKey(keys, given) {
  if (!keys || !given || given.length < 16) return null;
  for (const pair of String(keys).split(/[,\s]+/)) {
    const i = pair.lastIndexOf(":");
    if (i < 1) continue;
    const org = pair.slice(0, i), key = pair.slice(i + 1);
    if (key.length !== given.length) continue;
    let diff = 0;
    for (let k = 0; k < key.length; k++) diff |= key.charCodeAt(k) ^ given.charCodeAt(k);
    if (diff === 0) return org;
  }
  return null;
}

const low = (s) => String(s ?? "").toLowerCase();

export function filterRows(table, rows, q) {
  const st = low(q.get("state")), county = low(q.get("county")), virus = low(q.get("virus"));
  const kind = low(q.get("kind")), topic = low(q.get("topic")), conf = low(q.get("confirmation"));
  const since = q.get("since"), limit = Math.min(Math.max(parseInt(q.get("limit") || "0", 10) || 0, 0), 10000);
  let out = rows.filter((r) => {
    if (st) {
      const places = [r.state, ...(r.states || [])].map(low);
      if (!places.includes(st)) return false;
    }
    if (county && low(r.county) !== county && !(r.counties || []).map(low).includes(county)) return false;
    if (virus && low(r.virus) !== virus) return false;
    if (kind && low(r.kind) !== kind) return false;
    if (topic && low(r.topic) !== topic) return false;
    if (conf && low(r.confirmation) !== conf) return false;
    if (since && table === "alerts" && String(r.published || "") < since) return false;
    return true;
  });
  if (limit) out = out.slice(0, limit);
  return out;
}

export function toCSV(rows) {
  if (!rows.length) return "";
  const cols = [];
  for (const r of rows) for (const k of Object.keys(r)) if (!cols.includes(k)) cols.push(k);
  const cell = (v) => {
    if (v === null || v === undefined) return "";
    if (Array.isArray(v)) v = v.join("; ");
    v = String(v);
    return /[",\n\r]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v;
  };
  return cols.join(",") + "\n" + rows.map((r) => cols.map((c) => cell(r[c])).join(",")).join("\n") + "\n";
}

async function snapshot(env, key) {
  const raw = await env.FEED_KV.get(key, { cacheTtl: 300 });
  return raw ? JSON.parse(raw) : null;
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (request.method === "OPTIONS") {
      return new Response(null, { headers: { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "Authorization, X-API-Key", "Access-Control-Allow-Methods": "GET" } });
    }
    if (request.method !== "GET") return json({ error: "Use GET." }, 405);
    const path = url.pathname.replace(/\/+$/, "") || "/";
    if (path === "/" || path === "/v1") {
      return json({ name: "Sanivius Data", version: 1, docs: DOCS, tables: TABLES,
        endpoints: ["/v1/{table}", "/v1/{table}.csv", "/v1/history", "/v1/history/{YYYY-MM-DD}/{table}[.csv]"],
        filters: ["state", "county", "virus", "kind", "topic", "confirmation", "since", "limit"], key: "Authorization: Bearer <key>, X-API-Key: <key>, or ?key=<key>" });
    }
    const given = (request.headers.get("Authorization") || "").replace(/^Bearer\s+/i, "") || request.headers.get("X-API-Key") || url.searchParams.get("key") || "";
    const org = orgForKey(env.FEED_KEYS, given.trim());
    if (!org) return json({ error: "A valid Sanivius Data key is required. Request access at " + DOCS }, 401);

    if (path === "/v1/history") {
      const list = await env.FEED_KV.list({ prefix: "day:" });
      return json({ dates: list.keys.map((k) => k.name.slice(4)).sort() });
    }
    let m = path.match(/^\/v1\/history\/(\d{4}-\d{2}-\d{2})\/([a-z]+)(\.csv)?$/) || path.match(/^\/v1\/([a-z]+)(\.csv)?$/);
    if (!m) return json({ error: "Not found. See " + DOCS }, 404);
    const hist = m.length === 4;
    const table = hist ? m[2] : m[1], csv = !!(hist ? m[3] : m[2]);
    if (!TABLES.includes(table)) return json({ error: "Unknown table. Use one of: " + TABLES.join(", ") }, 404);
    const feed = await snapshot(env, hist ? "day:" + m[1] : "latest");
    if (!feed) return json({ error: hist ? "No snapshot for that day." : "Data is being prepared. Try again in a few minutes." }, hist ? 404 : 503);
    const rows = filterRows(table, feed[table] || [], url.searchParams);
    if (csv) {
      return new Response(toCSV(rows), {
        headers: { "Content-Type": "text/csv; charset=utf-8", "Content-Disposition": `inline; filename="sanivius-${table}${hist ? "-" + m[1] : ""}.csv"`,
          "Access-Control-Allow-Origin": "*", "Cache-Control": "private, max-age=300" },
      });
    }
    return json({ table, generated_at: feed.generated_at, data_as_of: feed.data_as_of, count: rows.length, notes: feed.notes, rows });
  },
};
