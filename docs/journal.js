// Trading journal: a calendar of daily wins and losses, statistics per strategy, goals and targets, and news.
//
// Everything is kept on the device in localStorage under "signaldesk.journal". account.js copies every
// "signaldesk.*" key to the logged-in account (Supabase, readable only by its owner), so the journal follows
// the login to iPhone, Mac and the web. Nothing is written to the repository: real P&L never goes in docs/.
//
// Trade times are New York time, like the strategy rules. Profit and R are worked out from the prices
// (entry, stop, exit, size, costs); a P&L or R typed by hand wins over the worked-out one.

const KEY = "signaldesk.journal";
const app = document.getElementById("app");
const dlg = document.getElementById("dlg");

// ------------------------------------------------------------------ storage
const DEFAULTS = () => ({
  v: 1,
  trades: [],
  days: {},                       // "YYYY-MM-DD": { note, rules: true|false }
  goals: { startBalance: 2000, dayTarget: 100, dayMaxLoss: 100, weekTarget: 300, monthTarget: 1000, maxTrades: 4, winRate: 45, minR: 0 },
  monthGoals: {},                 // "YYYY-MM": { monthTarget, dayTarget, ... } overrides for one month
  strategies: [
    { id: "A", name: "CVD reversal", color: "#4D8DFF" },
    { id: "B", name: "Level bounce", color: "#A78BFA" },
    { id: "O", name: "Other", color: "#8390AC" },
  ],
  settings: { size: 10000, symbol: "SNDK" },
});
function load() {
  const d = DEFAULTS();
  try {
    const j = JSON.parse(localStorage.getItem(KEY));
    if (j && typeof j === "object") return { ...d, ...j, goals: { ...d.goals, ...(j.goals || {}) }, settings: { ...d.settings, ...(j.settings || {}) } };
  } catch {}
  return d;
}
let J = load();
const save = () => { localStorage.setItem(KEY, JSON.stringify(J)); };
// another tab or the account sync changed it
window.addEventListener("storage", e => { if (e.key === KEY) { J = load(); render(); } });
document.addEventListener("visibilitychange", () => { if (!document.hidden) { const n = load(); if (JSON.stringify(n) !== JSON.stringify(J)) { J = n; render(); } } });

// ------------------------------------------------------------------ helpers
const esc = t => String(t ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const num = v => (v === "" || v == null ? NaN : Number(String(v).replace(",", ".")));
const ok = v => Number.isFinite(v);
const uid = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 7);
const cls = v => (v > 0 ? "up" : v < 0 ? "down" : "");
const money = (v, d = 2) => !ok(v) ? "–" : (v < 0 ? "−$" : v > 0 ? "+$" : "$") + Math.abs(v).toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
const usd = (v, d = 0) => !ok(v) ? "–" : (v < 0 ? "−$" : "$") + Math.abs(v).toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
const short$ = v => { if (!ok(v)) return "–"; const a = Math.abs(v), s = v < 0 ? "−" : v > 0 ? "+" : ""; return s + "$" + (a >= 10000 ? (a / 1000).toFixed(0) + "k" : a >= 1000 ? (a / 1000).toFixed(1) + "k" : a.toFixed(0)); };
const rr = (v, d = 2) => !ok(v) ? "–" : (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v).toFixed(d) + "R";
const pct = (v, d = 0) => !ok(v) ? "–" : (v * 100).toFixed(d) + "%";
const px = v => !ok(v) ? "–" : v.toFixed(2);
const nyToday = () => new Intl.DateTimeFormat("en-CA", { timeZone: "America/New_York" }).format(new Date());
const D = iso => new Date(iso + "T12:00:00Z");
const isoOf = d => d.toISOString().slice(0, 10);
const addDays = (iso, n) => { const d = D(iso); d.setUTCDate(d.getUTCDate() + n); return isoOf(d); };
const dow = iso => D(iso).getUTCDay();                   // 0 Sun … 6 Sat
const monday = iso => addDays(iso, -((dow(iso) + 6) % 7));
const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
const DOWS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
const monthName = ym => `${MONTHS[+ym.slice(5, 7) - 1]} ${ym.slice(0, 4)}`;
const dayName = iso => `${DOWS[dow(iso)]} ${+iso.slice(8)} ${MONTHS[+iso.slice(5, 7) - 1].slice(0, 3)} ${iso.slice(0, 4)}`;
const shiftMonth = (ym, n) => { const d = new Date(Date.UTC(+ym.slice(0, 4), +ym.slice(5, 7) - 1 + n, 1)); return d.toISOString().slice(0, 7); };
const strat = id => J.strategies.find(s => s.id === id) || { id, name: id || "–", color: "#8390AC" };
const toMin = t => { const m = /^(\d{1,2}):(\d{2})/.exec(t || ""); return m ? +m[1] * 60 + +m[2] : NaN; };
function toast(t) { document.querySelector(".toast")?.remove(); const el = document.createElement("div"); el.className = "toast"; el.textContent = t; document.body.appendChild(el); setTimeout(() => el.remove(), 2600); }

// ------------------------------------------------------------------ one trade, worked out
function calc(t) {
  const dir = t.side === "S" ? -1 : 1;
  const entry = num(t.entry), stop = num(t.stop), target = num(t.target), exit = num(t.exit), fees = ok(num(t.fees)) ? num(t.fees) : 0;
  let qty = num(t.qty);
  if (!ok(qty) && ok(entry) && entry > 0) qty = (J.settings.size || 0) / entry;
  const risk = ok(entry) && ok(stop) ? Math.abs(entry - stop) : NaN;
  const riskUsd = ok(risk) && ok(qty) ? risk * qty : NaN;
  let pnl = num(t.pnl);
  const pnlTyped = ok(pnl);
  if (!pnlTyped) pnl = ok(entry) && ok(exit) && ok(qty) ? (exit - entry) * dir * qty - fees : NaN;
  let r = num(t.r);
  if (!ok(r)) r = ok(pnl) && riskUsd > 0 ? pnl / riskUsd : NaN;
  const plannedRR = ok(risk) && risk > 0 && ok(target) ? Math.abs(target - entry) / risk : NaN;
  const hold = toMin(t.exitTime) - toMin(t.time);
  return { ...t, dir, qty, risk, riskUsd, pnl, r, fees, plannedRR, hold: ok(hold) && hold >= 0 ? hold : NaN };
}
const sortT = (a, b) => (a.date + (a.time || "")).localeCompare(b.date + (b.time || ""));
const all = () => J.trades.map(calc).filter(t => t.date).sort(sortT);

// trades grouped by day: { iso: { pnl, r, n, wins, losses, trades } }
function byDay(list) {
  const m = {};
  for (const t of list) {
    const d = m[t.date] ||= { pnl: 0, r: 0, n: 0, wins: 0, losses: 0, trades: [], rN: 0 };
    d.n++; d.trades.push(t);
    if (ok(t.pnl)) { d.pnl += t.pnl; if (t.pnl > 0) d.wins++; else if (t.pnl < 0) d.losses++; }
    if (ok(t.r)) { d.r += t.r; d.rN++; }
  }
  return m;
}

// ------------------------------------------------------------------ goals
function goalsFor(ym) { return { ...J.goals, ...(J.monthGoals[ym] || {}) }; }
function dayFlags(iso, d) {
  const g = goalsFor(iso.slice(0, 7)), f = [];
  if (!d || !d.n) return f;
  if (g.dayTarget > 0 && d.pnl >= g.dayTarget) f.push(["hit", "🎯", "Daily target reached"]);
  if (g.dayMaxLoss > 0 && d.pnl <= -g.dayMaxLoss) f.push(["brk", "MAX", "Daily max loss reached"]);
  if (g.maxTrades > 0 && d.n > g.maxTrades) f.push(["ovr", d.n + "/" + g.maxTrades, "More trades than your daily limit"]);
  return f;
}

