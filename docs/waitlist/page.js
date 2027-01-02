(() => {
  const $ = id => document.getElementById(id);

  // ---------------------------------------------------------------- waiting list form
  const C = window.WAITLIST || {}, form = $("form"), msg = $("msg");
  const say = (t, bad) => { msg.textContent = t; msg.className = bad ? "bad" : ""; };
  if (!C.OWNER || !C.CONTACT) {
    for (const el of form.querySelectorAll("input,button")) el.disabled = true;
    say("The waiting list opens soon.");
  }
  form.addEventListener("submit", async e => {
    e.preventDefault();
    const email = $("email").value.trim();
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]{2,}$/.test(email)) { say("Enter a full email address, like name@example.com.", true); $("email").focus(); return; }
    if (!$("consent").checked) { say("Tick the box so we’re allowed to email you.", true); $("consent").focus(); return; }
    $("go").disabled = true; say("Adding you…");
    try {
      if (!$("website").value) {      // hidden field: only bots fill it in
        const r = await fetch(C.URL + "/rest/v1/rpc/join_waitlist", {
          method: "POST", headers: { apikey: C.KEY, "Content-Type": "application/json" },
          body: JSON.stringify({ p_email: email, p_consent: true }),
        });
        if (!r.ok) throw new Error((await r.json().catch(() => ({}))).message || r.status);
      }
      const d = document.createElement("div");
      d.className = "done"; d.tabIndex = -1; d.setAttribute("role", "status");
      d.textContent = "You’re on the list. We’ll email you when Trade Journal launches.";
      form.replaceWith(d); d.focus();
    } catch (err) {
      $("go").disabled = false;
      say(err.message === "invalid_email" ? "That address doesn’t look right. Check it and try again."
        : "That didn’t go through, so you’re not on the list yet. Try again in a few minutes.", true);
    }
  });

  // ---------------------------------------------------------------- example replay (invented prices)
  const ENTRY = 100, IN = 12, START = 16 * 60;
  const TRADES = [
    { out: 38, exit: 102.4, stops: [[12, 99], [20, 100], [26, 101.2], [32, 102.4]],
      path: [[0, 100.7], [7, 99.5], [12, 100], [17, 101.3], [20, 101], [26, 102.6], [29, 102.3], [35, 103.6], [38, 102.4], [44, 101.7], [50, 102]] },
    { out: 27, exit: 99, stops: [[12, 99]],
      path: [[0, 99.2], [8, 100.3], [12, 100], [16, 100.7], [21, 99.7], [24, 99.9], [27, 99], [33, 98.2], [50, 98.6]] },
  ];
  const N = 51, stopAt = (t, i) => t.stops.filter(s => s[0] <= i).pop()?.[1];
  for (const t of TRADES) {
    let seed = 7;
    const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
    const at = i => { const k = t.path.findIndex(p => p[0] >= i), b = t.path[k], a = t.path[Math.max(0, k - 1)]; return b[0] === a[0] ? b[1] : a[1] + (b[1] - a[1]) * (i - a[0]) / (b[0] - a[0]); };
    let prev = at(0);
    t.bars = Array.from({ length: N }, (_, i) => {
      let c = at(i) + (i === IN || i === t.out ? 0 : (rnd() - .5) * .34), o = prev;
      const floor = i > IN && i < t.out ? stopAt(t, i) + .04 : i === t.out ? t.exit : -Infinity;
      o = Math.max(o, floor); c = Math.max(c, floor);
      const h = Math.max(o, c) + rnd() * .2, l = Math.max(Math.min(o, c) - rnd() * .2, floor);
      prev = c;
      return { o, h, l, c };
    });
  }

  const svg = $("chart"), scrub = $("scrub"), play = $("play"), still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  let trade = TRADES[0], n = N, timer = null;
  scrub.max = N;
  const clock = i => { const m = START + i; return `${Math.floor(m / 60)}:${String(m % 60).padStart(2, "0")}`; };
  const signed = (v, d) => (v < 0 ? "−" : "+") + Math.abs(v).toFixed(d);

  function draw() {
    const W = svg.clientWidth, H = svg.clientHeight, R = 52, lo = 97.7, hi = 104.2;
    if (!W) return;
    const step = (W - R) / N, x = i => (i + .5) * step, y = p => 8 + (hi - p) / (hi - lo) * (H - 28);
    const last = n - 1, f = v => v.toFixed(1), out = [];
    const txt = (px, py, t, col, a = "start") => out.push(`<text x="${f(px)}" y="${f(py)}" fill="${col}" font-size="13" text-anchor="${a}">${t}</text>`);
    for (let p = 98; p <= 104; p += 2) {
      out.push(`<line x1="0" x2="${W - R}" y1="${f(y(p))}" y2="${f(y(p))}" stroke="var(--line)"/>`);
      txt(W, y(p) + 4, p.toFixed(2), "var(--muted)", "end");
    }
    for (const i of [0, 20, 40]) txt(x(i) - step / 2, H - 3, clock(i), "var(--muted)");
    trade.bars.slice(0, n).forEach((b, i) => {
      const col = b.c >= b.o ? "var(--up)" : "var(--down)", w = Math.max(2, step * .64);
      out.push(`<g opacity="${i > trade.out ? .4 : 1}"><line x1="${f(x(i))}" x2="${f(x(i))}" y1="${f(y(b.h))}" y2="${f(y(b.l))}" stroke="${col}"/><rect x="${f(x(i) - w / 2)}" width="${f(w)}" y="${f(y(Math.max(b.o, b.c)))}" height="${f(Math.max(1.5, Math.abs(y(b.o) - y(b.c))))}" fill="${col}"/></g>`);
    });
    if (last >= IN) {
      const end = Math.min(last, trade.out);
      out.push(`<line x1="${f(x(IN))}" x2="${f(x(end))}" y1="${f(y(ENTRY))}" y2="${f(y(ENTRY))}" stroke="var(--accent)" stroke-width="1.5"/>`);
      let d = "";
      trade.stops.filter(s => s[0] <= end).forEach(([i, p], k) => { d += (k ? `H${f(x(i))}V` : `M${f(x(i))} `) + f(y(p)); });
      out.push(`<path d="${d}H${f(x(end))}" fill="none" stroke="var(--down)" stroke-width="1.5" stroke-dasharray="4 3"/>`);
      const ey = y(98.6);
      out.push(`<line x1="${f(x(IN))}" x2="${f(x(IN))}" y1="${f(y(ENTRY))}" y2="${f(ey - 14)}" stroke="var(--accent)" stroke-dasharray="2 3"/>`);
      txt(x(IN), ey, "Entry", "var(--accent)", "middle");
    }
    if (last >= trade.out) {
      const px = x(trade.out), top = y(Math.max(...trade.bars.slice(trade.out - 3, trade.out + 4).map(b => b.h))) - 12;
      out.push(`<line x1="${f(px)}" x2="${f(px)}" y1="${f(top + 4)}" y2="${f(y(trade.exit))}" stroke="var(--text)" stroke-dasharray="2 3"/><circle cx="${f(px)}" cy="${f(y(trade.exit))}" r="4" fill="var(--text)"/>`);
      txt(px, top, "Exit", "var(--text)", "middle");
    }
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    svg.innerHTML = out.join("");
    const s = $("state");
    if (last < IN) { s.textContent = `${clock(last)} · before entry`; s.className = "num muted"; }
    else {
      const closed = last >= trade.out, r = (closed ? trade.exit : trade.bars[last].c) - ENTRY;   // risk is 1.00, so R = move
      const flat = Math.abs(r) < .05;
      s.textContent = `${clock(last)} · ${closed ? "closed" : "open"} ${flat ? "0.0" : signed(r, 1)}R`;
      s.className = "num " + (flat ? "muted" : r > 0 ? "up" : "down");
    }
    scrub.value = n; scrub.setAttribute("aria-valuetext", s.textContent);
  }
  const icon = () => {
    play.innerHTML = timer ? '<svg viewBox="0 0 18 18"><path d="M4 2h4v14H4zM10 2h4v14h-4z"/></svg>' : '<svg viewBox="0 0 18 18"><path d="M4 2l12 7-12 7z"/></svg>';
    play.setAttribute("aria-label", timer ? "Pause" : "Play");
  };
  const stop = () => { clearInterval(timer); timer = null; icon(); };
  const run = () => { if (n >= N) n = 1; clearInterval(timer); timer = setInterval(() => { n++; draw(); if (n >= N) stop(); }, 130); icon(); draw(); };
  play.onclick = () => timer ? stop() : run();
  scrub.oninput = () => { stop(); n = +scrub.value; draw(); };
  for (const b of document.querySelectorAll("[data-t]")) b.onclick = () => {
    trade = TRADES[b.dataset.t];
    document.querySelectorAll("[data-t]").forEach(o => o.setAttribute("aria-pressed", o === b));
    if (still) { n = N; draw(); } else { n = 1; run(); }
  };
  icon(); draw();
  new ResizeObserver(draw).observe(svg);
  if (!still) { n = 6; run(); }

  // ---------------------------------------------------------------- example month (invented numbers)
  const DAYS = [[62, -40, null, 85, -38], [-55, -30, 48, null, -62], [110, -35, 74, 28, null], [-44, 91, null, -50, 66]];
  const eur = v => (v < 0 ? "−€" : "+€") + Math.abs(v), sum = a => a.reduce((s, v) => s + (v || 0), 0), cls = v => v < 0 ? "l" : "w";
  let day = 0;
  $("cal").innerHTML = "<thead><tr>" + ["Mon", "Tue", "Wed", "Thu", "Fri", "Week"].map(d => `<th scope="col">${d}</th>`).join("") + "</tr></thead><tbody>" +
    DAYS.map((w, k) => "<tr>" + w.map((v, i) => { day = k * 7 + i + 1; return v === null ? `<td>${day}</td>` : `<td class="${cls(v)}">${day}<b>${eur(v)}</b></td>`; }).join("") +
      `<td class="${sum(w) < 0 ? "down" : "up"}" style="color:var(--${sum(w) < 0 ? "down" : "up"})"><b>${eur(sum(w))}</b></td></tr>`).join("") + "</tbody>";
  const tot = sum(DAYS.map(sum));
  $("caltot").textContent = eur(tot); $("caltot").classList.add(tot < 0 ? "down" : "up");
})();
