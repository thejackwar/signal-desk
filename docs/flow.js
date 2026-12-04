// Live Flow (4 Dec 2026): type a ticker -> live 1-minute candles with VWAP, CVD, big orders, the tape, the bid/ask
// (crypto: the order book) and a live read of who is in control, refreshed in real time.
// Stocks: the data Worker's ?tape= (every SIP trade since the last call, split buy/sell against the NBBO) every ~1.5 s,
//         and ?of= for the day so far (the same per-minute buy/sell the Terminal chart uses).
// Crypto: Binance directly from the browser (1-minute klines with taker-buy volume, aggTrade, depth20 streams).
// Chart times are New York wall clock "as if UTC" for stocks (like the rest of the site) and UTC for crypto.

const LW = window.LightweightCharts;
const DEFAULT_API = "https://trendlines.guerragiacomo00.workers.dev";
const API = (() => {
  try { return (JSON.parse(localStorage.getItem("signaldesk.trendlines")) || {}).api || DEFAULT_API; } catch { return DEFAULT_API; }
})();
const BIN = "https://data-api.binance.vision/api/v3/";
const BIN_WS = "wss://data-stream.binance.vision/stream?streams=";
const COINS = new Set("BTC ETH XRP BNB SOL DOGE TRX ADA LINK XLM BCH AVAX LTC HBAR DOT XMR ETC ATOM ALGO".split(" "));
const QUICK = ["NVDA", "TSLA", "AMD", "SNDK", "MU", "PLTR", "META", "SPY", "BTC", "ETH"];
const BIG_OPTS = [[50e3, "≥ $50k"], [100e3, "≥ $100k"], [250e3, "≥ $250k"], [500e3, "≥ $500k"], [1e6, "≥ $1M"]];
const TAPE_OPTS = [[0, "all"], [5e3, "≥ $5k"], [10e3, "≥ $10k"], [25e3, "≥ $25k"], [100e3, "≥ $100k"]];
const ABS_PX = 0.3;            // absorption: price 0.3%+ against the flow (same rule as the scalp alerts, 4 Dec 2026)

const $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const fmtN = (x, d = 0) => x == null || !isFinite(x) ? "–" : Number(x).toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
const fmtK = x => { const a = Math.abs(x); return (x < 0 ? "-" : "") + (a >= 1e9 ? (a / 1e9).toFixed(2) + "B" : a >= 1e6 ? (a / 1e6).toFixed(2) + "M" : a >= 1e4 ? (a / 1e3).toFixed(1) + "k" : fmtN(a, a < 10 ? 3 : 0)); };
const fmtUsd = x => "$" + fmtK(x);
const pxD = p => p >= 1000 ? 2 : p >= 1 ? 2 : 4;
const hms = s => new Date(s * 1000).toISOString().slice(11, 19);
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
const store = { get: (k, d) => { try { const v = localStorage.getItem("flow." + k); return v == null ? d : JSON.parse(v); } catch { return d; } },
  set: (k, v) => { try { localStorage.setItem("flow." + k, JSON.stringify(v)); } catch {} } };

// ------------------------------------------------------------------ state
let S = null;          // the ticker being watched
let gen = 0;           // bumps on every ticker change: stale loops stop themselves
const prefs = { big: store.get("big", 100e3), tape: store.get("tape", 10e3) };

function fresh(sym, kind) {
  return { sym, kind, gen: ++gen, bars: new Map(), flow: new Map(), big: [], tape: [], quote: null, book: null,
    off: 0, prevClose: null, sessStart: null, last: null, run: null, ws: null, timers: [], unit: kind === "crypto" ? sym : "sh",
    live: false, closed: false, loading: true, lastAt: 0, date: "" };
}
const alive = st => st && st.gen === gen;

// ------------------------------------------------------------------ chart
const C = {};
function makeCharts() {
  const base = { layout: { background: { color: "transparent" }, textColor: getComputedStyle(document.body).getPropertyValue("--c-txt").trim() || "#B0B9CF", fontFamily: "Sora, sans-serif", fontSize: 11 },
    grid: { vertLines: { color: "#1A2130" }, horzLines: { color: "#1A2130" } }, rightPriceScale: { borderColor: "#2B3850", minimumWidth: 74 },
    timeScale: { borderColor: "#2B3850", timeVisible: true, secondsVisible: false, rightOffset: 6 }, crosshair: { mode: 0 }, autoSize: true };
  C.p = LW.createChart($("cPrice"), base);
  C.candle = C.p.addCandlestickSeries({ upColor: "#34D399", downColor: "#FB7185", borderVisible: false, wickUpColor: "#34D399", wickDownColor: "#FB7185" });
  C.vwap = C.p.addLineSeries({ color: "#F5B544", lineWidth: 2, priceLineVisible: false, lastValueVisible: false, crosshairMarkerVisible: false });
  C.vol = C.p.addHistogramSeries({ priceScaleId: "vol", priceFormat: { type: "volume" }, priceLineVisible: false, lastValueVisible: false });
  C.p.priceScale("vol").applyOptions({ scaleMargins: { top: 0.82, bottom: 0 } });
  C.candle.priceScale().applyOptions({ scaleMargins: { top: 0.06, bottom: 0.2 } });
  C.c = LW.createChart($("cCvd"), { ...base, timeScale: { ...base.timeScale, visible: true } });
  C.cvd = C.c.addCandlestickSeries({ upColor: "#34D399", downColor: "#FB7185", borderVisible: false, wickVisible: false, priceFormat: { type: "volume" } });
  C.delta = C.c.addHistogramSeries({ priceScaleId: "d", priceFormat: { type: "volume" }, priceLineVisible: false, lastValueVisible: false });
  C.c.priceScale("d").applyOptions({ scaleMargins: { top: 0.7, bottom: 0 } });
  C.cvd.priceScale().applyOptions({ scaleMargins: { top: 0.2, bottom: 0.32 } });
  let syncing = false;
  const sync = (a, b) => a.timeScale().subscribeVisibleLogicalRangeChange(r => { if (syncing || !r) return; syncing = true; b.timeScale().setVisibleLogicalRange(r); syncing = false; });
  sync(C.p, C.c); sync(C.c, C.p);
  C.p.subscribeCrosshairMove(p => labels(p?.time));
}