// ------------------------------------------------------------------ statistics
function stats(list) {
  const s = { n: list.length, wins: 0, losses: 0, be: 0, net: 0, gw: 0, gl: 0, sumR: 0, nR: 0, best: null, worst: null, fees: 0,
    maxDD: 0, maxDDpct: 0, curW: 0, curL: 0, maxW: 0, maxL: 0, holdSum: 0, holdN: 0, winR: 0, winRN: 0, lossR: 0, lossRN: 0 };
  let eq = 0, peak = 0, run = 0;
  const start = J.goals.startBalance || 0;
  for (const t of list) {
    if (!ok(t.pnl)) continue;
    s.net += t.pnl; s.fees += t.fees || 0;
    if (t.pnl > 0) { s.wins++; s.gw += t.pnl; run = run > 0 ? run + 1 : 1; }
    else if (t.pnl < 0) { s.losses++; s.gl += t.pnl; run = run < 0 ? run - 1 : -1; }
    else { s.be++; }
    s.maxW = Math.max(s.maxW, run); s.maxL = Math.max(s.maxL, -run);
    if (ok(t.r)) { s.sumR += t.r; s.nR++; if (t.pnl > 0) { s.winR += t.r; s.winRN++; } else if (t.pnl < 0) { s.lossR += t.r; s.lossRN++; } }
    if (!s.best || t.pnl > s.best.pnl) s.best = t;
    if (!s.worst || t.pnl < s.worst.pnl) s.worst = t;
    if (ok(t.hold)) { s.holdSum += t.hold; s.holdN++; }
    eq += t.pnl; peak = Math.max(peak, eq);
    const dd = peak - eq;
    if (dd > s.maxDD) { s.maxDD = dd; s.maxDDpct = (start + peak) > 0 ? dd / (start + peak) : NaN; }
  }
  s.cur = run;
  const counted = s.wins + s.losses + s.be;
  s.counted = counted;
  s.winRate = counted ? s.wins / counted : NaN;
  s.pf = s.gl < 0 ? s.gw / -s.gl : s.gw > 0 ? Infinity : NaN;
  s.avgWin = s.wins ? s.gw / s.wins : NaN;
  s.avgLoss = s.losses ? s.gl / s.losses : NaN;
  s.payoff = ok(s.avgWin) && ok(s.avgLoss) && s.avgLoss < 0 ? s.avgWin / -s.avgLoss : NaN;
  s.exp = counted ? s.net / counted : NaN;
  s.expR = s.nR ? s.sumR / s.nR : NaN;
  s.avgWinR = s.winRN ? s.winR / s.winRN : NaN;
  s.avgLossR = s.lossRN ? s.lossR / s.lossRN : NaN;
  s.avgHold = s.holdN ? s.holdSum / s.holdN : NaN;
  const days = Object.entries(byDay(list)).sort((a, b) => a[0].localeCompare(b[0]));
  s.days = days.length;
  s.greenDays = days.filter(([, d]) => d.pnl > 0).length;
  s.redDays = days.filter(([, d]) => d.pnl < 0).length;
  s.bestDay = days.reduce((b, x) => (!b || x[1].pnl > b[1].pnl ? x : b), null);
  s.worstDay = days.reduce((b, x) => (!b || x[1].pnl < b[1].pnl ? x : b), null);
  s.avgDay = days.length ? s.net / days.length : NaN;
  return s;
}

