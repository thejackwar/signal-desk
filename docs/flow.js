// Live Flow (4 Dec 2026): type a ticker -> live 1-minute candles with VWAP, CVD, big orders, the tape, the bid/ask
// (crypto: the order book) and a live read of who is in control, refreshed in real time.
// Stocks: the data Worker's ?tape= (every SIP trade since the last call, split buy/sell against the NBBO) every ~1.5 s,
//         and ?of= for the day so far (the same per-minute buy/sell the Terminal chart uses).
// Crypto: Binance directly from the browser (1-minute klines with taker-buy volume, aggTrade, depth20 streams).
// Chart times are New York wall clock "as if UTC" for stocks (like the rest of the site) and UTC for crypto.

import { buildProfile } from "./vp-lib.js?v=1";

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
const prefs = { big: store.get("big", 100e3), tape: store.get("tape", 10e3),
  avg: store.get("avg", "vwap"), bands: store.get("bands", true), dlines: store.get("dlines", true) };
// ATAS look (Giacomo's screenshot, 4 Dec 2026): VWAP/TWAP (HLC3, daily) green above / red below with 1-2-3 standard-deviation
// bands in cyan, red shading from band 1 to 3 above, green below; Daily Lines (previous day) in red with their names.
const BAND_KS = [1, 2, 3];
const COLS = { up: "#22c55e", dn: "#ef4444", band: "#26c6da", prev: "#f23645", today: "rgba(232,238,255,.75)", pm: "#a78bfa" };