// session-relative series: VWAP from the session start, CVD reset at the session start
function sessionOf(st) {
  const ts = [...st.bars.keys()].sort((a, b) => a - b);
  let start = ts[0] ?? 0;
  if (st.kind === "crypto" && ts.length) start = Math.floor(ts[ts.length - 1] / 86400) * 86400;   // 00:00 UTC
  if (st.kind === "stock") {                         // regular session from 09:30 once it has started, else the pre-market
    const day = Math.floor((ts[ts.length - 1] ?? 0) / 86400) * 86400, open = day + 9.5 * 3600;
    if (ts.length && ts[ts.length - 1] >= open) start = open;
  }
  st.sessStart = start;
  return ts;
}
function series(st) {
  const ts = sessionOf(st);
  const candles = [], vwap = [], vol = [], cvd = [], delta = [];
  let pv = 0, vv = 0, cum = 0;
  for (const t of ts) {
    const b = st.bars.get(t), f = st.flow.get(t);
    candles.push({ time: t, open: b.o, high: b.h, low: b.l, close: b.c });
    const d = f ? f.b - f.s : 0;
    vol.push({ time: t, value: b.v, color: d >= 0 ? "rgba(52,211,153,.45)" : "rgba(251,113,133,.45)" });
    if (t >= st.sessStart) {
      const tp = b.vw || (b.h + b.l + b.c) / 3;
      pv += tp * b.v; vv += b.v;
      if (vv) vwap.push({ time: t, value: pv / vv });
      const o = cum; cum += d;
      cvd.push({ time: t, open: o, high: Math.max(o, cum), low: Math.min(o, cum), close: cum, cvd: cum });
      delta.push({ time: t, value: d, color: d >= 0 ? "rgba(52,211,153,.6)" : "rgba(251,113,133,.6)" });
    }
  }
  return { ts, candles, vwap, vol, cvd, delta };
}
let drawn = null, drawT = 0, drawQ = 0;
function draw(force) {
  const st = S; if (!st) return;
  const now = performance.now();
  if (!force && now - drawT < 400) { if (!drawQ) drawQ = setTimeout(() => { drawQ = 0; draw(true); }, 420); return; }
  drawT = now;
  const s = drawn = series(st);
  C.candle.setData(s.candles); C.vwap.setData(s.vwap); C.vol.setData(s.vol); C.cvd.setData(s.cvd); C.delta.setData(s.delta);
  const minBig = prefs.big, first = s.ts[0] ?? 0;
  const mk = st.big.filter(x => x[1] * x[2] >= minBig && x[0] >= first).slice(-80).map(([t, p, q, side]) => ({
    time: Math.floor(t / 60) * 60, position: side > 0 ? "belowBar" : "aboveBar", color: side > 0 ? "#34D399" : "#FB7185",
    shape: side > 0 ? "arrowUp" : "arrowDown", size: clamp(Math.log10(p * q / minBig) + 0.6, 0.6, 2.2) }));
  mk.sort((a, b) => a.time - b.time);
  C.candle.setMarkers(mk);
  if (st.fit) { st.fit = false; const n = s.candles.length; C.p.timeScale().setVisibleLogicalRange({ from: Math.max(0, n - 150), to: n + 6 }); }
  labels();
  analyse();
}
function labels(t) {
  const s = drawn; if (!s || !s.candles.length) { $("labP").textContent = ""; $("labC").textContent = ""; return; }
  const i = t == null ? s.candles.length - 1 : s.ts.indexOf(t);
  if (i < 0) return;
  const b = s.candles[i], st = S, f = st.flow.get(s.ts[i]) || { b: 0, s: 0 };
  const v = s.vwap.find(x => x.time === s.ts[i]), c = s.cvd.find(x => x.time === s.ts[i]);
  const d = pxD(b.close);
  $("labP").innerHTML = `${hms(s.ts[i]).slice(0, 5)} ${st.kind === "crypto" ? "UTC" : "NY"} · O <b>${fmtN(b.open, d)}</b> H <b>${fmtN(b.high, d)}</b> L <b>${fmtN(b.low, d)}</b> C <b>${fmtN(b.close, d)}</b>`
    + (v ? ` · VWAP <b>${fmtN(v.value, d)}</b>` : "");
  const top = $("cPrice").offsetHeight + 8;
  $("labC").style.top = top + "px";
  $("labC").innerHTML = `CVD <b>${c ? fmtK(c.cvd) : "–"}</b> · this minute: buy <b class="pos">${fmtK(f.b)}</b> sell <b class="neg">${fmtK(f.s)}</b> Δ <b class="${f.b - f.s >= 0 ? "pos" : "neg"}">${fmtK(f.b - f.s)}</b> ${esc(st.unit)}`;
}