// ------------------------------------------------------------------ routing
const TABS = ["calendar", "stats", "trades", "goals", "news"];
const UI = { month: nyToday().slice(0, 7), sStrat: "all", sRange: "all", tStrat: "all", tMonth: "all", tFind: "", nFilter: "all", nFind: "" };
const tab = () => { const h = location.hash.slice(1); return TABS.includes(h) ? h : "calendar"; };
window.addEventListener("hashchange", () => { render(); scrollTo(0, 0); });
function render() {
  const t = tab();
  document.querySelectorAll(".tabs a").forEach(a => a.dataset.tab === t ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"));
  ({ calendar: viewCalendar, stats: viewStats, trades: viewTrades, goals: viewGoals, news: viewNews })[t]();
}
const demoBar = () => J.trades.some(t => t.demo)
  ? `<div class="demo">These are example trades, so you can see how the journal looks. <span class="sp"></span><button class="btn sm ghost" data-act="cleardemo">Remove the examples</button></div>` : "";

// ------------------------------------------------------------------ calendar
function viewCalendar() {
  const ym = UI.month, g = goalsFor(ym), list = all(), days = byDay(list), today = nyToday();
  const mlist = list.filter(t => t.date.startsWith(ym)), ms = stats(mlist);
  const first = ym + "-01", last = addDays(shiftMonth(ym, 1) + "-01", -1);
  const maxAbs = Math.max(1, ...Object.entries(days).filter(([k]) => k.startsWith(ym)).map(([, d]) => Math.abs(d.pnl)));
  const targetDays = Object.entries(days).filter(([k, d]) => k.startsWith(ym) && g.dayTarget > 0 && d.pnl >= g.dayTarget).length;
  const breachDays = Object.entries(days).filter(([k, d]) => k.startsWith(ym) && g.dayMaxLoss > 0 && d.pnl <= -g.dayMaxLoss).length;
  const mp = g.monthTarget > 0 ? ms.net / g.monthTarget : NaN;

  let h = `<h1 class="pt">Calendar</h1>${demoBar()}
  <div class="calhead">
    <button class="navb" data-act="mprev" aria-label="Previous month">‹</button>
    <h2>${monthName(ym)}</h2>
    <button class="navb" data-act="mnext" aria-label="Next month">›</button>
    <button class="btn sm ghost" data-act="mtoday">Today</button>
    <span class="sp"></span>
    <button class="btn sm ghost" data-act="mgoals">Goals for ${MONTHS[+ym.slice(5) - 1]}</button>
    <button class="btn sm" data-act="add">+ Log a trade</button>
  </div>
  <div class="tiles">
    <div class="tile panel"><small>Month P&amp;L</small><b class="${cls(ms.net)}">${money(ms.net, 0)}</b>
      <span>${g.monthTarget > 0 ? `of ${usd(g.monthTarget)} target · ${ok(mp) ? Math.round(mp * 100) : 0}%` : "No monthly target set"}</span>
      ${g.monthTarget > 0 ? `<div class="prog ${ms.net < 0 ? "neg" : mp >= 1 ? "done" : ""}"><i style="width:${Math.min(100, Math.max(ms.net < 0 ? 100 : 0, Math.abs(mp) * 100))}%"></i></div>` : ""}</div>
    <div class="tile panel"><small>Win rate</small><b>${pct(ms.winRate)}</b><span>${ms.wins} won · ${ms.losses} lost${g.winRate ? ` · goal ${g.winRate}%` : ""}</span></div>
    <div class="tile panel"><small>Green days</small><b>${ms.greenDays}<span class="faint" style="font-size:15px"> / ${ms.days}</span></b><span>${ms.redDays} red day${ms.redDays === 1 ? "" : "s"}</span></div>
    <div class="tile panel"><small>Total R</small><b class="${cls(ms.sumR)}">${rr(ms.sumR, 1)}</b><span>${ms.n} trade${ms.n === 1 ? "" : "s"} · ${rr(ms.expR)} per trade</span></div>
    <div class="tile panel"><small>Daily target hit</small><b>${targetDays}</b><span>${g.dayTarget > 0 ? `days at ${usd(g.dayTarget)} or more` : "No daily target set"}</span></div>
    <div class="tile panel"><small>Max loss days</small><b class="${breachDays ? "down" : ""}">${breachDays}</b><span>${g.dayMaxLoss > 0 ? `days down ${usd(g.dayMaxLoss)} or more` : "No daily max loss set"}</span></div>
  </div>
  <div class="cal" role="grid" aria-label="${monthName(ym)}">
    ${["Mon", "Tue", "Wed", "Thu", "Fri", "Week"].map(x => `<div class="dow">${x}</div>`).join("")}`;

  for (let wk = monday(first); wk <= last; wk = addDays(wk, 7)) {
    let wp = 0, wn = 0, wr = 0, ww = 0;
    for (let i = 0; i < 7; i++) {
      const iso = addDays(wk, i), d = days[iso];
      if (d) { wp += d.pnl; wn += d.n; wr += d.r; ww += d.wins; }
      if (i >= 5) continue;                  // weekends count in the week total, they don't get a box
      const inM = iso.startsWith(ym), note = J.days[iso]?.note;
      const a = d ? Math.min(1, Math.abs(d.pnl) / maxAbs) : 0;
      const bg = d && d.pnl ? `background:color-mix(in srgb, ${d.pnl > 0 ? "var(--up)" : "var(--down)"} ${Math.round(10 + a * 28)}%, var(--card))` : "";
      const flags = dayFlags(iso, d);
      h += `<button class="day${inM ? "" : " out"}${iso === today ? " today" : ""}" data-day="${iso}" style="${bg}" aria-label="${dayName(iso)}${d ? `, ${money(d.pnl)}, ${d.n} trades` : ""}">
        <span class="dn">${+iso.slice(8)}</span>
        <span class="badges">${flags.map(f => `<span class="bd ${f[0]}" title="${f[2]}">${f[1]}</span>`).join("")}${note ? `<span class="bd note" title="Has a note">✎</span>` : ""}</span>
        ${d ? `<span class="pl ${cls(d.pnl)}">${short$(d.pnl)}</span><span class="meta">${d.n} trade${d.n === 1 ? "" : "s"}<span class="wr"> · ${rr(d.r, 1)}</span></span>` : ""}
      </button>`;
    }
    const wt = goalsFor(ym).weekTarget, wpct = wt > 0 ? Math.max(0, Math.min(1, wp / wt)) : 0;
    h += `<div class="wk"><span class="dn">Week</span>${wn ? `<span class="pl ${cls(wp)}">${short$(wp)}</span>
      <span class="meta">${wn} trades · ${pct(wn ? ww / wn : NaN)}</span>${wt > 0 ? `<div class="prog ${wp < 0 ? "neg" : wp >= wt ? "done" : ""}" title="Week target ${usd(wt)}"><i style="width:${wp < 0 ? 100 : wpct * 100}%"></i></div>` : ""}` : `<span class="meta" style="margin-top:auto">–</span>`}</div>`;
  }
  h += `</div>
  <div class="legend"><span><span class="bd hit">🎯</span> daily target reached</span><span><span class="bd brk">MAX</span> daily max loss reached</span><span><span class="bd ovr">5/4</span> over your trade limit</span><span><span class="bd note">✎</span> day note</span><span>Tap a day to see its trades and write notes.</span></div>`;

  // this month by strategy
  const strats = J.strategies.filter(s => mlist.some(t => t.strat === s.id));
  if (strats.length) {
    h += `<h2 class="sec">${MONTHS[+ym.slice(5) - 1]} by strategy</h2><div class="panel tbl"><table><thead><tr><th>Strategy</th><th class="n">Trades</th><th class="n">Win rate</th><th class="n">R</th><th class="n">P&amp;L</th><th class="n">Profit factor</th></tr></thead><tbody>`;
    for (const s of strats) {
      const x = stats(mlist.filter(t => t.strat === s.id));
      h += `<tr><td><span class="sdot" style="background:${esc(s.color)}"></span>${esc(s.name)}</td><td class="n">${x.n}</td><td class="n">${pct(x.winRate)}</td><td class="n ${cls(x.sumR)}">${rr(x.sumR, 1)}</td><td class="n ${cls(x.net)}">${money(x.net)}</td><td class="n">${pf(x.pf)}</td></tr>`;
    }
    h += `</tbody></table></div>`;
  }
  if (!J.trades.length) h += emptyState();
  app.innerHTML = h;
}
const pf = v => v === Infinity ? "∞" : ok(v) ? v.toFixed(2) : "–";
const emptyState = () => `<div class="panel empty" style="margin-top:20px"><strong>No trades yet</strong>Log your first trade with “+ Log a trade”. Every trade fills in the calendar, the statistics and your goals.<div class="row" style="justify-content:center;margin-top:16px"><button class="btn" data-act="add">+ Log a trade</button><button class="btn ghost" data-act="demo">Show example trades</button></div></div>`;

// ------------------------------------------------------------------ day panel
function openDay(iso) {
  const list = all().filter(t => t.date === iso), d = byDay(list)[iso], info = J.days[iso] || {}, g = goalsFor(iso.slice(0, 7));
  const flags = dayFlags(iso, d);
  dlg.innerHTML = `<div class="dlg">
    <div class="row"><h3>${dayName(iso)}</h3><span class="sp"></span><button class="x" data-act="close" aria-label="Close">✕</button></div>
    <div class="calc" style="margin-top:12px">
      <span>P&amp;L <b class="${cls(d?.pnl)}">${d ? money(d.pnl) : "–"}</b></span><span>R <b class="${cls(d?.r)}">${d ? rr(d.r) : "–"}</b></span>
      <span>Trades <b>${d?.n || 0}</b>${g.maxTrades ? ` / ${g.maxTrades}` : ""}</span><span>Won <b>${d?.wins || 0}</b> · lost <b>${d?.losses || 0}</b></span>
      ${g.dayTarget > 0 ? `<span>Target ${usd(g.dayTarget)} ${d && d.pnl >= g.dayTarget ? `<b class="up">reached</b>` : d ? `<b>${usd(Math.max(0, g.dayTarget - d.pnl))} to go</b>` : ""}</span>` : ""}
    </div>
    ${flags.length ? `<p class="fine" style="margin:8px 0 0">${flags.map(f => `<span class="bd ${f[0]}">${f[1]}</span> ${f[2]}`).join(" &nbsp; ")}</p>` : ""}
    <div style="margin-top:12px">${list.length ? list.map(tradeRow).join("") : `<p class="mut" style="font-size:14px">No trades on this day.</p>`}</div>
    <div class="row" style="margin-top:12px"><button class="btn sm" data-act="add" data-date="${iso}">+ Add a trade on this day</button></div>
    <h3 style="font-size:15px;margin-top:20px">Day notes</h3>
    <label class="chk" style="margin-top:8px"><input type="checkbox" id="dRules" ${info.rules ? "checked" : ""}> I followed my rules today</label>
    <textarea class="inp" id="dNote" style="margin-top:10px" placeholder="How did the day go? Market mood, mistakes, what to repeat…">${esc(info.note || "")}</textarea>
    <p class="fine" style="margin:6px 0 0">Saved as you type.</p>
  </div>`;
  const saveDay = () => {
    const note = dlg.querySelector("#dNote").value, rules = dlg.querySelector("#dRules").checked;
    if (!note && !rules) delete J.days[iso]; else J.days[iso] = { note, rules };
    save();
  };
  dlg.querySelector("#dNote").addEventListener("input", saveDay);
  dlg.querySelector("#dRules").addEventListener("change", saveDay);
  dlg.onclose = () => { dlg.onclose = null; render(); };
  if (!dlg.open) dlg.showModal();
}
function tradeRow(t) {
  const s = strat(t.strat);
  return `<div class="dtr" data-edit="${esc(t.id)}" role="button" tabindex="0">
    <span class="t">${esc(t.time || "–")}${t.exitTime ? `<br>${esc(t.exitTime)}` : ""}</span>
    <span class="d"><span class="pill ${t.side === "S" ? "S" : "L"}">${t.side === "S" ? "Short" : "Long"}</span> ${esc(t.sym || "")} <small><span class="sdot" style="background:${esc(s.color)}"></span>${esc(s.name)} · ${px(num(t.entry))} → ${px(num(t.exit))}${t.notes ? " · " + esc(t.notes.slice(0, 60)) : ""}</small></span>
    <span class="v ${cls(t.pnl)}">${money(t.pnl)}<small>${rr(t.r)}</small></span>
  </div>`;
}

// ------------------------------------------------------------------ trade form
function openTrade(id, preset = {}) {
  const t0 = id ? J.trades.find(t => t.id === id) : null;
  const last = J.trades[J.trades.length - 1];
  const t = t0 || { date: preset.date || nyToday(), time: "", sym: last?.sym || J.settings.symbol, strat: last?.strat || J.strategies[0]?.id, side: "L", src: "live" };
  const f = (name, label, type = "number", extra = "", cl = "") => `<label class="${cl}">${label}<input class="inp" name="${name}" type="${type}" value="${esc(t[name] ?? "")}" ${type === "number" ? 'step="any" inputmode="decimal"' : ""} ${extra}></label>`;
  dlg.innerHTML = `<form class="dlg" id="tf" method="dialog">
    <div class="row"><h3>${t0 ? "Edit trade" : "Log a trade"}</h3><span class="sp"></span><button class="x" type="button" data-act="close" aria-label="Close">✕</button></div>
    <div class="form">
      ${f("date", "Date", "date", "required", "w2")}
      ${f("time", "Entry time (NY)", "time")}
      ${f("exitTime", "Exit time (NY)", "time")}
      ${f("sym", "Symbol", "text", 'autocapitalize="characters" autocomplete="off"')}
      <label>Strategy<select class="inp" name="strat">${J.strategies.map(s => `<option value="${esc(s.id)}" ${s.id === t.strat ? "selected" : ""}>${esc(s.name)}</option>`).join("")}</select></label>
      <label class="w2">Side<span class="seg" role="group"><button type="button" data-side="L" aria-pressed="${t.side !== "S"}">Long</button><button type="button" data-side="S" aria-pressed="${t.side === "S"}">Short</button></span></label>
      ${f("entry", "Entry")}${f("stop", "Stop")}${f("target", "Target")}${f("exit", "Exit")}
      ${f("qty", "Shares", "number", `placeholder="auto"`)}${f("fees", "Costs $", "number", 'placeholder="0"')}
      ${f("pnl", "P&amp;L $ (optional)", "number", 'placeholder="from prices"')}${f("r", "R (optional)", "number", 'placeholder="from prices"')}
      <label class="w2">Signal seen<select class="inp" name="src">${[["live", "Live"], ["reload", "After a reload"], ["manual", "My own trade"]].map(([v, l]) => `<option value="${v}" ${t.src === v ? "selected" : ""}>${l}</option>`).join("")}</select></label>
      ${f("tags", "Tags (comma separated)", "text", 'placeholder="e.g. A+ setup, late entry"', "w2")}
      <label class="w4">Notes<textarea class="inp" name="notes" placeholder="Why you took it, how you managed it…">${esc(t.notes || "")}</textarea></label>
    </div>
    <div class="calc" id="tcalc"></div>
    <p class="fine" style="margin:8px 0 0">Shares left empty = your position size (${usd(J.settings.size)}) ÷ entry. Times are New York time. P&amp;L and R are worked out from the prices unless you type them.</p>
    <div class="row" style="margin-top:16px">
      ${t0 ? `<button class="btn danger" type="button" data-act="del" data-id="${esc(t0.id)}">Delete</button>` : ""}
      <span class="sp"></span><button class="btn ghost" type="button" data-act="close">Cancel</button><button class="btn" type="submit">${t0 ? "Save" : "Add trade"}</button>
    </div>
  </form>`;
  let side = t.side === "S" ? "S" : "L";
  const form = dlg.querySelector("#tf");
  const read = () => {
    const o = Object.fromEntries(new FormData(form).entries());
    o.side = side; o.sym = (o.sym || "").trim().toUpperCase();
    return o;
  };
  const upd = () => {
    const c = calc(read());
    dlg.querySelector("#tcalc").innerHTML = `<span>P&amp;L <b class="${cls(c.pnl)}">${money(c.pnl)}</b></span><span>R <b class="${cls(c.r)}">${rr(c.r)}</b></span>
      <span>Risk <b>${usd(c.riskUsd, 2)}</b></span><span>Planned reward:risk <b>${ok(c.plannedRR) ? c.plannedRR.toFixed(2) : "–"}</b></span><span>Shares <b>${ok(c.qty) ? +c.qty.toFixed(2) : "–"}</b></span>${ok(c.hold) ? `<span>Held <b>${c.hold} min</b></span>` : ""}`;
  };
  form.addEventListener("input", upd);
  form.addEventListener("click", e => {
    const b = e.target.closest("[data-side]");
    if (!b) return;
    side = b.dataset.side;
    form.querySelectorAll("[data-side]").forEach(x => x.setAttribute("aria-pressed", x === b));
    upd();
  });
  form.addEventListener("submit", e => {
    e.preventDefault();
    const o = read();
    if (!o.date) return;
    const keep = ["date", "time", "exitTime", "sym", "strat", "side", "entry", "stop", "target", "exit", "qty", "fees", "pnl", "r", "src", "tags", "notes"];
    const rec = { id: t0?.id || uid() };
    for (const k of keep) if (o[k] !== "" && o[k] != null) rec[k] = o[k];
    if (t0) J.trades[J.trades.indexOf(t0)] = rec; else J.trades.push(rec);
    save();
    const back = UI.returnDay; UI.returnDay = null;
    if (back) openDay(back); else { dlg.close(); }
    toast(t0 ? "Trade saved" : "Trade added");
  });
  upd();
  dlg.onclose = () => { dlg.onclose = null; UI.returnDay = null; render(); };
  if (!dlg.open) dlg.showModal();
  if (!t0) form.querySelector('[name="entry"]').focus({ preventScroll: true });
}

// ------------------------------------------------------------------ statistics view
function rangeFilter(list) {
  const today = nyToday();
  if (UI.sRange === "month") return list.filter(t => t.date.startsWith(today.slice(0, 7)));
  if (UI.sRange === "30") return list.filter(t => t.date > addDays(today, -30));
  if (UI.sRange === "90") return list.filter(t => t.date > addDays(today, -90));
  if (UI.sRange === "year") return list.filter(t => t.date.startsWith(today.slice(0, 4)));
  return list;
}
function viewStats() {
  let list = rangeFilter(all());
  if (UI.sStrat !== "all") list = list.filter(t => t.strat === UI.sStrat);
  const s = stats(list);
  let h = `<h1 class="pt">Statistics</h1>${demoBar()}
  <div class="row" style="margin:14px 0 18px">
    <span class="seg" role="group" aria-label="Strategy">${[["all", "All strategies"]].concat(J.strategies.map(x => [x.id, x.name])).map(([v, l]) => `<button data-sstrat="${esc(v)}" aria-pressed="${UI.sStrat === v}">${esc(l)}</button>`).join("")}</span>
    <span class="seg" role="group" aria-label="Period">${[["all", "All time"], ["year", "This year"], ["90", "90 days"], ["30", "30 days"], ["month", "This month"]].map(([v, l]) => `<button data-srange="${v}" aria-pressed="${UI.sRange === v}">${l}</button>`).join("")}</span>
  </div>`;
  if (!s.n) { app.innerHTML = h + (J.trades.length ? `<div class="panel empty"><strong>No trades here</strong>Try another strategy or period.</div>` : emptyState()); return; }
  const tile = (l, v, sub = "", c = "") => `<div class="tile panel"><small>${l}</small><b class="${c}">${v}</b><span>${sub}</span></div>`;
  h += `<div class="tiles">
    ${tile("Net P&amp;L", money(s.net), `${s.n} trades · costs ${usd(s.fees, 2)}`, cls(s.net))}
    ${tile("Win rate", pct(s.winRate, 1), `${s.wins} won · ${s.losses} lost${s.be ? ` · ${s.be} flat` : ""}`)}
    ${tile("Profit factor", pf(s.pf), "money won ÷ money lost")}
    ${tile("Expectancy", money(s.exp), `${rr(s.expR)} per trade`, cls(s.exp))}
    ${tile("Total R", rr(s.sumR, 1), `${s.nR} trades with a stop`, cls(s.sumR))}
    ${tile("Average win", money(s.avgWin), rr(s.avgWinR), "up")}
    ${tile("Average loss", money(s.avgLoss), rr(s.avgLossR), "down")}
    ${tile("Win/loss size", ok(s.payoff) ? s.payoff.toFixed(2) : "–", "average win ÷ average loss")}
    ${tile("Max drawdown", s.maxDD ? "−" + usd(s.maxDD) : "$0", ok(s.maxDDpct) && s.maxDD ? `${pct(s.maxDDpct, 1)} of the account at its peak` : "biggest drop from a peak", s.maxDD ? "down" : "")}
    ${tile("Best trade", money(s.best?.pnl), s.best ? `${s.best.date} · ${rr(s.best.r)}` : "", "up")}
    ${tile("Worst trade", money(s.worst?.pnl), s.worst ? `${s.worst.date} · ${rr(s.worst.r)}` : "", "down")}
    ${tile("Streaks", `${s.maxW}W · ${s.maxL}L`, `longest · now ${s.cur > 0 ? s.cur + " win" + (s.cur > 1 ? "s" : "") : s.cur < 0 ? -s.cur + " loss" + (s.cur < -1 ? "es" : "") : "–"}`)}
    ${tile("Green days", `${s.greenDays} / ${s.days}`, `${pct(s.days ? s.greenDays / s.days : NaN)} of trading days`)}
    ${tile("Average day", money(s.avgDay), `best ${money(s.bestDay?.[1].pnl, 0)} · worst ${money(s.worstDay?.[1].pnl, 0)}`, cls(s.avgDay))}
    ${tile("Average hold", ok(s.avgHold) ? Math.round(s.avgHold) + " min" : "–", "entry to exit")}
    ${tile("Account", usd((J.goals.startBalance || 0) + s.net), `started at ${usd(J.goals.startBalance || 0)} · ${pct(J.goals.startBalance ? s.net / J.goals.startBalance : NaN, 1)}`, cls(s.net))}
  </div>`;

  h += `<div class="grid2" style="margin-top:12px"><div class="panel chart"><div class="row"><b style="font-size:14px">Equity curve</b><span class="sp"></span><span class="fine">${usd(J.goals.startBalance || 0)} start</span></div>${equitySvg(list)}</div>
    <div class="panel chart"><div class="row"><b style="font-size:14px">Daily P&amp;L</b><span class="sp"></span><span class="fine">last ${Math.min(40, s.days)} trading days</span></div>${dailySvg(list)}</div></div>`;

  // breakdowns
  const groups = (title, keyFn, order, label) => {
    const m = new Map();
    for (const t of list) { const k = keyFn(t); if (k == null) continue; if (!m.has(k)) m.set(k, []); m.get(k).push(t); }
    const keys = order ? order.filter(k => m.has(k)) : [...m.keys()].sort();
    if (!keys.length) return "";
    const rows = keys.map(k => [k, stats(m.get(k))]);
    const mx = Math.max(1, ...rows.map(r => Math.abs(r[1].net)));
    return `<div class="panel"><div style="padding:14px 16px 0;font-weight:700;font-size:14px">${title}</div><div class="bars">${rows.map(([k, x]) => {
      const w = Math.abs(x.net) / mx * 50;
      return `<div class="br"><span class="lab">${esc(label ? label(k) : k)}</span><span class="track"><i style="${x.net >= 0 ? `left:50%;width:${w}%;background:var(--up)` : `right:50%;width:${w}%;background:var(--down)`}"></i></span><span class="v ${cls(x.net)}">${short$(x.net)}<small>${x.n} · ${pct(x.winRate)} · ${rr(x.sumR, 1)}</small></span></div>`;
    }).join("")}</div></div>`;
  };
  h += `<h2 class="sec">Where the money comes from</h2><div class="grid2">
    ${UI.sStrat === "all" ? groups("By strategy", t => t.strat, J.strategies.map(x => x.id), k => strat(k).name) : ""}
    ${groups("Long or short", t => t.side === "S" ? "Short" : "Long", ["Long", "Short"])}
    ${groups("By hour (New York)", t => ok(toMin(t.time)) ? String(Math.floor(toMin(t.time) / 60)).padStart(2, "0") + ":00" : null)}
    ${groups("By weekday", t => DOWS[dow(t.date)], ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"])}
    ${groups("Signal seen", t => ({ live: "Live", reload: "After reload", manual: "Own trade" })[t.src] || null, ["Live", "After reload", "Own trade"])}
    ${groups("By symbol", t => t.sym || null)}
  </div>`;
  // tags: a trade can carry several
  const tagMap = new Map();
  for (const t of list) for (const tg of String(t.tags || "").split(",").map(x => x.trim()).filter(Boolean)) { if (!tagMap.has(tg)) tagMap.set(tg, []); tagMap.get(tg).push(t); }
  if (tagMap.size) {
    const rows = [...tagMap].map(([k, v]) => [k, stats(v)]).sort((a, b) => b[1].net - a[1].net);
    h += `<h2 class="sec">By tag</h2><div class="panel tbl"><table><thead><tr><th>Tag</th><th class="n">Trades</th><th class="n">Win rate</th><th class="n">R</th><th class="n">P&amp;L</th></tr></thead><tbody>${rows.map(([k, x]) => `<tr><td>${esc(k)}</td><td class="n">${x.n}</td><td class="n">${pct(x.winRate)}</td><td class="n ${cls(x.sumR)}">${rr(x.sumR, 1)}</td><td class="n ${cls(x.net)}">${money(x.net)}</td></tr>`).join("")}</tbody></table></div>`;
  }
  // R distribution
  const rs = list.map(t => t.r).filter(ok);
  if (rs.length) {
    const bins = [[-Infinity, -1.5, "≤ −1.5"], [-1.5, -0.5, "−1"], [-0.5, 0.5, "0"], [0.5, 1.5, "+1"], [1.5, 2.5, "+2"], [2.5, 3.5, "+3"], [3.5, Infinity, "≥ +4"]];
    const cnt = bins.map(([a, b]) => rs.filter(r => r > a && r <= b).length), mx = Math.max(1, ...cnt);
    h += `<h2 class="sec">Results in R</h2><div class="panel chart"><svg viewBox="0 0 700 150" role="img" aria-label="How many trades ended at each R">${bins.map((b, i) => {
      const w = 80, x = 20 + i * 96, hh = cnt[i] / mx * 100, c = i < 2 ? "var(--down)" : i === 2 ? "var(--faint)" : "var(--up)";
      return `<rect x="${x}" y="${115 - hh}" width="${w}" height="${hh}" rx="4" fill="${c}" opacity=".85"/><text x="${x + w / 2}" y="${110 - hh}" text-anchor="middle">${cnt[i] || ""}</text><text x="${x + w / 2}" y="134" text-anchor="middle">${b[2]}</text>`;
    }).join("")}</svg></div>`;
  }
  app.innerHTML = h;
}
function equitySvg(list) {
  const W = 600, H = 190, P = 8, start = J.goals.startBalance || 0;
  const pts = [start]; let eq = start;
  for (const t of list) if (ok(t.pnl)) { eq += t.pnl; pts.push(eq); }
  if (pts.length < 2) return `<p class="fine">Not enough trades yet.</p>`;
  const lo = Math.min(...pts), hi = Math.max(...pts), span = hi - lo || 1;
  const X = i => P + i / (pts.length - 1) * (W - 2 * P), Y = v => P + (1 - (v - lo) / span) * (H - 2 * P - 14);
  const line = pts.map((v, i) => `${i ? "L" : "M"}${X(i).toFixed(1)},${Y(v).toFixed(1)}`).join("");
  const c = eq >= start ? "var(--up)" : "var(--down)";
  return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Account value after each trade">
    <line x1="${P}" x2="${W - P}" y1="${Y(start)}" y2="${Y(start)}" stroke="var(--hair)" stroke-dasharray="3 4"/>
    <path d="${line}L${X(pts.length - 1)},${Y(lo)}L${X(0)},${Y(lo)}Z" fill="${c}" opacity=".09"/>
    <path d="${line}" fill="none" stroke="${c}" stroke-width="2" stroke-linejoin="round"/>
    <text x="${W - P}" y="${H - 2}" text-anchor="end">${usd(eq)}</text><text x="${P}" y="${H - 2}">${pts.length - 1} trades</text></svg>`;
}
function dailySvg(list) {
  const days = Object.entries(byDay(list)).sort((a, b) => a[0].localeCompare(b[0])).slice(-40);
  if (!days.length) return "";
  const W = 600, H = 190, mx = Math.max(1, ...days.map(([, d]) => Math.abs(d.pnl))), mid = 88, bw = (W - 16) / days.length;
  return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Profit or loss of each day">
    <line x1="0" x2="${W}" y1="${mid}" y2="${mid}" stroke="var(--hair)"/>
    ${days.map(([iso, d], i) => { const hh = Math.abs(d.pnl) / mx * 80; return `<rect x="${8 + i * bw + bw * .15}" y="${d.pnl >= 0 ? mid - hh : mid}" width="${bw * .7}" height="${Math.max(1, hh)}" rx="2" fill="${d.pnl >= 0 ? "var(--up)" : "var(--down)"}"><title>${iso}: ${money(d.pnl)}</title></rect>`; }).join("")}
    <text x="8" y="${H - 2}">${days[0][0]}</text><text x="${W - 8}" y="${H - 2}" text-anchor="end">${days[days.length - 1][0]}</text></svg>`;
}

// ------------------------------------------------------------------ trades view
function viewTrades() {
  let list = all().reverse();
  const months = [...new Set(list.map(t => t.date.slice(0, 7)))];
  if (UI.tStrat !== "all") list = list.filter(t => t.strat === UI.tStrat);
  if (UI.tMonth !== "all") list = list.filter(t => t.date.startsWith(UI.tMonth));
  const q = UI.tFind.trim().toLowerCase();
  if (q) list = list.filter(t => [t.sym, t.notes, t.tags, strat(t.strat).name, t.date].join(" ").toLowerCase().includes(q));
  const s = stats(list);
  let h = `<h1 class="pt">Trades</h1>${demoBar()}
  <div class="row" style="margin:14px 0">
    <select class="inp" id="tStrat" aria-label="Strategy"><option value="all">All strategies</option>${J.strategies.map(x => `<option value="${esc(x.id)}" ${UI.tStrat === x.id ? "selected" : ""}>${esc(x.name)}</option>`).join("")}</select>
    <select class="inp" id="tMonth" aria-label="Month"><option value="all">All months</option>${months.map(m => `<option value="${m}" ${UI.tMonth === m ? "selected" : ""}>${monthName(m)}</option>`).join("")}</select>
    <input class="inp" id="tFind" type="search" placeholder="Search notes, tags…" value="${esc(UI.tFind)}" style="width:180px">
    <span class="sp"></span>
    <button class="btn sm" data-act="add">+ Log a trade</button>
  </div>
  <p class="mut" style="font-size:14px;margin:0 0 10px">${s.n} trade${s.n === 1 ? "" : "s"} · <span class="${cls(s.net)}">${money(s.net)}</span> · <span class="${cls(s.sumR)}">${rr(s.sumR, 1)}</span> · win rate ${pct(s.winRate)}</p>`;
  if (!list.length) h += J.trades.length ? `<div class="panel empty"><strong>No trades match</strong>Change the filters above.</div>` : emptyState();
  else h += `<div class="panel tbl"><table><thead><tr><th>Date</th><th>Time</th><th>Strategy</th><th>Side</th><th class="n">Entry</th><th class="n">Stop</th><th class="n">Exit</th><th class="n">R</th><th class="n">P&amp;L</th><th>Seen</th><th>Notes</th></tr></thead><tbody>
    ${list.map(t => { const st = strat(t.strat); return `<tr class="click" data-edit="${esc(t.id)}"><td>${t.date}</td><td>${esc(t.time || "")}</td><td><span class="sdot" style="background:${esc(st.color)}"></span>${esc(st.name)}</td>
      <td><span class="pill ${t.side === "S" ? "S" : "L"}">${t.side === "S" ? "Short" : "Long"}</span> ${esc(t.sym || "")}</td><td class="n">${px(num(t.entry))}</td><td class="n">${px(num(t.stop))}</td><td class="n">${px(num(t.exit))}</td>
      <td class="n ${cls(t.r)}">${rr(t.r)}</td><td class="n ${cls(t.pnl)}">${money(t.pnl)}</td><td class="faint">${({ live: "Live", reload: "Reload", manual: "Own" })[t.src] || ""}</td>
      <td class="note">${String(t.tags || "").split(",").filter(x => x.trim()).map(x => `<span class="tag">${esc(x.trim())}</span>`).join("")}${esc((t.notes || "").slice(0, 80))}</td></tr>`; }).join("")}
  </tbody></table></div>`;
  h += `<h2 class="sec">Import and back up</h2>
  <div class="panel" style="padding:16px"><div class="row">
    <button class="btn sm ghost" data-act="csvout">Download as CSV</button>
    <label class="btn sm ghost" style="cursor:pointer">Import a CSV<input type="file" accept=".csv,text/csv" id="csvin" hidden></label>
    <button class="btn sm ghost" data-act="jsonout">Download a full backup</button>
    <label class="btn sm ghost" style="cursor:pointer">Restore a backup<input type="file" accept=".json,application/json" id="jsonin" hidden></label>
  </div><p class="fine" style="margin:10px 0 0">The CSV uses these columns (the same as the download): ${CSV_COLS.join(", ")}. Side is Long or Short; strategy is its name or letter. When you're logged in, the journal is saved to your account and shows up on every device.</p></div>`;
  app.innerHTML = h;
  const f = app.querySelector("#tFind");
  f.addEventListener("input", () => { UI.tFind = f.value; const pos = f.selectionStart; viewTrades(); const g = app.querySelector("#tFind"); g.focus(); g.setSelectionRange(pos, pos); });
  app.querySelector("#tStrat").addEventListener("change", e => { UI.tStrat = e.target.value; viewTrades(); });
  app.querySelector("#tMonth").addEventListener("change", e => { UI.tMonth = e.target.value; viewTrades(); });
  app.querySelector("#csvin").addEventListener("change", e => importCsv(e.target.files[0]));
  app.querySelector("#jsonin").addEventListener("change", e => importJson(e.target.files[0]));
}
const CSV_COLS = ["date", "time", "exitTime", "symbol", "strategy", "side", "entry", "stop", "target", "exit", "shares", "costs", "pnl", "r", "seen", "tags", "notes"];
function download(name, text, type) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([text], { type }));
  a.download = name; document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}