function fresh(sym, kind) {
  return { sym, kind, gen: ++gen, vap: new Map(), lob: null, dom: { center: null, prev: new Map(), step: 0 }, prev: null, todayOpen: null, lines: [], linesKey: "", frvp: null, bars: new Map(), flow: new Map(), big: [], tape: [], quote: null, book: null,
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
  const lineO = (color, w) => ({ color, lineWidth: w, priceLineVisible: false, lastValueVisible: false, crosshairMarkerVisible: false });
  C.bands = BAND_KS.flatMap(() => [C.p.addLineSeries(lineO("rgba(38,198,218,.85)", 1)), C.p.addLineSeries(lineO("rgba(38,198,218,.85)", 1))]);
  C.vwap = C.p.addLineSeries({ ...lineO(COLS.up, 3), lastValueVisible: true });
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
  C.p.subscribeCrosshairMove(p => { labels(p?.time); if (frvpPick) { frvpPick.hover = p?.time ?? null; askOvl(); } });
  // the canvas behind the candles: band shading and the fixed-range volume profiles
  C.cv = document.createElement("canvas"); C.cv.className = "ovl"; $("cPrice").prepend(C.cv);
  C.p.timeScale().subscribeVisibleLogicalRangeChange(() => { askOvl(); liveBtn(); });
  for (const ev of ["wheel", "pointermove", "pointerup", "touchmove", "dblclick"]) $("cPrice").addEventListener(ev, askOvl, { passive: true });
  new ResizeObserver(askOvl).observe($("cPrice"));
  C.p.subscribeClick(frvpClick);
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
  const candles = [], vwap = [], vol = [], cvd = [], delta = [], up = BAND_KS.map(() => []), dn = BAND_KS.map(() => []);
  const twap = prefs.avg === "twap";
  let pv = 0, pv2 = 0, vv = 0, cum = 0;
  for (const t of ts) {
    const b = st.bars.get(t), f = st.flow.get(t);
    candles.push({ time: t, open: b.o, high: b.h, low: b.l, close: b.c });
    const d = f ? f.b - f.s : 0;
    vol.push({ time: t, value: b.v, color: d >= 0 ? "rgba(52,211,153,.45)" : "rgba(251,113,133,.45)" });
    if (t >= st.sessStart) {
      // ATAS "VWAP/TWAP (HLC3, Daily)": price = (high + low + close) / 3, weighted by volume (VWAP) or equally (TWAP);
      // bands = the average ± 1, 2, 3 weighted standard deviations of that price since the session began
      const tp = (b.h + b.l + b.c) / 3, w = twap ? 1 : b.v;
      pv += tp * w; pv2 += tp * tp * w; vv += w;
      if (vv > 0) {
        const m = pv / vv, sd = Math.sqrt(Math.max(0, pv2 / vv - m * m));
        vwap.push({ time: t, value: m, color: b.c >= m ? COLS.up : COLS.dn, sd });
        BAND_KS.forEach((k, j) => { up[j].push({ time: t, value: m + k * sd }); dn[j].push({ time: t, value: m - k * sd }); });
      }
      const o = cum; cum += d;
      cvd.push({ time: t, open: o, high: Math.max(o, cum), low: Math.min(o, cum), close: cum, cvd: cum });
      delta.push({ time: t, value: d, color: d >= 0 ? "rgba(52,211,153,.6)" : "rgba(251,113,133,.6)" });
    } else {
      // blank slots before the session: the CVD pane keeps one slot per candle, so both panes scroll together
      cvd.push({ time: t }); delta.push({ time: t });
    }
  }
  return { ts, candles, vwap, vol, cvd, delta, up, dn };
}
let drawn = null, drawT = 0, drawQ = 0;
function draw(force) {
  const st = S; if (!st) return;
  const now = performance.now();
  if (!force && now - drawT < 400) { if (!drawQ) drawQ = setTimeout(() => { drawQ = 0; draw(true); }, 420); return; }
  drawT = now;
  const prevN = drawn?.candles.length || 0, view = C.p.timeScale().getVisibleLogicalRange();
  const following = !view || prevN === 0 || view.to >= prevN - 1.5;   // was the latest candle on screen?
  const s = drawn = series(st);
  C.candle.setData(s.candles); C.vwap.setData(s.vwap.map(({ time, value, color }) => ({ time, value, color })));
  C.vol.setData(s.vol); C.cvd.setData(s.cvd); C.delta.setData(s.delta);
  BAND_KS.forEach((k, j) => { C.bands[2 * j].setData(prefs.bands ? s.up[j] : []); C.bands[2 * j + 1].setData(prefs.bands ? s.dn[j] : []); });
  dailyLines(st, s);
  askOvl();
  const minBig = prefs.big, first = s.ts[0] ?? 0;
  // big orders: small dots (the arrows are kept for the reversal signals)
  const mk = st.big.filter(x => x[1] * x[2] >= minBig && x[0] >= first).slice(-80).map(([t, p, q, side]) => ({
    time: Math.floor(t / 60) * 60, position: side > 0 ? "belowBar" : "aboveBar", color: side > 0 ? "rgba(52,211,153,.8)" : "rgba(251,113,133,.8)",
    shape: "circle", size: clamp(Math.log10(p * q / minBig) * 0.6 + 0.4, 0.4, 1.4) }));
  st.sigs = exhaustSignals(st, s);
  for (const g of st.sigs) mk.push(g.side < 0
    ? { time: g.time, position: "aboveBar", color: "#ef4444", shape: "arrowDown", size: 2.2, text: "SELL" }
    : { time: g.time, position: "belowBar", color: "#F5B544", shape: "arrowUp", size: 2, text: "bottom?" });
  mk.sort((a, b) => a.time - b.time);
  sigBox(st, s);
  C.candle.setMarkers(mk);
  const n = s.candles.length;
  if (st.fit) { st.fit = false; C.p.timeScale().setVisibleLogicalRange({ from: Math.max(0, n - 150), to: n + 6 }); }
  else if (view && n) {
    // locked to the live edge: same zoom, moved along with each new candle; scrolled back: stay where you were
    const shift = following ? n - prevN : 0;
    C.p.timeScale().setVisibleLogicalRange({ from: view.from + shift, to: view.to + shift });
  }
  liveBtn();
  labels();
  analyse();
}
function liveBtn() {
  const b = $("bLive"); if (!b) return;
  const r = C.p.timeScale().getVisibleLogicalRange(), n = drawn?.candles.length || 0;
  b.hidden = !r || !n || r.to >= n - 1.5;
}
function labels(t) {
  const s = drawn; if (!s || !s.candles.length) { $("labP").textContent = ""; $("labC").textContent = ""; return; }
  const i = t == null ? s.candles.length - 1 : s.ts.indexOf(t);
  if (i < 0) return;
  const b = s.candles[i], st = S, f = st.flow.get(s.ts[i]) || { b: 0, s: 0 };
  const v = s.vwap.find(x => x.time === s.ts[i]), c = s.cvd.find(x => x.time === s.ts[i]);
  const d = pxD(b.close);
  $("labP").innerHTML = `${hms(s.ts[i]).slice(0, 5)} ${st.kind === "crypto" ? "UTC" : "NY"} · O <b>${fmtN(b.open, d)}</b> H <b>${fmtN(b.high, d)}</b> L <b>${fmtN(b.low, d)}</b> C <b>${fmtN(b.close, d)}</b>`
    + (v ? ` · <span style="color:${b.close >= v.value ? COLS.up : COLS.dn}">${prefs.avg.toUpperCase()}</span> <b>${fmtN(v.value, d)}</b>`
      + (v.sd ? ` <span style="color:var(--faint)">(${((b.close - v.value) / v.sd >= 0 ? "+" : "")}${((b.close - v.value) / v.sd).toFixed(1)}σ)</span>` : "") : "");
  const top = $("cPrice").offsetTop + $("cPrice").offsetHeight + 8;
  $("labC").style.top = top + "px";
  $("labC").innerHTML = `CVD <b>${c ? fmtK(c.cvd) : "–"}</b> · this minute: buy <b class="pos">${fmtK(f.b)}</b> sell <b class="neg">${fmtK(f.s)}</b> Δ <b class="${f.b - f.s >= 0 ? "pos" : "neg"}">${fmtK(f.b - f.s)}</b> ${esc(st.unit)}`;
}

// ------------------------------------------------------------------ daily lines (ATAS "Daily Lines, PreviousDay")
// Previous regular session's high, close, low, open and the half gap (halfway between that close and today's open, the
// usual first target when a gap fills); today's open, today's high/low so far and the pre-market high/low (stocks).
function dailyLevels(st, s) {
  const out = [], P = st.prev, day = Math.floor((s.ts.at(-1) ?? 0) / 86400) * 86400;
  if (P) out.push(["Prev. Day High", P.h, COLS.prev, 0, 2], ["Prev. Day Close", P.c, COLS.prev, 0, 2], ["Prev. Day Low", P.l, COLS.prev, 0, 2], ["Prev. Day Open", P.o, COLS.prev, 0, 2]);
  let open = null, hi = -Infinity, lo = Infinity, pmH = -Infinity, pmL = Infinity;
  for (const c of s.candles) {
    const m = (c.time - day) / 60;
    if (c.time < day) continue;
    if (st.kind === "stock" && m < 570) { if (m >= 240) { pmH = Math.max(pmH, c.high); pmL = Math.min(pmL, c.low); } continue; }
    if (open == null) open = c.open;
    hi = Math.max(hi, c.high); lo = Math.min(lo, c.low);
  }
  if (st.kind === "crypto" && st.todayOpen != null) open = st.todayOpen;
  if (P && open != null && Math.abs(open - P.c) > 1e-9) out.push(["Prev. Day Half Gap", (P.c + open) / 2, COLS.prev, 0, 2]);
  if (open != null) out.push(["Today's Open", open, COLS.today, 0, 1]);
  if (isFinite(hi)) out.push(["Day High", hi, COLS.today, 2, 1], ["Day Low", lo, COLS.today, 2, 1]);
  if (isFinite(pmH)) out.push(["PM High", pmH, COLS.pm, 2, 1], ["PM Low", pmL, COLS.pm, 2, 1]);
  return out;
}
function clearLines(st) { for (const l of st?.lines || []) try { C.candle.removePriceLine(l); } catch {} if (st) { st.lines = []; st.linesKey = ""; } }
function dailyLines(st, s) {
  const lv = prefs.dlines ? dailyLevels(st, s) : [];
  const key = JSON.stringify(lv.map(x => [x[0], +x[1].toFixed(6)]));
  if (key === st.linesKey) return;
  clearLines(st); st.linesKey = key;
  st.lines = lv.map(([title, price, color, lineStyle, lineWidth]) => C.candle.createPriceLine({ price, color, lineWidth, lineStyle, axisLabelVisible: true, title }));
}

// ------------------------------------------------------------------ canvas behind the candles: band shading, fixed-range profiles
let ovlQ = 0, frvpPick = null;              // frvpPick: picking a range {a: first candle's time or null, hover}
function askOvl() { if (!ovlQ) ovlQ = requestAnimationFrame(paintOvl); }
function paintOvl() {
  ovlQ = 0;
  const el = $("cPrice"), cv = C.cv, s = drawn, st = S;
  if (!cv) return;
  const dpr = devicePixelRatio || 1, w = el.clientWidth, h = el.clientHeight;
  if (cv.width !== Math.round(w * dpr) || cv.height !== Math.round(h * dpr)) { cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr); cv.style.width = w + "px"; cv.style.height = h + "px"; }
  const ctx = cv.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, w, h);
  if (!s || !st || !s.candles.length) return;
  const tsc = C.p.timeScale(), W = w - C.p.priceScale("right").width(), H = h - tsc.height();
  if (!(W > 0)) return;
  ctx.save(); ctx.beginPath(); ctx.rect(0, 0, W, H); ctx.clip();
  const X = t => tsc.timeToCoordinate(t), Y = p => C.candle.priceToCoordinate(p);
  const fill = (A, B, color) => {
    ctx.beginPath(); let k0 = -1;
    for (let k = 0; k < A.length; k++) { const x = X(A[k].time), y = Y(A[k].value); if (x == null || y == null) continue; if (k0 < 0) { ctx.moveTo(x, y); k0 = k; } else ctx.lineTo(x, y); }
    for (let k = B.length - 1; k >= 0; k--) { const x = X(B[k].time), y = Y(B[k].value); if (x == null || y == null) continue; ctx.lineTo(x, y); }
    if (k0 >= 0) { ctx.closePath(); ctx.fillStyle = color; ctx.fill(); }
  };
  if (prefs.bands && s.up[0].length > 1) {
    fill(s.up[0], s.up[2], "rgba(242,54,69,.14)");
    fill(s.dn[0], s.dn[2], "rgba(8,153,129,.17)");
    fill(s.dn[0], s.up[0], "rgba(139,152,165,.07)");
  }
  const bw = Math.max(2, tsc.options().barSpacing || 6);
  for (const r of st.frvp || []) drawRange(ctx, s, r, X, Y, bw);
  if (frvpPick?.a != null && frvpPick.hover != null) {          // the range being picked
    const a = Math.min(frvpPick.a, frvpPick.hover), b = Math.max(frvpPick.a, frvpPick.hover), xa = X(a), xb = X(b);
    if (xa != null && xb != null) { ctx.fillStyle = "rgba(77,141,255,.12)"; ctx.fillRect(xa - bw / 2, 0, xb - xa + bw, H); }
  }
  ctx.restore();
}
// one fixed-range volume profile: rows grow rightwards from the range's first candle (60% of its width at most), point of
// control in orange across the range, value area (70% of the volume) edges dashed, a label with the numbers
function drawRange(ctx, s, r, X, Y, bw) {
  const last = s.ts.at(-1), b = r.b ?? last;
  const bars = s.candles.filter(c => c.time >= r.a && c.time <= b);
  if (!bars.length) return;
  const vols = new Map(s.vol.map(v => [v.time, v.value]));
  const rowsIn = bars.map(c => [c.time, c.open, c.high, c.low, c.close, vols.get(c.time) || 0]);
  const hi = Math.max(...bars.map(c => c.high)), lo = Math.min(...bars.map(c => c.low));
  const yh = Y(hi), yl = Y(lo), xa = X(r.a), xb = X(b);
  if (yh == null || yl == null || xa == null || xb == null) return;
  const pf = buildProfile(rowsIn, { rows: clamp(Math.round((yl - yh) / 4), 16, 140) });
  if (!pf) return;
  const x0 = xa - bw / 2, x1 = xb + bw / 2, maxW = Math.max(30, (x1 - x0) * 0.6), top = Math.max(...pf.vol);
  ctx.fillStyle = "rgba(77,141,255,.05)"; ctx.fillRect(x0, yh, x1 - x0, yl - yh);
  ctx.strokeStyle = "rgba(77,141,255,.35)"; ctx.setLineDash([3, 3]); ctx.strokeRect(x0, yh, x1 - x0, yl - yh); ctx.setLineDash([]);
  const [va0, va1] = pf.vaRows;
  for (let k = 0; k < pf.rows; k++) {
    if (!pf.vol[k]) continue;
    const y0 = Y(pf.lo + (k + 1) * pf.step), y1 = Y(pf.lo + k * pf.step);
    if (y0 == null || y1 == null) continue;
    const len = pf.vol[k] / top * maxW, hg = Math.max(1, y1 - y0 - (y1 - y0 > 3 ? 1 : 0));
    ctx.fillStyle = k === pf.pocRow ? "rgba(245,158,11,.85)" : k >= va0 && k <= va1 ? "rgba(77,141,255,.5)" : "rgba(77,141,255,.22)";
    ctx.fillRect(x0, y0, len, hg);
  }
  const hl = (p, col, dash, wd) => { const y = Y(p); if (y == null) return; ctx.beginPath(); ctx.setLineDash(dash); ctx.strokeStyle = col; ctx.lineWidth = wd; ctx.moveTo(x0, y); ctx.lineTo(x1, y); ctx.stroke(); ctx.setLineDash([]); };
  hl(pf.poc, "rgba(245,158,11,.9)", [], 1.5); hl(pf.vah, "rgba(96,165,250,.7)", [4, 3], 1); hl(pf.val, "rgba(96,165,250,.7)", [4, 3], 1);
  const d = pxD(pf.poc);
  ctx.font = "11px Sora, sans-serif"; ctx.fillStyle = "rgba(232,238,255,.85)";
  ctx.fillText(`POC ${fmtN(pf.poc, d)} · VA ${fmtN(pf.val, d)}–${fmtN(pf.vah, d)} · vol ${fmtK(pf.total)}${r.b == null ? " · live" : ""}`, x0 + 4, Math.max(12, yh - 5));
}
const frvpKey = st => `frvp.${st.sym}.${st.date}`;
function frvpButton() {
  const b = $("bFrvp"); if (!b) return;
  b.classList.toggle("on", !!frvpPick);
  $("hint").textContent = !frvpPick ? "" : frvpPick.a == null ? "Tap the first candle of the range" : "Now tap the last candle (the newest one keeps it growing live)";
}
function frvpClick(p) {
  if (!frvpPick || p?.time == null || !S || !drawn) return;
  if (frvpPick.a == null) { frvpPick.a = p.time; frvpPick.hover = p.time; frvpButton(); askOvl(); return; }
  let a = frvpPick.a, b = p.time;
  if (b < a) [a, b] = [b, a];
  S.frvp.push({ a, b: b >= drawn.ts.at(-1) ? null : b });
  store.set(frvpKey(S), S.frvp);
  frvpPick = null; frvpButton(); askOvl();
}