// ------------------------------------------------------------------ the live read
function corr(xs, ys) {
  const n = xs.length; if (n < 5) return null;
  const mx = xs.reduce((a, b) => a + b, 0) / n, my = ys.reduce((a, b) => a + b, 0) / n;
  let sxy = 0, sxx = 0, syy = 0;
  for (let k = 0; k < n; k++) { sxy += (xs[k] - mx) * (ys[k] - my); sxx += (xs[k] - mx) ** 2; syy += (ys[k] - my) ** 2; }
  return sxx > 0 && syy > 0 ? sxy / Math.sqrt(sxx * syy) : null;
}
function windowFlow(st, mins) {
  const ts = drawn.ts, out = { b: 0, s: 0 };
  for (const t of ts.slice(-mins)) { const f = st.flow.get(t); if (f) { out.b += f.b; out.s += f.s; } }
  return out;
}
export function readFlow(x) {
  // x: { c: closes, h: highs, l: lows, d: per-minute delta, cvd: cumulative, vwap: last VWAP, vwap30: VWAP 30 min ago,
  //      f5: {b, s}, bigB, bigS (USD, last 15 min), book: -1..1 or null }  ->  { score, label, state, why }
  const n = x.c.length, i = n - 1, C_ = x.c[i], why = [];
  let state = { k: "flat", t: "Balanced", d: "No side is clearly pushing price right now." };
  let trend = 0;
  if (n >= 12) {
    const w0 = Math.max(0, i - 10);
    let jl = w0, jh = w0;
    for (let k = w0; k < i; k++) { if (x.l[k] < x.l[jl]) jl = k; if (x.h[k] > x.h[jh]) jh = k; }
    const upOffLow = (C_ / x.l[jl] - 1) * 100, dnOffHigh = (1 - C_ / x.h[jh]) * 100;
    const dPx = C_ - x.c[i - 10], dCvd = x.cvd[i] - x.cvd[i - 10];
    const r = corr(x.c.slice(Math.max(1, i - 14)).map((c, k, a) => c - x.c[Math.max(1, i - 14) + k - 1]), x.d.slice(Math.max(1, i - 14)));
    if (upOffLow >= ABS_PX && x.cvd[i] <= x.cvd[jl]) {
      trend = 1;
      state = { k: "bull warn", t: "Selling is being absorbed", d: `Price is up ${upOffLow.toFixed(2)}% from its 10-minute low while CVD is lower than at that low: sellers keep hitting the bid but price won't drop. Passive buyers are soaking it up (bullish, like SNDK on 3 Dec).` };
    } else if (dnOffHigh >= ABS_PX && x.cvd[i] >= x.cvd[jh]) {
      trend = -1;
      state = { k: "bear warn", t: "Buying is being absorbed", d: `Price is down ${dnOffHigh.toFixed(2)}% from its 10-minute high while CVD is higher than at that high: buyers keep lifting the offer but price won't rise. Passive sellers are capping it (bearish).` };
    } else if (r != null && r >= 0.2 && dPx > 0 && dCvd > 0) {
      trend = 1; state = { k: "bull", t: "Buyers in control", d: "Aggressive buying is lifting price: CVD and price rising together over the last 10 minutes." };
    } else if (r != null && r >= 0.2 && dPx < 0 && dCvd < 0) {
      trend = -1; state = { k: "bear", t: "Sellers in control", d: "Aggressive selling is pushing price down: CVD and price falling together over the last 10 minutes." };
    } else if (dPx > 0 && dCvd < 0) {
      trend = -0.4; state = { k: "flat warn", t: "Price up, CVD down", d: "Price is drifting up without aggressive buying behind it (bearish divergence). Watch whether it holds; if price keeps rising anyway, the selling is being absorbed." };
    } else if (dPx < 0 && dCvd > 0) {
      trend = 0.4; state = { k: "flat warn", t: "Price down, CVD up", d: "Buyers are hitting the offer but price is slipping (bullish divergence, or buyers being absorbed if it keeps falling)." };
    }
    why.push(`<b>Last 10 min:</b> price ${dPx >= 0 ? "+" : ""}${(dPx / x.c[i - 10] * 100).toFixed(2)}%, CVD ${dCvd >= 0 ? "+" : ""}${fmtK(dCvd)}`
      + (r != null ? ` · CVD moves price: ${r >= 0.5 ? "strongly" : r >= 0.2 ? "yes" : r > -0.1 ? "barely" : "no (opposite)"} (${r.toFixed(2)})` : ""));
  }
  const f5 = x.f5.b + x.f5.s ? (x.f5.b - x.f5.s) / (x.f5.b + x.f5.s) : 0;
  if (x.f5.b + x.f5.s) why.push(`<b>Last 5 min:</b> ${Math.round(50 + 50 * f5)}% of aggressive volume was buying`);
  let vw = 0;
  if (x.vwap) {
    const dv = (C_ / x.vwap - 1) * 100;
    vw = (dv > 0 ? 0.5 : -0.5) + (x.vwap30 ? (x.vwap > x.vwap30 ? 0.5 : -0.5) : 0);
    why.push(`<b>VWAP:</b> price ${dv >= 0 ? "above" : "below"} it by ${Math.abs(dv).toFixed(2)}%${x.vwap30 ? `, VWAP ${x.vwap > x.vwap30 ? "rising" : "falling"} over 30 min` : ""}`);
  }
  const bigT = x.bigB + x.bigS, big = bigT ? (x.bigB - x.bigS) / bigT : 0;
  if (bigT) why.push(`<b>Big orders (15 min):</b> ${fmtUsd(x.bigB)} bought vs ${fmtUsd(x.bigS)} sold`);
  if (x.book != null) why.push(`<b>Resting orders:</b> ${x.book >= 0 ? "more size on the bid" : "more size on the ask"} (${x.book >= 0 ? "+" : ""}${Math.round(x.book * 100)}%)`);
  const score = Math.round(100 * clamp(0.3 * clamp(f5 * 2, -1, 1) + 0.3 * trend + 0.15 * vw + 0.15 * big + 0.1 * (x.book ?? 0), -1, 1));
  const label = score >= 40 ? "Buyers in control" : score >= 15 ? "Leaning to buyers" : score <= -40 ? "Sellers in control" : score <= -15 ? "Leaning to sellers" : "Balanced";
  return { score, label, state, why };
}
function analyse() {
  const st = S, s = drawn;
  if (!st || !s || s.candles.length < 2) return;
  const sess = s.cvd.length ? s.cvd : null;
  const idx = s.ts.findIndex(t => t >= st.sessStart);
  const sl = a => a.slice(Math.max(0, idx));
  const cs = sl(s.candles);
  const vwapLast = s.vwap.length ? s.vwap[s.vwap.length - 1].value : null, vwap30 = s.vwap.length > 30 ? s.vwap[s.vwap.length - 31].value : null;
  const tEnd = s.ts[s.ts.length - 1] + 60;
  let bigB = 0, bigS = 0;
  for (const [t, p, q, side] of st.big) if (t >= tEnd - 15 * 60 && p * q >= prefs.big) { if (side > 0) bigB += p * q; else bigS += p * q; }
  let book = null;
  if (st.book) { const bq = st.book.b.reduce((a, r) => a + r[1], 0), aq = st.book.a.reduce((a, r) => a + r[1], 0); book = bq + aq ? (bq - aq) / (bq + aq) : null; }
  else if (st.quote?.bs && st.quote?.as) book = 0.5 * (st.quote.bs - st.quote.as) / (st.quote.bs + st.quote.as);
  const r = readFlow({ c: cs.map(b => b.close), h: cs.map(b => b.high), l: cs.map(b => b.low),
    d: sess ? sess.map(x => x.close - x.open) : cs.map(() => 0), cvd: sess ? sess.map(x => x.cvd) : cs.map(() => 0),
    vwap: vwapLast, vwap30, f5: windowFlow(st, 5), bigB, bigS, book });
  const cls = r.score >= 15 ? "bull" : r.score <= -15 ? "bear" : "flat";
  $("read").innerHTML = `<div class="verdict ${cls}">${esc(r.label)} <span style="font:500 14px var(--mono);color:var(--muted)">${r.score > 0 ? "+" : ""}${r.score}</span></div>
    <div class="meter"><b style="left:${50 + r.score / 2}%"></b></div><div class="meter-k"><span>sellers</span><span>balanced</span><span>buyers</span></div>
    <div class="state ${r.state.k.includes("warn") ? "warn" : ""}"><b class="${r.state.k.includes("bull") ? "pos" : r.state.k.includes("bear") ? "neg" : ""}">${esc(r.state.t)}</b>${esc(r.state.d)}</div>
    <ul class="why">${r.why.map(w => `<li>${w}</li>`).join("")}</ul>`;
  // buying vs selling windows
  const rows = [[1, "1 min"], [5, "5 min"], [15, "15 min"], [60, "1 hour"], [9999, "session"]].map(([m, name]) => {
    const f = m === 9999 ? sl(s.ts).reduce((a, t) => { const x = st.flow.get(t); if (x) { a.b += x.b; a.s += x.s; } return a; }, { b: 0, s: 0 }) : windowFlow(st, m);
    const tot = f.b + f.s, pb = tot ? f.b / tot * 100 : 50;
    return `<tr><td>${name}</td><td><div class="split"><div class="b" style="width:${pb}%"></div><div class="s" style="width:${100 - pb}%"></div></div></td>
      <td class="num">${tot ? Math.round(pb) + "%" : "–"}</td><td class="num ${f.b - f.s >= 0 ? "pos" : "neg"}">${tot ? (f.b - f.s >= 0 ? "+" : "") + fmtK(f.b - f.s) : ""}</td></tr>`;
  }).join("");
  $("wins").innerHTML = `<table class="win">${rows}</table><div class="note" style="margin-top:6px">Bar = share of aggressive volume that was buying; number = delta (buys − sells, ${esc(st.unit)}).</div>`;
}