const csvCell = v => { const s = String(v ?? ""); return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s; };
function exportCsv() {
  const rows = all().map(t => [t.date, t.time, t.exitTime, t.sym, strat(t.strat).name, t.side === "S" ? "Short" : "Long", t.entry, t.stop, t.target, t.exit, t.qty ? +t.qty.toFixed(4) : "", t.fees || "", ok(t.pnl) ? t.pnl.toFixed(2) : "", ok(t.r) ? t.r.toFixed(2) : "", t.src, t.tags, t.notes]);
  download(`trading-journal-${nyToday()}.csv`, [CSV_COLS, ...rows].map(r => r.map(csvCell).join(",")).join("\n"), "text/csv");
}
function parseCsv(text) {
  const rows = []; let row = [], cell = "", q = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (q) { if (c === '"') { if (text[i + 1] === '"') { cell += '"'; i++; } else q = false; } else cell += c; }
    else if (c === '"') q = true;
    else if (c === "," || c === ";") { row.push(cell); cell = ""; }
    else if (c === "\n" || c === "\r") { if (c === "\r" && text[i + 1] === "\n") i++; row.push(cell); rows.push(row); row = []; cell = ""; }
    else cell += c;
  }
  if (cell || row.length) { row.push(cell); rows.push(row); }
  return rows.filter(r => r.some(x => x.trim()));
}
async function importCsv(file) {
  if (!file) return;
  const rows = parseCsv(await file.text());
  if (rows.length < 2) return toast("That file has no trades");
  const head = rows[0].map(h => h.trim().toLowerCase().replace(/[^a-z]/g, ""));
  const col = (...names) => head.findIndex(h => names.includes(h));
  const ix = { date: col("date", "day"), time: col("time", "entrytime"), exitTime: col("exittime"), sym: col("symbol", "sym", "ticker"), strat: col("strategy", "strat", "setup"),
    side: col("side", "direction"), entry: col("entry", "entryprice"), stop: col("stop", "stoploss", "sl"), target: col("target", "takeprofit", "tp"), exit: col("exit", "exitprice"),
    qty: col("shares", "qty", "quantity", "size"), fees: col("costs", "fees", "commission"), pnl: col("pnl", "profit", "result", "netpnl"), r: col("r", "rmultiple"), src: col("seen", "source"), tags: col("tags", "tag"), notes: col("notes", "note", "comment") };
  if (ix.date < 0) return toast("The CSV needs a “date” column");
  let n = 0;
  for (const r of rows.slice(1)) {
    const g = k => (ix[k] >= 0 ? (r[ix[k]] || "").trim() : "");
    let date = g("date");
    const m = /^(\d{1,2})[/.](\d{1,2})[/.](\d{4})/.exec(date);       // 18/12/2026 (day first, as in Italy)
    if (m) date = `${m[3]}-${m[2].padStart(2, "0")}-${m[1].padStart(2, "0")}`;
    date = date.slice(0, 10);
    if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) continue;
    const sn = g("strat").toLowerCase();
    let st = sn ? J.strategies.find(s => s.id.toLowerCase() === sn || s.name.toLowerCase() === sn) : J.strategies[0];
    if (!st) { st = { id: uid().slice(-4).toUpperCase(), name: g("strat"), color: "#22D3EE" }; J.strategies.splice(J.strategies.length - 1, 0, st); }
    const sid = st.id;
    const rec = { id: uid(), date, time: g("time").slice(0, 5), exitTime: g("exitTime").slice(0, 5), sym: g("sym").toUpperCase() || J.settings.symbol, strat: sid,
      side: /^(s|short|sell)/i.test(g("side")) ? "S" : "L", entry: g("entry"), stop: g("stop"), target: g("target"), exit: g("exit"), qty: g("qty"), fees: g("fees"),
      pnl: g("pnl"), r: g("r").replace(/r$/i, ""), src: /reload/i.test(g("src")) ? "reload" : /own|manual/i.test(g("src")) ? "manual" : "live", tags: g("tags"), notes: g("notes") };
    for (const k of Object.keys(rec)) if (rec[k] === "") delete rec[k];
    J.trades.push(rec); n++;
  }
  save(); render(); toast(`${n} trade${n === 1 ? "" : "s"} imported`);
}
async function importJson(file) {
  if (!file) return;
  try {
    const j = JSON.parse(await file.text());
    if (!j || !Array.isArray(j.trades)) throw new Error("no trades");
    if (!confirm(`Replace this journal with the backup (${j.trades.length} trades)?`)) return;
    localStorage.setItem(KEY, JSON.stringify(j)); J = load(); render(); toast("Backup restored");
  } catch { toast("That isn't a journal backup"); }
}

