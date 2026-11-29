// node tests/worker/test_live.mjs : the Worker's live-ticker numbers (liveCalc, optionStats) on made-up data.
import fs from "fs";
import vm from "vm";
import assert from "assert/strict";

const src = fs.readFileSync(new URL("../../worker/trendlines-worker.js", import.meta.url), "utf8")
  .replace("export default {", "const __worker = {") + "\nglobalThis.__t = { liveCalc, optionStats, clvShare };";
const ctx = { console, URL, URLSearchParams, Intl, Date, Math, JSON, Response: class {}, Request: class {} };
vm.createContext(ctx); vm.runInContext(src, ctx);
const T = ctx.__t, plain = x => JSON.parse(JSON.stringify(x));   // results come from another realm
const liveCalc = (...a) => plain(T.liveCalc(...a)), optionStats = (...a) => plain(T.optionStats(...a)), clvShare = T.clvShare;

// Monday 1 Dec 2025 (winter: New York = UTC-5). Now = 10:15 New York = 15:15 UTC.
const now = Date.parse("2025-12-01T15:15:00Z");
const bar = (utc, o, h, l, c, v) => ({ t: utc, o, h, l, c, v, vw: (h + l + c) / 3 });
const mins = [
  bar("2025-11-28T18:59:00Z", 99, 100, 98, 100, 1000),          // Friday, regular hours
  bar("2025-12-01T13:00:00Z", 100, 101, 99.5, 100.5, 500),      // 08:00 pre-market
  bar("2025-12-01T14:00:00Z", 101, 103, 100, 102, 2000),        // 09:00 pre-market
];
for (let i = 0; i < 45; i++) {                                     // 09:30 .. 10:14, closes at the high (all buying)
  const t = new Date(Date.parse("2025-12-01T14:30:00Z") + i * 60e3).toISOString();
  mins.push(bar(t, 100 + i * 0.1, 100.1 + i * 0.1, 99.9 + i * 0.1, 100.1 + i * 0.1, 1000));
}
const daily = [];
for (let i = 25; i >= 1; i--) daily.push({ t: new Date(Date.parse("2025-12-01T05:00:00Z") - i * 86400e3).toISOString(), v: 100000 });
const snap = { latestTrade: { p: 104.5, t: "2025-12-01T15:14:59Z" }, latestQuote: { bp: 104.49, ap: 104.51, bs: 3, as: 5 },
  dailyBar: { t: "2025-12-01T05:00:00Z", c: 104.5, v: 45000 }, prevDailyBar: { t: "2025-11-28T05:00:00Z", c: 100 } };

const L = liveCalc(snap, mins, daily, now);
assert.equal(L.session, "open");
assert.equal(L.date, "2025-12-01");
assert.equal(L.px, 104.5); assert.equal(L.prev, 100); assert.equal(L.chg, 4.5);
assert.equal(L.bid, 104.49); assert.equal(L.ask, 104.51);
assert.equal(L.flow.buy_pct, 100);                                 // every bar closed at its high
assert.equal(L.flow.vol, 45000); assert.equal(L.flow.avg_vol, 100000);
// 45 minutes of 390 have passed: 45000 / (100000 * 45/390) = 3.9
assert.equal(L.flow.rel_vol, 3.9);
assert.deepEqual(L.flow.buckets.map(b => b[0]), ["09:30", "10:00"]);
assert.equal(L.flow.recent.mins, 15);
assert.deepEqual(L.day.pm.slice(0, 2), [103, 99.5]);               // pre-market high and low
assert.equal(L.day.open, 100);
assert.ok(L.day.or5 && L.day.or15 && L.day.or30);
assert.ok(Math.abs(L.day.vwap - 102.2) < 0.1, "VWAP " + L.day.vwap);
assert.ok(Math.abs(L.day.high - 104.5) < 1e-9 && Math.abs(L.day.low - 99.9) < 1e-9);

// Saturday: the last session is read, not today
const sat = liveCalc({ latestTrade: { p: 100, t: "2025-11-28T20:59:00Z" }, dailyBar: { t: "2025-11-28T05:00:00Z", c: 100, v: 900 }, prevDailyBar: { c: 98 } },
  mins.slice(0, 1), daily.slice(0, 20), Date.parse("2025-11-29T15:00:00Z"));
assert.equal(sat.session, "closed"); assert.equal(sat.date, "2025-11-28"); assert.equal(sat.flow.rel_vol != null, true);
assert.equal(sat.prev, 98);

// options: the same rules as engine/terminal_flow.py options_stats
const O = optionStats([
  { exp: "2025-12-05", type: "C", strike: 105, oi: 100, vol: 5000, px: 1.2, iv: 0.5 },
  { exp: "2025-12-05", type: "P", strike: 100, oi: 4000, vol: 1000, px: 0.8, iv: 0.55 },
  { exp: "2025-12-12", type: "C", strike: 104, oi: 10, vol: 10, px: 2, iv: 0.40 },
  { exp: "2025-12-12", type: "P", strike: 104, oi: 10, vol: 0, px: 2, iv: 0.44 },
], 104.5, "2025-12-01");
assert.equal(O.pc_vol, 0.2); assert.equal(O.call_vol, 5010);
assert.equal(O.atm_exp, "2025-12-12"); assert.equal(O.atm_iv, 42);
assert.equal(O.exp_move, +(0.42 * Math.sqrt(11 / 365) * 100).toFixed(1));
assert.equal(O.top[0][0], "05 Dec 105C");
assert.equal(O.unusual.length, 1); assert.equal(O.unusual[0][0], "05 Dec 105C"); assert.equal(O.unusual[0][5], 50);
assert.deepEqual(O.by_exp[0], ["2025-12-05", 5000, 1000]);
assert.equal(clvShare(1, 2, 0, 2), 1); assert.equal(clvShare(1, 1, 1, 1), 0.5);
console.log("live ticker: all checks pass");