// ------------------------------------------------------------------ panels
function quoteBox() {
  const st = S; if (!st) return;
  const last = drawn?.candles?.at(-1)?.close ?? st.lastPx;
  if (last == null) { $("quote").innerHTML = `<span class="sym">${esc(st.sym)}</span>`; return; }
  const ref = st.prevClose, chg = ref ? (last / ref - 1) * 100 : null, d = pxD(last);
  $("quote").innerHTML = `<span class="sym">${esc(st.sym)}</span><span class="px">${fmtN(last, d)}</span>`
    + (chg != null ? `<span class="chg ${chg >= 0 ? "pos" : "neg"}">${chg >= 0 ? "+" : ""}${chg.toFixed(2)}% <span class="k">${st.kind === "crypto" ? "since 00:00 UTC" : "vs yesterday's close"}</span></span>` : "")
    + (st.date ? `<span class="k">${st.kind === "crypto" ? "UTC" : "New York time"} · ${esc(st.date)}</span>` : "");
}
function bookBox() {
  const st = S; if (!st) return;
  if (st.book) {
    $("bookTitle").textContent = "Order book (top 20)";
    const rowsA = st.book.a.slice(0, 12).reverse(), rowsB = st.book.b.slice(0, 12);
    const all = [...rowsA, ...rowsB].map(r => r[1]), mx = Math.max(...all, 1);
    const med = [...all].sort((a, b) => a - b)[Math.floor(all.length / 2)] || 0;
    const row = (r, side) => `<tr class="${side} ${r[1] >= 3 * med ? "wall" : ""}"><td style="color:var(--${side === "a" ? "dn" : "up"})">${fmtN(r[0], pxD(r[0]))}</td>
      <td class="num"><span class="bg" style="width:${r[1] / mx * 100}%"></span>${fmtK(r[1])}</td><td class="num" style="color:var(--faint)">${fmtUsd(r[0] * r[1])}</td></tr>`;
    const bq = st.book.b.reduce((a, r) => a + r[1], 0), aq = st.book.a.reduce((a, r) => a + r[1], 0), imb = bq + aq ? (bq - aq) / (bq + aq) : 0;
    $("book").innerHTML = `<div class="split" title="bid vs ask size, top 20 levels"><div class="b" style="width:${50 + imb * 50}%"></div><div class="s" style="width:${50 - imb * 50}%"></div></div>
      <div class="meter-k" style="margin-top:3px"><span>bids ${fmtK(bq)}</span><span>${imb >= 0 ? "+" : ""}${Math.round(imb * 100)}%</span><span>asks ${fmtK(aq)}</span></div>
      <table class="book">${rowsA.map(r => row(r, "a")).join("")}<tr><td colspan="3" style="border-top:1px solid var(--hair);height:4px"></td></tr>${rowsB.map(r => row(r, "b")).join("")}</table>
      <div class="note" style="margin-top:6px">Bold = a wall (3x the usual size at a level). Resting orders can be pulled at any time.</div>`;
    return;
  }
  $("bookTitle").textContent = "Bid / ask (NBBO)";
  const q = st.quote;
  if (!q || !q.bp) { $("book").innerHTML = '<div class="empty">No quote yet.</div>'; return; }
  const d = pxD(q.ap), spr = q.ap - q.bp, imb = q.bs + q.as ? (q.bs - q.as) / (q.bs + q.as) : 0;
  $("book").innerHTML = `<div class="nbbo"><div class="bid">${fmtN(q.bp, d)}<small>bid · ${fmtN(q.bs)} sh</small></div><div class="ask">${fmtN(q.ap, d)}<small>ask · ${fmtN(q.as)} sh</small></div></div>
    <div class="split" style="margin-top:8px"><div class="b" style="width:${50 + imb * 50}%"></div><div class="s" style="width:${50 - imb * 50}%"></div></div>
    <div class="meter-k" style="margin-top:3px"><span>spread ${fmtN(spr, d)} (${(spr / q.ap * 10000).toFixed(1)} bp)</span><span>size ${imb >= 0 ? "bid" : "ask"} +${Math.abs(Math.round(imb * 100))}%</span></div>
    <div class="note" style="margin-top:6px">Stocks: only the best bid and ask across all exchanges (Alpaca has no full depth). For a full order book, open a coin such as BTC.</div>`;
}
function bigBox() {
  const st = S; if (!st) return;
  const xs = st.big.filter(x => x[1] * x[2] >= prefs.big).slice(-60).reverse();
  $("bigs").innerHTML = xs.length ? xs.map(([t, p, q, side]) => `<div class="${side > 0 ? "pos" : "neg"}"><span>${hms(t)}</span><span>${side > 0 ? "BUY" : "SELL"}</span>
    <span>${fmtK(q)} @ ${fmtN(p, pxD(p))}</span><b>${fmtUsd(p * q)}</b></div>`).join("") : `<div class="empty">No orders ${esc(BIG_OPTS.find(o => o[0] === prefs.big)?.[1] || "")} yet.</div>`;
}
let tapeQ = 0;
function tapeBox() {
  if (tapeQ) return;
  tapeQ = requestAnimationFrame(() => {
    tapeQ = 0;
    const st = S; if (!st) return;
    const xs = [];
    for (let k = st.tape.length - 1; k >= 0 && xs.length < 80; k--) { const x = st.tape[k]; if (x[1] * x[2] >= prefs.tape) xs.push(x); }
    $("tape").innerHTML = xs.length ? xs.map(([t, p, q, side]) => `<div class="${side > 0 ? "b" : side < 0 ? "s" : "n"} ${p * q >= prefs.big ? "big" : ""}">
      <span>${hms(t)}</span><span>${fmtN(p, pxD(p))}</span><span>${fmtK(q)}</span><span>${side > 0 ? "B" : side < 0 ? "S" : "·"}</span></div>`).join("")
      : '<div class="empty">Waiting for trades…</div>';
  });
}
function setStatus(txt, mode) {
  $("stat").textContent = txt;
  $("dot").className = "dot " + (mode || "");
}
function setProg(x) {
  const p = $("prog");
  if (x == null || x >= 1) { p.hidden = true; return; }
  p.hidden = false; p.firstElementChild.style.width = Math.round(x * 100) + "%";
}
function showErr(msg) { $("err").hidden = !msg; $("err").textContent = msg || ""; }