// ------------------------------------------------------------------ goals view
function viewGoals() {
  const today = nyToday(), ym = today.slice(0, 7), g = goalsFor(ym), list = all();
  const dd = byDay(list), td = dd[today];
  const wk = monday(today), wl = list.filter(t => t.date >= wk && t.date <= addDays(wk, 6)), ws = stats(wl);
  const ml = list.filter(t => t.date.startsWith(ym)), ms = stats(ml);
  const card = (title, val, target, sub) => {
    const p = target > 0 ? val / target : NaN;
    return `<div class="panel gcard"><small>${title}</small><div class="big ${cls(val)}">${money(val, 0)}</div><div class="sub">${target > 0 ? `${val >= target ? "Target reached 🎯" : `${usd(target - val)} to the ${usd(target)} target`}` : "No target set"}${sub ? " · " + sub : ""}</div>
      ${target > 0 ? `<div class="prog ${val < 0 ? "neg" : p >= 1 ? "done" : ""}"><i style="width:${val < 0 ? 100 : Math.min(100, p * 100)}%"></i></div>` : ""}</div>`;
  };
  // discipline over all days with trades
  const dayList = Object.entries(dd);
  const hit = dayList.filter(([k, d]) => { const x = goalsFor(k.slice(0, 7)); return x.dayTarget > 0 && d.pnl >= x.dayTarget; }).length;
  const brk = dayList.filter(([k, d]) => { const x = goalsFor(k.slice(0, 7)); return x.dayMaxLoss > 0 && d.pnl <= -x.dayMaxLoss; }).length;
  const ovr = dayList.filter(([k, d]) => { const x = goalsFor(k.slice(0, 7)); return x.maxTrades > 0 && d.n > x.maxTrades; }).length;
  const ruleDays = Object.values(J.days).filter(x => x.rules).length;
  let streak = 0;
  for (const [k, d] of dayList.sort((a, b) => b[0].localeCompare(a[0]))) { const x = goalsFor(k.slice(0, 7)); if ((x.dayMaxLoss > 0 && d.pnl <= -x.dayMaxLoss) || (x.maxTrades > 0 && d.n > x.maxTrades)) break; streak++; }

  const over = J.monthGoals[ym] || {};
  const inp = (k, label, help, src, pre = "$") => `<label>${label}<input class="inp" data-goal="${k}" type="number" step="any" inputmode="decimal" value="${esc(src[k] ?? "")}" placeholder="${src === over ? esc(J.goals[k] ?? "") : ""}"><span class="h">${help}</span></label>`;
  app.innerHTML = `<h1 class="pt">Goals</h1><p class="lede">Targets show on the calendar: 🎯 when a day reaches the daily target, MAX when it hits the daily max loss.</p>
  <div class="gcards">
    ${card("Today", td?.pnl || 0, g.dayTarget, `${td?.n || 0}${g.maxTrades ? "/" + g.maxTrades : ""} trades${g.dayMaxLoss > 0 && td && td.pnl <= -g.dayMaxLoss ? ` · <b class="down">max loss reached, stop for today</b>` : ""}`)}
    ${card("This week", ws.net, g.weekTarget, `${ws.n} trades · ${pct(ws.winRate)} won`)}
    ${card(MONTHS[+ym.slice(5) - 1], ms.net, g.monthTarget, `${ms.n} trades · ${pct(ms.winRate)} won${g.winRate ? ` (goal ${g.winRate}%)` : ""}`)}
    <div class="panel gcard"><small>Discipline</small><div class="big">${streak} day${streak === 1 ? "" : "s"}</div><div class="sub">in a row inside your max loss and trade limit</div>
      <div class="sub" style="margin-top:8px">🎯 ${hit} target day${hit === 1 ? "" : "s"} · MAX ${brk} · over the limit ${ovr} · rules followed ${ruleDays}</div></div>
  </div>
  <h2 class="sec">Your targets</h2>
  <div class="panel"><div class="gform" data-scope="all">
    ${inp("startBalance", "Starting balance", "Your account when you started", J.goals)}
    ${inp("dayTarget", "Daily profit target", "A green flag on the calendar", J.goals)}
    ${inp("dayMaxLoss", "Daily max loss", "Stop trading for the day here", J.goals)}
    ${inp("weekTarget", "Weekly target", "Shown in the Week column", J.goals)}
    ${inp("monthTarget", "Monthly target", "The bar at the top of the month", J.goals)}
    ${inp("maxTrades", "Max trades a day", "Warns when you go over", J.goals)}
    ${inp("winRate", "Win rate goal (%)", "Compared with your real win rate", J.goals)}
  </div></div>
  <h2 class="sec">Only for ${monthName(ym)}</h2>
  <div class="panel"><div class="gform" data-scope="${ym}">
    ${inp("dayTarget", "Daily profit target", "Empty = use the usual one", over)}
    ${inp("dayMaxLoss", "Daily max loss", "Empty = use the usual one", over)}
    ${inp("weekTarget", "Weekly target", "Empty = use the usual one", over)}
    ${inp("monthTarget", "Monthly target", "Empty = use the usual one", over)}
    ${inp("maxTrades", "Max trades a day", "Empty = use the usual one", over)}
  </div><p class="fine" style="padding:0 16px 14px;margin:0">Use the calendar's “Goals for …” button to set targets for another month.</p></div>
  <h2 class="sec">Strategies and position size</h2>
  <div class="panel" style="padding:16px">
    ${J.strategies.map((s, i) => `<div class="strat-row"><input class="inp" data-sid="${i}" data-f="id" value="${esc(s.id)}" aria-label="Short name" maxlength="4"><input class="inp" data-sid="${i}" data-f="name" value="${esc(s.name)}" aria-label="Strategy name"><input type="color" data-sid="${i}" data-f="color" value="${esc(s.color)}" aria-label="Colour"><button class="btn sm ghost" data-act="sdel" data-i="${i}" ${J.trades.some(t => t.strat === s.id) || J.strategies.length < 2 ? "disabled title='It has trades'" : ""}>Remove</button></div>`).join("")}
    <div class="row" style="margin-top:6px"><button class="btn sm ghost" data-act="sadd">+ Add a strategy</button></div>
    <div class="gform" style="padding:16px 0 0">
      <label>Position size ($)<input class="inp" data-set="size" type="number" step="any" value="${esc(J.settings.size)}"><span class="h">Used for shares when you leave them empty ($2,000 at 5x = $10,000)</span></label>
      <label>Usual symbol<input class="inp" data-set="symbol" type="text" value="${esc(J.settings.symbol)}"><span class="h">Filled in on new trades</span></label>
    </div>
  </div>`;
  app.querySelectorAll("[data-goal]").forEach(el => el.addEventListener("change", () => {
    const scope = el.closest("[data-scope]").dataset.scope, k = el.dataset.goal, v = num(el.value);
    if (scope === "all") J.goals[k] = ok(v) ? v : 0;
    else { const o = J.monthGoals[scope] ||= {}; if (ok(v)) o[k] = v; else delete o[k]; if (!Object.keys(o).length) delete J.monthGoals[scope]; }
    save(); viewGoals(); toast("Goal saved");
  }));
  app.querySelectorAll("[data-sid]").forEach(el => el.addEventListener("change", () => {
    const s = J.strategies[+el.dataset.sid], f = el.dataset.f, v = el.value.trim();
    if (!v) return viewGoals();
    if (f === "id") { if (J.strategies.some(x => x !== s && x.id === v)) { toast("That short name is taken"); return viewGoals(); } J.trades.forEach(t => { if (t.strat === s.id) t.strat = v; }); }
    s[f] = v; save(); toast("Saved");
  }));
  app.querySelectorAll("[data-set]").forEach(el => el.addEventListener("change", () => {
    const k = el.dataset.set; J.settings[k] = k === "size" ? (num(el.value) || 0) : el.value.trim().toUpperCase(); save(); toast("Saved");
  }));
}
function openMonthGoals(ym) {
  const o = J.monthGoals[ym] || {};
  const inp = (k, l) => `<label>${l}<input class="inp" name="${k}" type="number" step="any" inputmode="decimal" value="${esc(o[k] ?? "")}" placeholder="${esc(J.goals[k] ?? "")}"></label>`;
  dlg.innerHTML = `<form class="dlg" id="mg"><div class="row"><h3>Goals for ${monthName(ym)}</h3><span class="sp"></span><button class="x" type="button" data-act="close" aria-label="Close">✕</button></div>
    <p class="fine" style="margin:6px 0 0">Leave a box empty to use your usual target (shown in grey).</p>
    <div class="form">${inp("monthTarget", "Monthly target $")}${inp("weekTarget", "Weekly target $")}${inp("dayTarget", "Daily target $")}${inp("dayMaxLoss", "Daily max loss $")}${inp("maxTrades", "Max trades a day")}${inp("winRate", "Win rate goal %")}</div>
    <div class="row" style="margin-top:16px"><span class="sp"></span><button class="btn ghost" type="button" data-act="close">Cancel</button><button class="btn" type="submit">Save</button></div></form>`;
  dlg.querySelector("#mg").addEventListener("submit", e => {
    e.preventDefault();
    const n = {};
    for (const [k, v] of new FormData(e.target).entries()) if (ok(num(v))) n[k] = num(v);
    if (Object.keys(n).length) J.monthGoals[ym] = n; else delete J.monthGoals[ym];
    save(); dlg.close(); toast("Goals saved");
  });
  dlg.onclose = () => { dlg.onclose = null; render(); };
  dlg.showModal();
}