// ------------------------------------------------------------------ reversal signals (first two hours, stocks)
// The exhaustion reversal from engine/ai_scalp.py ("exhaust", 4 Dec 2026), same numbers: in the last 20 minutes price ran
// 2.5%+ to an extreme set in the last 3 minutes, the close at that extreme was 1+ standard deviation from VWAP, CVD drove
// the run, and now a minute turns: SELL = closes under the previous close, in the lower half of its range, on net selling
// (after a rally); the mirror after a drop is only a "bottom?" watch mark - buying flushes was a coin flip in the
// backtest (49%), so confirm it on the DOM (bids holding, selling absorbed) before buying.
// Backtest, 32 AI stocks, May-Nov 2026: SELL right 54% after 30 min (53% / 56% in the two halves), +0.23% after 60 min.
// 09:35-11:29 New York candles, closed minutes only, at most 2 per side a day, 15+ minutes apart (as the backtest).
const EX = { look: 20, move: 0.025, z: 1.0, gap: 15, max: 2 };
function exhaustSignals(st, s) {
  if (st.kind !== "stock" || st.loading || !s.cvd.length) return [];
  const day = Math.floor(s.ts.at(-1) / 86400) * 86400, open = day + 9.5 * 3600;
  if (st.sessStart !== open) return [];
  const i0 = s.ts.findIndex(t => t >= open);
  const cs = s.candles.slice(i0), n = Math.min(cs.length, s.vwap.length, s.cvd.length);
  const nowMin = Math.floor((Date.now() / 1000 + st.off) / 60) * 60;
  const H = cs.map(c => c.high), L = cs.map(c => c.low), C = cs.map(c => c.close);
  const W = s.vwap.map(v => v.value), SD = s.vwap.map(v => v.sd), CV = s.cvd.map(c => c.cvd), D = s.cvd.map(c => c.close - c.open);
  const vol = cs.map(c => st.bars.get(c.time)?.v || 0);
  const out = [], cnt = { 1: 0, "-1": 0 }, last = {};
  for (let i = 10; i < n; i++) {
    const t = cs[i].time, m = (t - day) / 60;
    if (m < 575 || m > 689) continue;
    if (t >= nowMin && !st.closed) continue;                  // the minute still forming
    const w0 = Math.max(0, i - EX.look);
    for (const side of [1, -1]) {
      let ke = w0;
      for (let k = w0; k <= i; k++) if (side > 0 ? L[k] < L[ke] : H[k] > H[ke]) ke = k;
      if (i - ke > 2) continue;
      let ks = w0;
      for (let k = w0; k <= ke; k++) if (side > 0 ? H[k] > H[ks] : L[k] < L[ks]) ks = k;
      const move = side > 0 ? H[ks] / L[ke] - 1 : H[ke] / L[ks] - 1;
      if (move < EX.move) continue;
      const z = SD[ke] > 0 ? (C[ke] - W[ke]) / SD[ke] : 0;
      if (-side * z < EX.z) continue;
      let vr = 0; for (let k = ks; k <= ke; k++) vr += vol[k];
      if (!(-side * (CV[ke] - CV[ks]) / (vr || 1) > 0)) continue;
      const rng = H[i] - L[i], pos = rng > 0 ? (C[i] - L[i]) / rng : 0.5;
      const ok = side > 0 ? C[i] > C[i - 1] && pos >= 0.5 && D[i] > 0 : C[i] < C[i - 1] && pos <= 0.5 && D[i] < 0;
      if (!ok || cnt[side] >= EX.max || (last[side] != null && t - last[side] < EX.gap * 60)) continue;
      cnt[side]++; last[side] = t;
      out.push({ time: t, side, price: C[i], move: move * 100, z: -side * z, i });
    }
  }
  return out;
}
function sigBox(st, s) {
  const el = $("sigs"); if (!el) return;
  if (st.kind !== "stock") { el.innerHTML = '<div class="empty">Reversal signals are for stocks (first two hours).</div>'; return; }
  if (st.loading) { el.innerHTML = '<div class="empty">Waiting for the day\'s order flow…</div>'; return; }
  const cl = new Map(s.candles.map(c => [c.time, c.close])), lastPx = s.candles.at(-1)?.close;
  const rows = [...(st.sigs || [])].reverse().map(g => {
    const f30 = cl.get(g.time + 1800), now = lastPx != null ? g.side * (lastPx / g.price - 1) * 100 : null;
    const r30 = f30 != null ? g.side * (f30 / g.price - 1) * 100 : null;
    const pc = x => x == null ? "–" : `<span class="${x >= 0 ? "pos" : "neg"}">${x >= 0 ? "+" : ""}${x.toFixed(2)}%</span>`;
    return `<div class="sg ${g.side < 0 ? "sell" : "watch"}"><b>${g.side < 0 ? "SELL" : "BOTTOM?"}</b><span>${hms(g.time).slice(0, 5)}</span>
      <span>${fmtN(g.price, pxD(g.price))}</span><span title="run ${g.move.toFixed(1)}%, ${g.z.toFixed(1)}σ from VWAP">30m ${pc(r30)}</span><span>now ${pc(now)}</span></div>`;
  }).join("");
  el.innerHTML = (rows || '<div class="empty">No reversal signal yet today (09:35-11:30 New York).</div>') +
    `<div class="note" style="margin-top:8px"><b style="color:#ef4444">SELL</b>: a fast 2.5%+ rally, 1σ+ above VWAP, driven by CVD, then a candle turning down on selling. Backtest (32 AI stocks, May-Nov): price lower 30 min later 54% of the time, +0.23% after an hour on average - a tilt, not a sure thing.
      <b style="color:#F5B544">BOTTOM?</b>: the mirror after a flush. Buying it blind was a coin flip in the backtest, so only buy if the DOM confirms (bids holding, selling absorbed). % = move in the signal's direction.</div>`;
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
// ------------------------------------------------------------------ depth of market (ATAS-style DOM ladder)
// Rows of price (grouped by `step`), centred on the last trade: resting bids on the left, asks on the right (crypto: the whole
// Binance book; stocks: only the best bid and ask - Alpaca has no deeper book), and the volume traded at each price since
// the page opened (sells hit the bid on the far left, buys lifting the ask on the far right). Walls (3x the usual size) are
// bold; a size that jumps flashes green (orders added) or red (orders pulled or filled).
const DOM_ROWS = 15;                      // rows each side of the centre
const niceStep = x => { const e = 10 ** Math.floor(Math.log10(x)), m = x / e; return (m < 1.5 ? 1 : m < 3.5 ? 2.5 : m < 7.5 ? 5 : 10) * e; };
function domStep(st, px) {
  if (st.dom.step) return st.dom.step;
  return st.kind === "stock" ? 0.01 : Math.max(0.01, niceStep(px * 0.00004));
}
let domQ = 0;
function bookBox() { if (!domQ) domQ = setTimeout(() => { domQ = 0; domRender(); }, 180); }
function domRender() {
  const st = S; if (!st) return;
  const last = st.lastPx ?? drawn?.candles?.at(-1)?.close;
  $("bookTitle").textContent = st.kind === "crypto" ? "Depth of market" : "Depth of market (best bid/ask)";
  if (last == null) { $("book").innerHTML = '<div class="empty">Waiting for prices…</div>'; return; }
  const step = domStep(st, last), dp = Math.max(pxD(last), step < 0.01 ? 4 : step < 1 ? 2 : 0);
  const bids = new Map(), asks = new Map(), keyB = p => Math.floor(p / step + 1e-9), keyA = p => Math.ceil(p / step - 1e-9);
  if (st.lob) {
    for (const [p, q] of st.lob.b) bids.set(keyB(p), (bids.get(keyB(p)) || 0) + q);
    for (const [p, q] of st.lob.a) asks.set(keyA(p), (asks.get(keyA(p)) || 0) + q);
  } else if (st.quote?.bp) { bids.set(keyB(st.quote.bp), st.quote.bs); asks.set(keyA(st.quote.ap), st.quote.as); }
  const traded = new Map();
  for (const [pk, v] of st.vap) { const k = Math.round(pk / 100 / step); const t = traded.get(k) || { b: 0, s: 0 }; t.b += v.b; t.s += v.s; traded.set(k, t); }
  const lk = Math.round(last / step);
  if (st.dom.center == null || Math.abs(lk - st.dom.center) > DOM_ROWS * 0.6 || st.dom.auto !== false && Math.abs(lk - st.dom.center) > 3) st.dom.center = lk;
  const keys = []; for (let k = st.dom.center + DOM_ROWS; k >= st.dom.center - DOM_ROWS; k--) keys.push(k);
  const sizes = keys.flatMap(k => [bids.get(k) || 0, asks.get(k) || 0]).filter(x => x > 0);
  const mx = Math.max(...sizes, 1), med = sizes.length ? [...sizes].sort((a, b) => a - b)[Math.floor(sizes.length / 2)] : 0;
  const tmx = Math.max(1, ...keys.map(k => { const t = traded.get(k); return t ? Math.max(t.b, t.s) : 0; }));
  const bestB = Math.max(...bids.keys()), bestA = Math.min(...asks.keys());
  const flash = (side, k, q) => {
    const id = side + k, old = st.dom.prev.get(id); st.dom.prev.set(id, q);
    if (old == null || !med) return "";
    const ch = q - old;
    return Math.abs(ch) >= Math.max(med, 0.25 * old) ? (ch > 0 ? " add" : " pull") : "";
  };
  const cell = (q, cls, max, wall) => q ? `<td class="${cls}${wall && q >= 3 * med ? " wall" : ""}"><span class="bg" style="width:${Math.min(100, q / max * 100)}%"></span>${fmtK(q)}</td>` : `<td class="${cls}"></td>`;
  const rows = keys.map(k => {
    const b = bids.get(k) || 0, a = asks.get(k) || 0, t = traded.get(k);
    const fb = b ? flash("b", k, b) : (st.dom.prev.delete("b" + k), ""), fa = a ? flash("a", k, a) : (st.dom.prev.delete("a" + k), "");
    const cls = (k === lk ? "last " : "") + (k === bestB ? "bb " : "") + (k === bestA ? "ba " : "");
    return `<tr class="${cls}">${cell(t?.s, "ts", tmx, false)}${cell(b, "bq" + fb, mx, true)}<td class="pr">${fmtN(k * step, dp)}</td>${cell(a, "aq" + fa, mx, true)}${cell(t?.b, "tb", tmx, false)}</tr>`;
  }).join("");
  let bq = 0, aq = 0;
  for (const k of keys) { bq += bids.get(k) || 0; aq += asks.get(k) || 0; }
  const imb = bq + aq ? (bq - aq) / (bq + aq) : 0;
  if (!st.dom.opts) {                                      // the row-size choices, once per ticker (kept out of the redraw)
    const steps = st.kind === "stock" ? [0.01, 0.05, 0.1, 0.25, 0.5] : [...new Set([1, 2, 5, 10, 25, 50, 100].map(m => +(niceStep(last * 0.00004) / 5 * m).toPrecision(3)))];
    $("domStep").innerHTML = ['<option value="0">auto</option>', ...steps.map(x => `<option value="${x}">${fmtN(x, x < 1 ? 2 : x < 10 ? 1 : 0)}</option>`)].join("");
    $("domStep").value = "0"; st.dom.opts = true;
  }
  $("book").innerHTML = `<div class="split" title="Resting size on the ladder: bids vs asks"><div class="b" style="width:${50 + imb * 50}%"></div><div class="s" style="width:${50 - imb * 50}%"></div></div>
    <div class="meter-k" style="margin-top:3px"><span>bids ${fmtK(bq)}</span><span>${imb >= 0 ? "+" : ""}${Math.round(imb * 100)}%</span><span>asks ${fmtK(aq)}</span></div>
    <table class="dom"><thead><tr><th>sold</th><th>bid</th><th>price</th><th>ask</th><th>bought</th></tr></thead><tbody>${rows}</tbody></table>
    <div class="note" style="margin-top:6px">${st.kind === "crypto" ? "Whole Binance book, live. Bold = a wall (3x the usual size). Green flash = orders added, red = pulled or filled." :
      "Stocks: Alpaca has no order book depth, so only the best bid and ask show; sold/bought (volume traded at each price) is complete."} Sold/bought count since you opened the page.</div>`;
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
  const pk = Math.round(p * 100), va = st.vap.get(pk) || { b: 0, s: 0 };     // traded volume at each price (cents), for the DOM
  if (side > 0) va.b += q; else if (side < 0) va.s += q;
  st.vap.set(pk, va);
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
  st.prev = first.prev ? { o: first.prev.o, h: first.prev.h, l: first.prev.l, c: first.prev.c, date: first.prev.date } : null;
  st.frvp = store.get(frvpKey(st), []);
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
  const dk = await getJson(`${BIN}klines?symbol=${pair}&interval=1d&limit=2`).catch(() => null);
  const kd = dk?.at(-1), kp = dk?.length > 1 ? dk[0] : null;
  st.prevClose = kd ? +kd[1] : null;                    // today's open (00:00 UTC)
  st.todayOpen = kd ? +kd[1] : null;
  st.prev = kp ? { o: +kp[1], h: +kp[2], l: +kp[3], c: +kp[4] } : null;   // yesterday's UTC day, for the daily lines
  st.date = new Date().toISOString().slice(0, 10);
  st.frvp = store.get(frvpKey(st), []);
  st.loading = false; st.fit = true;
  draw(true); quoteBox();
  const ws = st.ws = new WebSocket(`${BIN_WS}${pair.toLowerCase()}@kline_1m/${pair.toLowerCase()}@aggTrade/${pair.toLowerCase()}@depth@100ms`);
  let ticks = 0;
  // the whole order book, kept locally (Binance's recipe): buffer the updates, take a 1000-level snapshot, drop updates it
  // already includes, then apply each one in order; a missing update means a fresh snapshot
  let buf = [], synced = false, lastU = 0, syncing = false;
  const apply = ev => {
    if (ev.u <= lastU) return true;
    if (ev.U > lastU + 1) { resync(); return false; }
    for (const [p, q] of ev.b) { const x = +p, y = +q; if (y) st.lob.b.set(x, y); else st.lob.b.delete(x); }
    for (const [p, q] of ev.a) { const x = +p, y = +q; if (y) st.lob.a.set(x, y); else st.lob.a.delete(x); }
    lastU = ev.u; return true;
  };
  const resync = async () => {
    if (syncing) return; syncing = true; synced = false;
    try {
      const snap = await getJson(`${BIN}depth?symbol=${pair}&limit=1000`);
      if (!alive(st)) return;
      st.lob = { b: new Map(snap.bids.map(r => [+r[0], +r[1]])), a: new Map(snap.asks.map(r => [+r[0], +r[1]])) };
      lastU = snap.lastUpdateId;
      const pend = buf; buf = []; synced = true;
      for (const ev of pend) if (!apply(ev)) break;
      topBook(); bookBox();
    } catch (e) { console.warn("depth snapshot", e); setTimeout(() => alive(st) && resync(), 3000); }
    finally { syncing = false; }
  };
  const topBook = () => {                                  // the top 20 levels for the live read's imbalance
    if (!st.lob) return;
    const px = st.lastPx;
    if (px && ticks % 200 === 0) for (const side of [st.lob.b, st.lob.a]) for (const k of side.keys()) if (Math.abs(k / px - 1) > 0.05) side.delete(k);
    st.book = { b: [...st.lob.b].sort((x, y) => y[0] - x[0]).slice(0, 20), a: [...st.lob.a].sort((x, y) => x[0] - y[0]).slice(0, 20) };
  };
  ws.onopen = () => { if (alive(st)) { setStatus("Live · Binance", "live"); resync(); } };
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
    } else if (d.e === "depthUpdate") {
      if (!synced) { buf.push(d); if (buf.length > 2000) buf.shift(); return; }
      if (!apply(d)) return;
      if (++ticks % 2 === 0) { topBook(); bookBox(); }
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
  clearLines(S); frvpPick = null; frvpButton();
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
  $("domStep").addEventListener("change", e => { if (!S) return; S.dom.step = +e.target.value; S.dom.center = null; S.dom.prev.clear(); domRender(); });
  $("domCenter").addEventListener("click", () => { if (S) { S.dom.center = null; domRender(); } });
  // chart tools: VWAP / TWAP, bands, daily lines, fixed-range volume profile
  const syncTools = () => {
    for (const b of document.querySelectorAll("[data-avg]")) b.classList.toggle("on", b.dataset.avg === prefs.avg);
    $("bBands").classList.toggle("on", prefs.bands); $("bLines").classList.toggle("on", prefs.dlines);
  };
  syncTools();
  document.querySelectorAll("[data-avg]").forEach(b => b.addEventListener("click", () => { prefs.avg = b.dataset.avg; store.set("avg", prefs.avg); syncTools(); draw(true); }));
  $("bBands").addEventListener("click", () => { prefs.bands = !prefs.bands; store.set("bands", prefs.bands); syncTools(); draw(true); });
  $("bLines").addEventListener("click", () => { prefs.dlines = !prefs.dlines; store.set("dlines", prefs.dlines); syncTools(); draw(true); });
  $("bFrvp").addEventListener("click", () => { frvpPick = frvpPick ? null : { a: null, hover: null }; frvpButton(); askOvl(); });
  $("bLive").addEventListener("click", () => {
    const r = C.p.timeScale().getVisibleLogicalRange(), n = drawn?.candles.length || 0; if (!n) return;
    const w = r ? Math.max(30, r.to - r.from) : 150;
    C.p.timeScale().setVisibleLogicalRange({ from: n - 1 + 6 - w, to: n - 1 + 6 }); liveBtn();
  });
  $("bFrvpClr").addEventListener("click", () => { if (!S) return; if (S.frvp.length) S.frvp.pop(); store.set(frvpKey(S), S.frvp); askOvl(); });
  document.addEventListener("keydown", e => { if (e.key === "Escape" && frvpPick) { frvpPick = null; frvpButton(); askOvl(); } });
  const start = decodeURIComponent(location.hash.slice(1)) || store.get("last", "NVDA");
  window.addEventListener("hashchange", () => { const h = decodeURIComponent(location.hash.slice(1)); if (h && h !== S?.sym) open(h); });
  open(start);
  setInterval(() => { if (S?.kind === "stock" && !S.loading) analyse(); }, 2000);
  window.addEventListener("beforeunload", () => S && store.set("last", S.sym));
}
if (window.LightweightCharts && document.getElementById("cPrice")) init();