// ------------------------------------------------------------------ shared: add a classified trade
// t = chart seconds (fraction kept), side 1 buy / -1 sell. Builds the current candle and minute flow, the tape and big sweeps.
function addTrade(st, t, p, q, side, keepBar = true, countFlow = true) {
  const m = Math.floor(t / 60) * 60;
  if (keepBar) {
    const b = st.bars.get(m);
    if (b) { b.h = Math.max(b.h, p); b.l = Math.min(b.l, p); b.c = p; b.v += q; }
    else st.bars.set(m, { o: p, h: p, l: p, c: p, v: q, vw: 0 });
  }
  if (countFlow) {
    const f = st.flow.get(m) || { b: 0, s: 0 };
    if (side > 0) f.b += q; else if (side < 0) f.s += q;
    st.flow.set(m, f);
  }
  st.tape.push([t, p, q, side]);
  if (st.tape.length > 3000) st.tape.splice(0, st.tape.length - 2000);
  // sweeps: same side within 1 ms joined into one order
  const r = st.run;
  if (r && r.side === side && side && t - r.tl <= 0.001) { r.pv += p * q; r.q += q; r.tl = t; }
  else { flushRun(st); st.run = side ? { t, tl: t, pv: p * q, q, side } : null; }
  st.lastPx = p;
}
function flushRun(st) {
  const r = st.run;
  if (r && r.pv >= BIG_OPTS[0][0]) st.big.push([r.t, r.pv / r.q, r.q, r.side]);
  st.run = null;
}