// ------------------------------------------------------------------ news
// The same hourly feed as the site's News page (docs/data/news.json), plus the economic calendar.
const HOT = /\b(SNDK|SanDisk|Western Digital|WDC|Micron|MU|NAND|flash memory|memory chip|DRAM|HBM|Kioxia|Samsung|SK Hynix|Seagate|semiconductor|chip(maker|s)?)\b/i;
const WATCH = new Set(["SNDK", "WDC", "MU", "STX", "NVDA", "AMD", "AVGO", "TSM", "INTC", "QCOM", "AMAT", "LRCX", "KLAC", "MRVL", "ASML"]);
let NEWS = null, CAL = null, newsT = 0;
async function loadNews(force) {
  if (!force && NEWS && Date.now() - newsT < 5 * 60e3) return;
  newsT = Date.now();
  const get = u => fetch(u + "?t=" + Math.floor(Date.now() / 60e3), { cache: "no-store" }).then(r => r.ok ? r.json() : null).catch(() => null);
  [NEWS, CAL] = await Promise.all([get("data/news.json"), get("data/calendar.json")]);
}
const ago = iso => { const m = (Date.now() - Date.parse(iso)) / 60e3; return !ok(m) ? "" : m < 1 ? "just now" : m < 60 ? Math.round(m) + " min ago" : m < 1440 ? Math.round(m / 60) + " h ago" : Math.round(m / 1440) + " d ago"; };
const romeTime = iso => new Intl.DateTimeFormat("en-GB", { timeZone: "Europe/Rome", hour: "2-digit", minute: "2-digit" }).format(new Date(iso));
const romeDay = iso => new Intl.DateTimeFormat("en-GB", { timeZone: "Europe/Rome", weekday: "long", day: "numeric", month: "long" }).format(new Date(iso));
async function viewNews() {
  if (!NEWS) app.innerHTML = `<h1 class="pt">News</h1><p class="empty">Loading the headlines…</p>`;
  await loadNews();
  if (tab() !== "news") return;
  const items = (NEWS?.items || []).map(n => ({ ...n, hot: HOT.test(n.title + " " + (n.summary || "")) || (n.tickers || []).some(t => WATCH.has(t)) }));
  const sources = [...new Set(items.map(n => n.source))].sort();
  const q = UI.nFind.trim().toLowerCase();
  let list = items;
  if (UI.nFilter === "hot") list = list.filter(n => n.hot);
  else if (UI.nFilter !== "all") list = list.filter(n => n.source === UI.nFilter);
  if (q) list = list.filter(n => (n.title + " " + (n.summary || "") + " " + (n.tickers || []).join(" ")).toLowerCase().includes(q));
  const hotN = items.filter(n => n.hot).length;

  let h = `<h1 class="pt">News</h1><p class="lede">${NEWS ? `Headlines from trusted outlets, updated ${esc(ago(NEWS.generated_at))}. Times are Italian time.` : "The news feed couldn't be loaded. Try again in a minute."}</p>
  <div class="newscols"><div>
  <div class="newsbar">
    <span class="seg" role="group" aria-label="Filter"><button data-nf="all" aria-pressed="${UI.nFilter === "all"}">All</button><button data-nf="hot" aria-pressed="${UI.nFilter === "hot"}">SNDK &amp; chips (${hotN})</button></span>
    <select class="inp" id="nSrc" aria-label="Source"><option value="">Every source</option>${sources.map(s => `<option ${UI.nFilter === s ? "selected" : ""}>${esc(s)}</option>`).join("")}</select>
    <input class="inp" id="nFind" type="search" placeholder="Search headlines" value="${esc(UI.nFind)}" style="width:180px">
    <button class="btn sm ghost" data-act="nreload">Refresh</button>
  </div>`;
  if (!list.length) h += `<div class="panel empty"><strong>No headlines</strong>${items.length ? "Nothing matches. Try another filter." : "News appears after the hourly update runs."}</div>`;
  let lastDay = "";
  for (const n of list) {
    const d = n.time ? romeDay(n.time) : "";
    if (d !== lastDay) { h += `<div class="newsday">${esc(d)}</div>`; lastDay = d; }
    const link = /^https:\/\//.test(n.link || "") ? n.link : "#";
    h += `<a class="news${n.hot ? " hot" : ""}" href="${esc(link)}" target="_blank" rel="noopener noreferrer"><div class="src"><b>${esc(n.source)}</b> · ${n.time ? esc(romeTime(n.time)) : ""} · ${esc(ago(n.time))}</div>
      <h3>${esc(n.title)}</h3>${n.summary ? `<p>${esc(n.summary)}</p>` : ""}${(n.tickers || []).length ? `<div style="margin-top:5px">${n.tickers.map(t => `<span class="tk">${esc(t)}</span>`).join("")}</div>` : ""}</a>`;
  }
  h += `<p class="fine" style="margin-top:16px">Headlines and short summaries from each publisher's public feed; tap a story to read it on their site.</p></div>`;
  h += `<aside>${eventsBox()}</aside></div>`;
  app.innerHTML = h;
  const f = app.querySelector("#nFind");
  f.addEventListener("input", () => { UI.nFind = f.value; const p = f.selectionStart; viewNews().then(() => { const g = app.querySelector("#nFind"); g?.focus(); g?.setSelectionRange(p, p); }); });
  app.querySelector("#nSrc").addEventListener("change", e => { UI.nFilter = e.target.value || "all"; viewNews(); });
}
function eventsBox() {
  if (!CAL) return "";
  const today = nyToday(), end = addDays(today, 7);
  const eco = (CAL.economy || []).filter(e => e.date >= today && e.date <= end).slice(0, 14);
  const earn = (CAL.earnings || []).filter(e => e.date >= today && e.date <= addDays(today, 45) && (WATCH.has(e.ticker) || e.sp100)).slice(0, 12);
  const fmt = v => v == null ? "–" : v;
  let h = `<div class="panel"><div class="evh"><span>Economy, next 7 days</span><span class="faint" style="font-weight:500">NY · Italy</span></div>`;
  h += eco.length ? eco.map(e => `<div class="ev${/Fed|CPI|Payroll|PCE|GDP/i.test(e.kind || e.name) ? " big" : ""}"><div class="when">${esc(dayName(e.date).slice(0, -5))}${e.time ? ` · ${esc(e.time)} NY${e.utc ? ` · ${esc(romeTime(e.utc))} Italy` : ""}` : ""}</div>
    <b>${esc(e.kind || e.name)}</b>${e.period ? ` <span class="faint">(${esc(e.period)})</span>` : ""}<div class="vals">${e.actual != null ? `Actual ${esc(fmt(e.actual))} · ` : ""}${e.estimate != null ? `Expected ${esc(fmt(e.estimate))} · ` : ""}Last ${esc(fmt(e.last))}</div></div>`).join("")
    : `<div class="ev faint">No big releases in the next 7 days.</div>`;
  h += `</div><div class="panel" style="margin-top:12px"><div class="evh"><span>Earnings to watch</span><span class="faint" style="font-weight:500">chips + S&amp;P 100</span></div>`;
  h += earn.length ? earn.map(e => `<div class="ev${WATCH.has(e.ticker) ? " watch" : ""}"><div class="when">${esc(dayName(e.date).slice(0, -5))} · ${e.time === "bmo" ? "before the open" : e.time === "amc" ? "after the close" : "time not set"}</div><b>${esc(e.ticker)}</b> <span class="mut">${esc(e.name)}</span>${e.eps_est != null ? `<div class="vals">EPS expected ${esc(e.eps_est)}</div>` : ""}</div>`).join("")
    : `<div class="ev faint">None in the next weeks.</div>`;
  return h + `</div>`;
}

