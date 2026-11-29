// node tests/chart/test_flow_lib.mjs : the ATAS-style tools in docs/chart-lib.js (VWAP bands, daily lines, CVD)
import assert from "node:assert/strict";
import * as L from "../../docs/chart-lib.js";
const near = (a, b, eps = 1e-9) => assert.ok(Math.abs(a - b) < eps, `${a} != ${b}`);
const DAY = 86400, d1 = Date.UTC(2026, 10, 26) / 1000, d2 = d1 + DAY;
const bar = (t, o, h, l, cl, v) => ({ time: t, open: o, high: h, low: l, close: cl, volume: v });

// VWAP bands: two bars with typical prices 10 and 12, volumes 1 and 3 -> vwap 11.5, variance (100 + 3*144)/4 - 11.5^2 = 0.75
const c = [bar(d1 + 570 * 60, 10, 10, 10, 10, 1), bar(d1 + 571 * 60, 12, 12, 12, 12, 3), bar(d2 + 570 * 60, 50, 50, 50, 50, 2)];
const vb = L.vwapBands(c, [1, 2]);
near(vb.vwap[1], 11.5); near(vb.up[0][1], 11.5 + Math.sqrt(0.75)); near(vb.dn[1][1], 11.5 - 2 * Math.sqrt(0.75));
near(vb.vwap[2], 50); near(vb.up[0][2], 50);                  // a new day restarts it
near(vb.up[0][0], 10);                                         // one price: no width

// daily lines: previous regular session O/H/L/C, half gap to today's 9:30 open; pre-market ignored
const dl = L.dailyLines([
  bar(d1 + 540 * 60, 1, 99, 1, 1, 1),                          // 9:00 pre-market: not part of the session
  bar(d1 + 570 * 60, 70, 72, 69, 71, 1), bar(d1 + 959 * 60, 71, 74, 70, 73.5, 1),
  bar(d2 + 500 * 60, 80, 81, 79, 80, 1),                       // today's pre-market
  bar(d2 + 570 * 60, 76, 77, 75, 76.5, 1)]);
assert.deepEqual([dl.open, dl.high, dl.low, dl.close, dl.todayOpen], [70, 74, 69, 73.5, 76]);
near(dl.halfGap, (73.5 + 76) / 2);
assert.equal(L.dailyLines([bar(d1 + 570 * 60, 1, 1, 1, 1, 1)]), null);

// order flow per candle: 5-minute candles from minute rows; "at" vs "all"
const m = { [d1 + 570 * 60]: [100, 40, 10, 5, 200], [d1 + 572 * 60]: [0, 60, 0, 20, 90], [d1 + 576 * 60]: [5, 0, 0, 0, 5] };
const five = [bar(d1 + 570 * 60, 1, 1, 1, 1, 0), bar(d1 + 575 * 60, 1, 1, 1, 1, 0), bar(d1 + 580 * 60, 1, 1, 1, 1, 0)];
const at = L.flowPerBar(five, 300, m, "at"), all = L.flowPerBar(five, 300, m, "all");
assert.deepEqual(at.delta, [0, 5, null]);
assert.deepEqual(all.delta, [-15, 5, null]);
assert.deepEqual([at.buy[0], at.sell[0]], [100, 100]);

// CVD candles: cumulative, restart each day, null where no flow
const cv = L.cvdCandles([bar(d1, 0, 0, 0, 0, 0), bar(d1 + 60, 0, 0, 0, 0, 0), bar(d1 + 120, 0, 0, 0, 0, 0), bar(d2, 0, 0, 0, 0, 0)], [10, -25, null, 7]);
assert.deepEqual(cv[0], { open: 0, close: 10, high: 10, low: 0 });
assert.deepEqual(cv[1], { open: 10, close: -15, high: 10, low: -15 });
assert.equal(cv[2], null);
assert.deepEqual(cv[3], { open: 0, close: 7, high: 7, low: 0 });
console.log("flow lib: ok");