// ------------------------------------------------------------------ stocks
async function getJson(url, tries = 3) {
  for (let k = 0; ; k++) {
    try {
      const r = await fetch(url, { cache: "no-store" });
      const js = await r.json().catch(() => ({}));
      if (!r.ok || js.error) throw new Error(js.error || `HTTP ${r.status}`);
      return js;
    } catch (e) { if (k >= tries - 1) throw e; await new Promise(ok => setTimeout(ok, 800 * (k + 1))); }
  }
}
function nySession(st) {
  const nyNow = Date.now() / 1000 + st.off, d = new Date(nyNow * 1000), wd = d.getUTCDay(), mins = d.getUTCHours() * 60 + d.getUTCMinutes();
  if (wd === 0 || wd === 6) return "closed";
  return mins < 240 ? "closed" : mins < 570 ? "pre" : mins < 960 ? "open" : mins < 1200 ? "after" : "closed";
}
async function startStock(sym) {
  const st = S = fresh(sym, "stock");
  setStatus("Loading…", "warn");
  const first = await getJson(`${API}/?tape=${encodeURIComponent(sym)}&bars=1`);
  if (!alive(st)) return;
  st.off = first.off; st.prevClose = first.prev_close; st.quote = first.quote; st.last = first.last;
  for (const r of first.bars?.rows || []) st.bars.set(r[0], { o: r[1], h: r[2], l: r[3], c: r[4], v: r[5], vw: r[6] });
  st.date = first.bars?.date || "";
  st.fit = true;
  draw(true); quoteBox(); bookBox();
  if (!st.bars.size) { showErr(`No candles for ${sym} yet.`); }
  const sess = nySession(st);
  st.closed = sess === "closed";
  // the live loop first, so nothing is missed while the day's flow loads
  const t0 = Date.now();
  st.histEnd = st.last;
  pollStock(st, first);
  // the day so far: per-minute buy/sell and big orders, in 30-minute pieces, a few at a time
  const ts = [...st.bars.keys()].sort((a, b) => a - b);
  if (ts.length) {
    // up to the last trade the live loop starts after (Date.parse drops the sub-millisecond part: +1 ms keeps it in)
    const lastMs = (Date.parse(first.last) + 1) || t0;
    const fromMs = (ts[0] - st.off) * 1000, toMs = Math.min(lastMs, (ts[ts.length - 1] + 60 - st.off) * 1000);
    await loadHistory(st, fromMs, toMs);
  }
  st.loading = false;
  if (alive(st)) { setProg(null); draw(true); bigBox(); }
}
async function loadHistory(st, fromMs, toMs) {
  const parts = [];
  for (let a = fromMs; a < toMs; a += 30 * 60e3) parts.push([a, Math.min(toMs, a + 30 * 60e3)]);
  let done = 0;
  const hist = new Map(), big = [];
  const one = async ([a, b]) => {
    let pt = "";
    for (let page = 0; page < 200 && alive(st); page++) {
      const js = await getJson(`${API}/?of=${encodeURIComponent(st.sym)}&from=${a}&to=${b}&lim=10000&big=${BIG_OPTS[0][0]}${pt ? "&pt=" + encodeURIComponent(pt) : ""}`);
      for (const k in js.m) { const r = js.m[k], h = hist.get(+k) || { b: 0, s: 0 }; h.b += r[0] + r[2]; h.s += r[1] + r[3]; hist.set(+k, h); }
      big.push(...(js.big || []));
      if (!js.pt) break;
      pt = js.pt;
    }
    done++; setProg(done / parts.length);
    setStatus(`Loading today's order flow… ${Math.round(done / parts.length * 100)}%`, st.closed ? "" : "live");
  };
  setProg(0.02);
  const queue = [...parts];
  const workers = Array.from({ length: 5 }, async () => { while (queue.length && alive(st)) { try { await one(queue.shift()); } catch (e) { console.warn(e); } } });
  await Promise.all(workers);
  if (!alive(st)) return;
  // merge: history minutes come before the live loop's minutes; the minute they meet is added together
  for (const [k, h] of hist) { const f = st.flow.get(k); st.flow.set(k, f ? { b: f.b + h.b, s: f.s + h.s } : h); }
  st.big = [...big.map(x => [x[0], x[1], x[2], x[3]]), ...st.big].sort((x, y) => x[0] - y[0]);
}
async function pollStock(st, first) {
  let js = first, lastBars = Date.now();
  for (;;) {
    if (!alive(st)) return;
    if (js) {
      const n0 = st.tape.length, hist = js === first;   // the first answer's trades are in the history load: tape only
      for (const [ms, p, q, side] of js.trades || []) addTrade(st, ms / 1000 + st.off, p, q, side, !hist, !hist);
      flushRun(st);
      if (js.quote?.bp) st.quote = js.quote;
      st.last = js.last || st.last;
      if (st.tape.length !== n0 || !st.lastAt) { draw(); tapeBox(); bigBox(); }
      bookBox(); quoteBox();
      st.lastAt = Date.now();
      const sess = nySession(st);
      st.closed = sess === "closed";
      setStatus(st.loading ? $("stat").textContent : st.closed ? "Market closed - showing the last session" :
        `Live · ${sess === "pre" ? "pre-market" : sess === "after" ? "after hours" : "market open"} · updated ${new Date().toLocaleTimeString()}`, st.closed ? "" : "live");
    }
    const wait = st.closed || document.hidden ? 15000 : 1500;
    await new Promise(ok => setTimeout(ok, wait));
    if (!alive(st)) return;
    try {
      const fixBars = Date.now() - lastBars > 60e3;       // once a minute: Alpaca's own candles replace the built ones
      js = await getJson(`${API}/?tape=${encodeURIComponent(st.sym)}&since=${encodeURIComponent(st.last)}${fixBars ? "&bars=1" : ""}`, 2);
      if (fixBars && js.bars?.rows?.length && alive(st)) {
        lastBars = Date.now();
        const cur = Math.floor((Date.now() / 1000 + st.off) / 60) * 60;
        for (const r of js.bars.rows) if (r[0] < cur) st.bars.set(r[0], { o: r[1], h: r[2], l: r[3], c: r[4], v: r[5], vw: r[6] });
      }
      showErr("");
    } catch (e) { js = null; setStatus(`Connection hiccup (${e.message}) - retrying`, "warn"); }
  }
}