// ------------------------------------------------------------------ example trades
// Clearly marked, removable with one tap. Prices around SNDK's recent range; seeded so they're always the same.
function addDemo() {
  let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const today = nyToday(); let d = addDays(today, -62);
  while (d < today) {
    if (dow(d) > 0 && dow(d) < 6 && rnd() > .12) {
      const n = 1 + Math.floor(rnd() * 4);
      for (let i = 0; i < n; i++) {
        const isA = i === 0 && rnd() > .3, side = rnd() > .5 ? "L" : "S", entry = +(80 + rnd() * 18).toFixed(2), risk = +(.3 + rnd() * .5).toFixed(2);
        const res = rnd() < (isA ? .5 : .4) ? (isA ? .5 + rnd() * 2.6 : 1 + rnd() * 2.5) : (rnd() < .2 ? 0 : -1);
        const dir = side === "L" ? 1 : -1, stop = +(entry - dir * risk).toFixed(2), exit = +(entry + dir * risk * res).toFixed(2), target = +(entry + dir * risk * 2.2).toFixed(2);
        const mins = isA ? 575 + Math.floor(rnd() * 75) : 660 + Math.floor(rnd() * 270);
        const hh = m => String(Math.floor(m / 60)).padStart(2, "0") + ":" + String(m % 60).padStart(2, "0");
        J.trades.push({ id: uid(), demo: true, date: d, time: hh(mins), exitTime: hh(mins + 4 + Math.floor(rnd() * 40)), sym: "SNDK", strat: isA ? "A" : "B", side, entry: String(entry), stop: String(stop), target: isA ? "" : String(target), exit: String(exit), fees: "2", src: rnd() > .15 ? "live" : "reload", tags: rnd() > .8 ? "late entry" : rnd() > .85 ? "A+ setup" : "" });
      }
    }
    d = addDays(d, 1);
  }
  J.trades.forEach(t => { if (!t.tags) delete t.tags; if (!t.target) delete t.target; });
  save(); render(); toast("Example trades added");
}

