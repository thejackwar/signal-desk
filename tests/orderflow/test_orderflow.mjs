// node tests/orderflow/test_orderflow.mjs - the Worker's ?of= order-flow endpoint against a fake Alpaca
import assert from "node:assert/strict";
const W = (await import("../../worker/trendlines-worker.js")).default;
const env = { ALPACA_KEY_ID: "k", ALPACA_SECRET_KEY: "s" };
// 2026-11-27 14:31:00Z = 09:31 New York (EST, -5h)
const T = (s, ns = "000000000") => `2026-11-27T14:${s}.${ns}Z`;
const QUOTES = [{ t: T("30:59"), bp: 80.00, ap: 80.10 }, { t: T("31:30"), bp: 80.20, ap: 80.30 }];
const TRADES = [
  { t: T("31:00", "100000000"), p: 80.10, s: 100, c: ["@"] },            // at ask: buy (at)
  { t: T("31:01"), p: 80.00, s: 50, c: ["@"] },                          // at bid: sell (at)
  { t: T("31:02"), p: 80.07, s: 30, c: ["@", "I"] },                     // inside, above mid: buy (in)
  { t: T("31:03"), p: 80.03, s: 20, c: ["@", "I"] },                     // inside, below mid: sell (in)
  { t: T("31:04"), p: 80.05, s: 10, c: ["@"] },                          // at mid: tick rule (last move up 80.03->80.05): buy (in)
  { t: T("31:05"), p: 80.05, s: 9999, c: ["Q"] },                        // opening/closing cross: skipped
  { t: T("31:40", "000000000"), p: 80.30, s: 2000, c: ["@"] },           // sweep at the new ask: buy, joined with the next
  { t: T("31:40", "000400000"), p: 80.31, s: 1000, c: ["@"] },           // 0.4 ms later, through the ask
  { t: T("32:10"), p: 80.20, s: 3000, c: ["@"] },                        // next minute, at bid: big sell
];
const calls = [];
globalThis.fetch = async (url) => {
  const u = new URL(url); calls.push(u.pathname);
  const body = u.pathname.endsWith("/trades") ? { trades: { SNDK: TRADES }, next_page_token: null }
    : { quotes: { SNDK: QUOTES }, next_page_token: null };
  return new Response(JSON.stringify(body), { status: 200 });
};
const from = Date.parse("2026-11-27T14:31:00Z"), to = Date.parse("2026-11-27T14:33:00Z");
const r = await W.fetch(new Request(`https://x/?of=SNDK&from=${from}&to=${to}&big=200000`), env, null);
const js = await r.json();
assert.equal(r.status, 200, JSON.stringify(js));
assert.equal(js.off, -5 * 3600);
const m0 = Date.UTC(2026, 10, 27, 9, 31) / 1000, m1 = m0 + 60;
assert.deepEqual(js.m[m0], [100 + 3000, 50, 30 + 10, 20, 100 + 50 + 30 + 20 + 10 + 3000]);
assert.deepEqual(js.m[m1], [0, 3000, 0, 0, 3000]);
assert.equal(js.big.length, 2, JSON.stringify(js.big));
assert.equal(js.big[0][2], 3000); assert.equal(js.big[0][3], 1);
assert.ok(Math.abs(js.big[0][0] - (m0 + 40)) < 0.01);
assert.equal(js.big[1][3], -1);
assert.deepEqual(calls, ["/v2/stocks/trades", "/v2/stocks/quotes"]);
// bad input
assert.equal((await W.fetch(new Request(`https://x/?of=ZZZZ&from=1&to=2`), env, null)).status, 400);
console.log("order flow: ok");