// ------------------------------------------------------------------ crypto (Binance)
async function startCrypto(coin) {
  const st = S = fresh(coin, "crypto"), pair = coin + "USDT";
  st.unit = coin;
  setStatus("Loading…", "warn");
  const day0 = Math.floor(Date.now() / 86400e3) * 86400e3;
  // since 00:00 UTC (at least the last 6 hours), with taker-buy volume for CVD
  const from = Math.min(day0, Date.now() - 6 * 3600e3);
  for (let t = from, g = 0; g < 3 && alive(st); g++) {
    const ks = await getJson(`${BIN}klines?symbol=${pair}&interval=1m&startTime=${t}&limit=1000`);
    for (const k of ks) { const tm = k[0] / 1000, v = +k[5], tb = +k[9]; st.bars.set(tm, { o: +k[1], h: +k[2], l: +k[3], c: +k[4], v, vw: 0 }); st.flow.set(tm, { b: tb, s: v - tb }); }
    if (ks.length < 1000) break;
    t = ks[ks.length - 1][0] + 60e3;
  }
  if (!alive(st)) return;
  const dk = await getJson(`${BIN}klines?symbol=${pair}&interval=1d&limit=1`).catch(() => null);
  st.prevClose = dk?.[0] ? +dk[0][1] : null;           // today's open (00:00 UTC)
  st.date = new Date().toISOString().slice(0, 10);
  st.loading = false; st.fit = true;
  draw(true); quoteBox();
  const ws = st.ws = new WebSocket(`${BIN_WS}${pair.toLowerCase()}@kline_1m/${pair.toLowerCase()}@aggTrade/${pair.toLowerCase()}@depth20@100ms`);
  let ticks = 0;
  ws.onopen = () => alive(st) && setStatus("Live · Binance", "live");
  ws.onmessage = e => {
    if (!alive(st)) { ws.close(); return; }
    const msg = JSON.parse(e.data), d = msg.data; if (!d) return;
    if (d.e === "kline") {
      const k = d.k, tm = k.t / 1000, v = +k.v, tb = +k.V;
      st.bars.set(tm, { o: +k.o, h: +k.h, l: +k.l, c: +k.c, v, vw: 0 });
      st.flow.set(tm, { b: tb, s: v - tb });          // Binance's own taker split for the minute: exact
      draw(); quoteBox();
    } else if (d.e === "aggTrade") {
      const t = d.T / 1000, p = +d.p, q = +d.q, side = d.m ? -1 : 1;   // m: the buyer was the maker -> a seller hit the bid
      addTrade(st, t, p, q, side, false, false);        // the kline stream owns the minute totals (no double count)
      if (++ticks % 5 === 0) { tapeBox(); }
      if (st.big.length && st.big[st.big.length - 1][0] >= t - 1) bigBox();
    } else if (msg.stream?.includes("depth")) {
      st.book = { b: d.bids.map(r => [+r[0], +r[1]]), a: d.asks.map(r => [+r[0], +r[1]]) };
      if (++ticks % 3 === 0) bookBox();
    }
  };
  ws.onclose = () => { if (alive(st)) { setStatus("Reconnecting…", "warn"); setTimeout(() => alive(st) && startCrypto(coin), 3000); } };
  const flusher = setInterval(() => { if (!alive(st)) return clearInterval(flusher); flushRun(st); tapeBox(); bigBox(); analyse(); }, 1000);
}