// ------------------------------------------------------------------ events
document.addEventListener("click", e => {
  const a = e.target.closest("[data-act]");
  const dayB = e.target.closest("[data-day]");
  const ed = e.target.closest("[data-edit]");
  if (a) {
    const act = a.dataset.act;
    if (act === "close") { dlg.close(); return; }
    if (act === "add") { UI.returnDay = dlg.open && a.dataset.date ? a.dataset.date : null; openTrade(null, { date: a.dataset.date }); return; }
    if (act === "del") { if (confirm("Delete this trade?")) { J.trades = J.trades.filter(t => t.id !== a.dataset.id); save(); const back = UI.returnDay; UI.returnDay = null; if (back) openDay(back); else dlg.close(); toast("Trade deleted"); } return; }
    if (act === "mprev") { UI.month = shiftMonth(UI.month, -1); render(); return; }
    if (act === "mnext") { UI.month = shiftMonth(UI.month, 1); render(); return; }
    if (act === "mtoday") { UI.month = nyToday().slice(0, 7); render(); return; }
    if (act === "mgoals") { openMonthGoals(UI.month); return; }
    if (act === "demo") { addDemo(); return; }
    if (act === "cleardemo") { J.trades = J.trades.filter(t => !t.demo); save(); render(); toast("Examples removed"); return; }
    if (act === "csvout") { exportCsv(); return; }
    if (act === "jsonout") { download(`trading-journal-backup-${nyToday()}.json`, JSON.stringify(J, null, 1), "application/json"); return; }
    if (act === "nreload") { loadNews(true).then(viewNews); return; }
    if (act === "sadd") { const used = new Set(J.strategies.map(s => s.id)); let id = "C"; while (used.has(id)) id = String.fromCharCode(id.charCodeAt(0) + 1); J.strategies.push({ id, name: "New strategy", color: "#22D3EE" }); save(); viewGoals(); return; }
    if (act === "sdel") { J.strategies.splice(+a.dataset.i, 1); save(); viewGoals(); return; }
  }
  if (dayB) { openDay(dayB.dataset.day); return; }
  if (ed) { UI.returnDay = dlg.open ? (J.trades.find(t => t.id === ed.dataset.edit)?.date || null) : null; openTrade(ed.dataset.edit); return; }
  const ss = e.target.closest("[data-sstrat]"); if (ss) { UI.sStrat = ss.dataset.sstrat; viewStats(); return; }
  const sr = e.target.closest("[data-srange]"); if (sr) { UI.sRange = sr.dataset.srange; viewStats(); return; }
  const nf = e.target.closest("[data-nf]"); if (nf) { UI.nFilter = nf.dataset.nf; viewNews(); return; }
});
document.addEventListener("keydown", e => { if (e.key === "Enter" && e.target.matches?.(".dtr")) e.target.click(); });
document.getElementById("fab").addEventListener("click", () => { UI.returnDay = null; openTrade(null); });

render();