// ------------------------------------------------------------------ ticker box
function parseSym(raw) {
  let s = (raw || "").trim().toUpperCase().replace(/\s+/g, "");
  const m = /^([A-Z]+)[-/]?(USDT|USD)?$/.exec(s);
  if (m && COINS.has(m[1]) && (m[2] || !["SPY"].includes(m[1]))) return { kind: "crypto", sym: m[1] };
  s = s.replace(/\./g, "-");
  return /^[A-Z][A-Z-]{0,6}$/.test(s) ? { kind: "stock", sym: s } : null;
}
async function open(raw) {
  const p = parseSym(raw);
  if (!p) { showErr("Type a ticker like NVDA, SPY or BTC."); return; }
  if (S?.ws) try { S.ws.close(); } catch {}
  showErr(""); $("sym").value = p.sym;
  history.replaceState(null, "", "#" + p.sym);
  document.title = `${p.sym} · Live Flow`;
  for (const id of ["tape", "bigs", "book", "wins"]) $(id).innerHTML = "";
  $("read").innerHTML = '<div class="empty">Waiting for data…</div>';
  $("quote").innerHTML = `<span class="sym">${esc(p.sym)}</span>`;
  drawn = null;
  try { await (p.kind === "crypto" ? startCrypto(p.sym) : startStock(p.sym)); }
  catch (e) { if (S?.sym === p.sym) { showErr(String(e.message || e)); setStatus("Not loaded", ""); setProg(null); } }
}

function init() {
  makeCharts();
  $("quick").innerHTML = QUICK.map(s => `<button type="button" data-s="${s}">${s}</button>`).join("");
  $("quick").addEventListener("click", e => { const b = e.target.closest("button[data-s]"); if (b) open(b.dataset.s); });
  $("pick").addEventListener("submit", e => { e.preventDefault(); open($("sym").value); });
  const opts = (el, list, cur) => { el.innerHTML = list.map(([v, t]) => `<option value="${v}" ${v === cur ? "selected" : ""}>${t}</option>`).join(""); };
  opts($("bigMin"), BIG_OPTS, prefs.big); opts($("tapeMin"), TAPE_OPTS, prefs.tape);
  $("bigMin").addEventListener("change", e => { prefs.big = +e.target.value; store.set("big", prefs.big); draw(true); bigBox(); tapeBox(); });
  $("tapeMin").addEventListener("change", e => { prefs.tape = +e.target.value; store.set("tape", prefs.tape); tapeBox(); });
  const start = decodeURIComponent(location.hash.slice(1)) || store.get("last", "NVDA");
  window.addEventListener("hashchange", () => { const h = decodeURIComponent(location.hash.slice(1)); if (h && h !== S?.sym) open(h); });
  open(start);
  setInterval(() => { if (S?.kind === "stock" && !S.loading) analyse(); }, 2000);
  window.addEventListener("beforeunload", () => S && store.set("last", S.sym));
}
if (window.LightweightCharts && document.getElementById("cPrice")) init();
