// Cloudflare Worker: candle server for docs/trendlines.html.
// Holds the Alpaca keys (secrets ALPACA_KEY_ID, ALPACA_SECRET_KEY) so they never reach the browser.
// GET /?symbol=AAPL  ->  { symbol, end, frames: { W, D, "30m", "15m", "5m" } }
// Each bar is [t, open, high, low, close]; t = New York wall-clock time written as if UTC (seconds).
// W/D bars carry their New York date at 00:00. Intraday bars: regular hours only (9:30-16:00), or with
// &hours=all the extended session too (pre-market 4:00-9:30 and after-hours 16:00-20:00 New York).
// Data exactly as trendlines.py loads it (feed=sip, adjustment=all; end = now on Algo Trader Plus, 16 minutes ago on the free plan: see REALTIME).
//
// Crypto: GET /?symbol=BTC-USD (also BTC, BTCUSD, BTC/USD)  ->  { symbol, market: "crypto", source, end,
// frames: { W, D, "4H", "1H", "30m", "15m", "5m" } }. Crypto trades around the clock, so every timeframe
// comes straight from the exchange and t is plain UTC (seconds); daily candles start at 00:00 UTC.
// Source: Binance's public market data (<COIN>/USDT, no keys needed); if Binance doesn't list the coin
// or can't be reached, Kraken (<COIN>/USD, last 720 candles per timeframe).
//
// Options (for docs/options.html): GET /?options=AAPL  ->  { symbol, spot, end, expirations: [...],
// chain: [[expiry, "C"|"P", strike, bid, ask, iv, delta, gamma, theta, vega], ...] }
// The next four monthly expiries (third Fridays), strikes within 35% of the price, from Alpaca's
// option snapshots (feed=opra, real time on Algo Trader Plus). Cached for a minute.
//
// Volume profile (for docs/volumeprofile.html): GET /?vp=AAPL&range=1|5|20|60|250&hours=rth|all -> intraday bars
// with volume for the last `range` sessions (see volumeBars below).
//
// Live quotes (for the Terminal): GET /?quotes=stocks | crypto  ->  { source, at, q: { TICKER: [price, prevClose, changePct, time] } }
// Stocks: Alpaca snapshots on the SIP feed (real time, all US exchanges; Algo Trader Plus). Coins: Binance 24h tickers, Kraken for XMR.
// Cached for 15 seconds.
//
// Volume screener (for the Terminal's VOLS panel):
//   GET /?volscan=sp100|sp500  ->  { end, partial, rows: { TICKER: [price, prevClose, chgPct, vol, avg10, avg30, dollarAvg10, dollarAvg30, relVol, date] } }
//   Daily SIP bars of every stock in the list; averages over finished sessions only; relVol = today's volume
//   against the 10-day average, scaled by how much of the session has passed (so 1.0 = a normal pace). Cached 5 minutes.
//   GET /?grid=AAPL,MSFT,...&tf=1D|5D|1M|3M|6M|YTD|1Y|5Y  ->  { tf, end, bars: { TICKER: [[t, o, h, l, c, v], ...] } }
//   Candles for up to 30 stocks in one request (1D: 5-minute, 5D: 15-minute, 1M: 30-minute, regular hours;
//   3M-1Y: daily; 5Y: weekly). t as in the rest of this Worker (New York wall clock as if UTC).
//
// Bar replay (for docs/replay.html and the Trade Journal app): GET /?replay=AAPL&tf=1Day|1Hour|15Min|5Min|1Min&start=YYYY-MM-DD   (also replay=BTC: Binance BTC/USDT, market: "crypto")
//   ->  { symbol, tf, start, end, source, bars: [[t, open, high, low, close, volume], ...] }
//   t is plain UTC (seconds), unlike the rest of this Worker. Intraday bars include pre-market and after-hours
//   (4:00-20:00 New York) so the page can shade them. Window: some history before `start`, then a fixed stretch
//   after it (see REPLAY). Alpaca SIP data from 2016. Past windows are cached for a day.
//
// Price alerts (for the Terminal): the page stores an alert, this Worker checks prices every few minutes (Cron Trigger)
// and sends a phone notification through ntfy.sh to the viewer's own channel when the price crosses the level.
//   POST /?px=add   {topic, sym, level, dir: "above"|"below", note}   ->  {ok, alert}
//   GET  /?px=list&topic=...                                          ->  {alerts: [...]}
//   POST /?px=del   {topic, id}                                       ->  {ok}
// Needs a KV namespace bound as PX and a Cron Trigger (every 5 minutes); see worker/README.md.
//
// Live ticker (for the Terminal): GET /?live=NVDA -> price, bid/ask, VWAP, opening ranges, today's buy/sell estimate,
//   relative volume, options activity and the latest headlines for one stock, refreshed every few seconds (see liveTicker).
//
// Live tape (for the Live Flow page, flow.html): GET /?tape=NVDA[&since=<RFC 3339>][&bars=1] -> the trades since the
//   last call, each marked buy or sell against the bid/ask, the current bid/ask, and (bars=1) today's 1-minute candles.
//
// Order flow (for the chart's CVD, big trades and session buy/sell; needs Algo Trader Plus):
//   GET /?of=SNDK&from=<ms>&to=<ms>[&pt=<page token>][&lim=4000][&big=100000]
//   -> { sym, off, n, last, pt, m: { "<minute>": [buyAt, sellAt, buyIn, sellIn, volume] }, big: [[t, price, size, side], ...] }
//   Every SIP trade between from and to (UTC ms), each one split into buy or sell by the NBBO quote at that moment
//   (see orderFlow below). One Alpaca page of trades per call (lim, max 10,000) so it stays light; `pt` is set when there
//   are more: call again with it. Minutes and `t` are New York wall clock as if UTC (seconds), like the candles.

const ALPACA = "https://data.alpaca.markets/v2/stocks/bars";
const DAY = 86400e3;
// S&P 100 (GOOG left out, GOOGL kept) + SPY. SPX and BRK.B are mapped below.
const TICKERS = new Set(("SPY AAPL ABBV ABT ACN ADBE AIG AMD AMGN AMT AMZN AVGO AXP BA BAC BK BKNG BLK BMY BRK-B C CAT " +
  "CHTR CL CMCSA COF COP COST CRM CSCO CVS CVX DE DHR DIS DUK EMR F FDX GD GE GILD GM GOOGL GS HD HON IBM INTC " +
  "INTU ISRG JNJ JPM KO LIN LLY LMT LOW MA MCD MDLZ MDT MET META MMM MO MRK MS MSFT NEE NFLX NKE NOW NVDA ORCL " +
  "PEP PFE PG PLTR PM PYPL QCOM RTX SBUX SCHW SO SPG T TGT TMO TMUS TSLA TXN UBER UNH UNP UPS USB V VZ WFC WMT XOM").split(" "));

// Alpaca plan. Free plan (since 19 Dec 2026, Algo Trader Plus not renewed): SIP bars, trades and quotes only up to
// 15 minutes ago, snapshots on the 15-minute "delayed_sip" feed, options on the free "indicative" feed.
// Back on Algo Trader Plus: set REALTIME = true and everything is real time again.
const REALTIME = false;
const LAG = REALTIME ? 0 : 16 * 60e3;
const SNAP_FEED = REALTIME ? "sip" : "delayed_sip";
const OPT_FEED = REALTIME ? "opra" : "indicative";
// SIP history may not reach closer to now than LAG
const sipEnd = end => Math.min(+new Date(end), Date.now() - LAG);

// The rest of the S&P 500 (the site's S&P 500 option), rewritten by engine/sp500_list.py each month.
// After it changes, paste this Worker again (worker/README.md).
// SP500-START
const SP500 = new Set("A AAPL ABBV ABNB ABT ACGL ACN ADBE ADI ADM ADP ADSK AEE AEP AES AFL AIG AIZ AJG AKAM ALB ALGN ALL ALLE AMAT AMCR AMD AME AMGN AMP AMT AMZN ANET AON AOS APA APD APH APO APP APTV ARE ARES ATO AVGO AVY AWK AXON AXP AZO BA BAC BALL BAX BBY BDX BE BEN BF-B BG BIIB BK BKNG BKR BLK BMY BNY BR BRK-B BRO BSX BX BXP C CAH CARR CASY CAT CB CBOE CBRE CCI CCL CDNS CDW CEG CF CFG CHD CHRW CHTR CI CIEN CINF CL CLX CMCSA CME CMG CMI CMS CNC CNP COF COHR COIN COO COP COR COST CPAY CPRT CPT CRH CRL CRM CRWD CSCO CSGP CSX CTAS CTSH CVNA CVS CVX D DAL DASH DD DDOG DE DECK DELL DG DGX DHI DHR DIS DLR DLTR DOC DOV DOW DPZ DRI DTE DUK DVA DVN DXCM EBAY ECHO ECL ED EFX EG EIX EL ELV EME EMR EOG EQIX EQT ERIE ES ESS ETN ETR EVRG EW EXC EXE EXPD EXPE EXR F FANG FAST FCX FDS FDX FDXF FE FERG FFIV FICO FIS FISV FITB FIX FLEX FOX FOXA FRT FSLR FTNT FTV GD GDDY GE GEHC GEN GEV GILD GIS GL GLW GM GNRC GOOG GOOGL GPC GPN GRMN GS GWW HAL HAS HBAN HCA HD HIG HII HLT HON HONA HOOD HPE HPQ HRL HSIC HST HSY HUBB HUM HWM IBKR IBM ICE IDXX IEX IFF ILMN INCY INTC INTU INVH IP IQV IR IRM ISRG IT ITW IVZ J JBHT JBL JCI JKHY JNJ JPM KDP KEY KEYS KHC KIM KKR KLAC KMB KMI KO KR L LDOS LEN LH LHX LII LIN LITE LLY LMT LNT LOW LRCX LULU LUV LVS LYB LYV MA MAA MAR MAS MCD MCHP MCK MCO MDLZ MDT MET META MGM MKC MLM MMM MNST MO MOS MPC MPWR MRK MRNA MRSH MRVL MS MSCI MSFT MSI MTB MTD MU NCLH NDAQ NDSN NEE NEM NFLX NI NKE NOC NOW NRG NSC NTAP NTRS NUE NVDA NVR NWS NWSA NXPI O ODFL OKE OKTA OMC ON ORCL ORLY OTIS OXY P PANW PAYX PCAR PCG PEG PEP PFE PFG PG PGR PH PHM PKG PLD PLTR PM PNC PNR PNW PODD PPG PPL PRU PSA PSX PTC PWR PYPL Q QCOM RCL RDDT REG REGN RF RJF RL RMD ROK ROL ROP ROST RSG RTX RVTY SBAC SBUX SCHW SHW SJM SKYD SLB SMCI SNA SNDK SNPS SO SOLV SPG SPGI SRE STE STLD STT STX STZ SW SWK SWKS SYF SYK SYY T TDG TDY TECH TEL TER TFC TGT TJX TKO TMO TMUS TPL TPR TRGP TRMB TROW TRV TSCO TSLA TSN TT TTWO TWLO TXN TXT TYL UAL UBER UDR UHS ULTA UNH UNP UPS URI USB V VEEV VICI VLO VLTO VMC VMRK VRSK VRSN VRT VRTX VST VTR VTRS VYLR VZ WAB WAT WDAY WDC WEC WELL WFC WM WMB WMT WRB WSM WST WTW WY WYNN XEL XOM XYL XYZ YUM ZBH ZBRA ZTS".split(" "));
// SP500-END
// Extra stocks shown on the site but not in the index lists (engine/extra_tickers.json), e.g. new listings like ANT.
// Live candles, quotes and order flow work for them too. Keep in step with that file.
const EXTRA = new Set(["ANT", "SPCX"]);
const isStock = sym => TICKERS.has(sym) || SP500.has(sym) || EXTRA.has(sym);

// The coins of engine/crypto.txt (Yahoo-style names, as in the rest of the app).
const COINS = new Set(("BTC ETH XRP BNB SOL DOGE TRX ADA LINK XLM BCH AVAX LTC HBAR DOT XMR ETC ATOM ALGO").split(" "));

// series: Alpaca timeframe, days of history, daily-type (date only) or intraday (regular hours)
const SERIES = {
  W:     ["1Week", 365 * 8, "date"],
  D:     ["1Day", 460, "date"],
  "30m": ["30Min", 330, "session"],
  "15m": ["15Min", 95, "session"],
  "5m":  ["5Min", 35, "session"],
};

const NY = new Intl.DateTimeFormat("en-US", { timeZone: "America/New_York", hourCycle: "h23",
  year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", second: "2-digit" });
// New York wall-clock of a UTC instant, as seconds "as if UTC"
function nyWall(iso) {
  const p = {};
  for (const { type, value } of NY.formatToParts(new Date(iso))) p[type] = +value;
  return Date.UTC(p.year, p.month - 1, p.day, p.hour, p.minute, p.second) / 1000;
}

async function fetchSeries(sym, tf, start, end, env) {
  const fmt = d => d.toISOString().replace(/\.\d{3}Z$/, "Z");
  end = sipEnd(end);
  if (+new Date(start) >= end) return [];
  const params = new URLSearchParams({ symbols: sym, timeframe: tf, start: fmt(new Date(start)),
    end: fmt(new Date(end)), limit: "10000", adjustment: "all", feed: "sip" });
  const headers = { "APCA-API-KEY-ID": env.ALPACA_KEY_ID, "APCA-API-SECRET-KEY": env.ALPACA_SECRET_KEY };
  const bars = [];
  for (;;) {
    let r;
    for (let tries = 0; tries < 4; tries++) {
      r = await fetch(`${ALPACA}?${params}`, { headers });
      if (r.status !== 429) break;                       // too many requests: wait and retry
      await new Promise(ok => setTimeout(ok, 2000));
    }
    if (!r.ok) throw new Error(`Alpaca ${tf}: HTTP ${r.status} ${(await r.text()).slice(0, 200)}`);
    const js = await r.json();
    bars.push(...((js.bars || {})[sym] || []));
    if (!js.next_page_token) break;
    params.set("page_token", js.next_page_token);
  }
  return bars;
}

// Speed: years of candles take Alpaca 10-25 seconds, but only the last few days ever change.
// So each series is fetched in two parts: the older history, kept in the Worker's cache for the rest
// of the (UTC) day, and the last 8-14 days (from a Monday, so the current weekly bar is whole),
// fetched fresh every time. The history is re-fetched daily, so split and dividend adjustments
// (adjustment=all) stay consistent. The result is the same bars as one long request.
async function fetchSeriesFast(sym, tf, days, end, env, cache) {
  const today = Math.floor(end / DAY) * DAY;
  const start = today - days * DAY;
  const monday = today - ((new Date(today).getUTCDay() + 6) % 7) * DAY;   // this week's Monday 00:00 UTC
  const recentStart = monday - 7 * DAY;                                  // last week's Monday
  const recent = await Promise.all([
    cachedHistory(sym, tf, start, recentStart + 2 * DAY, today, env, cache),   // overlaps the recent part
    fetchSeries(sym, tf, recentStart, end, env),
  ]);
  const [hist, fresh] = recent;
  if (!fresh.length) return hist;
  const first = Date.parse(fresh[0].t);
  return [...hist.filter(b => Date.parse(b.t) < first), ...fresh];
}

async function cachedHistory(sym, tf, start, end, today, env, cache) {
  const key = new Request(`https://trendlines.cache/h/${sym}/${tf}/${new Date(today).toISOString().slice(0, 10)}`);
  if (cache) {
    const hit = await cache.match(key).catch(() => null);
    if (hit) return hit.json();
  }
  const bars = await fetchSeries(sym, tf, start, end, env);
  if (cache) await cache.put(key, new Response(JSON.stringify(bars), {
    headers: { "Content-Type": "application/json", "Cache-Control": "max-age=86400" } })).catch(() => {});
  return bars;
}

function shape(bars, kind, ext) {
  bars = bars.map(b => [nyWall(b.t), b.o, b.h, b.l, b.c, b.v ?? 0]).sort((a, b) => a[0] - b[0]);
  const out = [];
  if (kind === "session") {
    let prev = null;
    for (const b of bars) {
      if (b[0] === prev) continue;                         // duplicate timestamp: keep the first
      prev = b[0];
      const m = Math.floor((b[0] % 86400) / 60);
      if (ext ? m >= 240 && m < 1200 : m >= 570 && m < 960) out.push(b);   // 9:30-16:00 New York (extended: 4:00-20:00)
    }
  } else {
    let prevT = null;
    for (const b of bars) {
      if (b[0] === prevT) continue;                        // exact duplicate: keep the first
      prevT = b[0];
      b[0] = Math.floor(b[0] / 86400) * 86400;             // New York date
      if (out.length && out[out.length - 1][0] === b[0]) out[out.length - 1] = b;   // same date: keep the last
      else out.push(b);
    }
  }
  return out;
}

// ------------------------------------------------------------------ crypto
// timeframe -> [Binance interval, candles wanted, Kraken interval in minutes]
const CRYPTO_SERIES = {
  W:     ["1w", 520, 10080],
  D:     ["1d", 1000, 1440],
  "4H":  ["4h", 1000, 240],
  "1H":  ["1h", 1000, 60],
  "30m": ["30m", 1000, 30],
  "15m": ["15m", 2000, 15],
  "5m":  ["5m", 2000, 5],
};
const BINANCE = "https://data-api.binance.vision/api/v3/klines";   // Binance's public market-data host
const KRAKEN = "https://api.kraken.com/0/public/OHLC";
const KRAKEN_NAME = { BTC: "XBT", DOGE: "XDG" };

// "btc", "BTC-USD", "BTCUSD", "BTC/USDT" ... -> "BTC" if it is one of the coins, else null
function coinOf(sym) {
  const m = sym.toUpperCase().replace(/[\s/_]/g, "-").match(/^([A-Z0-9]+?)(?:-?USDT?)?$/);
  return m && COINS.has(m[1]) ? m[1] : null;
}

async function getJson(url, label) {
  let r;
  for (let tries = 0; tries < 3; tries++) {
    r = await fetch(url, { headers: { "User-Agent": "signal-desk-trendlines" } });
    if (r.status !== 429 && r.status < 500) break;       // busy: wait and retry
    await new Promise(ok => setTimeout(ok, 1500 * (tries + 1)));
  }
  if (!r.ok) throw new Error(`${label}: HTTP ${r.status} ${(await r.text()).slice(0, 160)}`);
  return r.json();
}

// newest `want` candles, 1000 per request, paging back in time
async function binanceSeries(coin, interval, want) {
  const rows = [];
  let endTime = null;
  while (rows.length < want) {
    const q = new URLSearchParams({ symbol: `${coin}USDT`, interval, limit: String(Math.min(1000, want - rows.length)) });
    if (endTime !== null) q.set("endTime", String(endTime));
    const js = await getJson(`${BINANCE}?${q}`, `Binance ${interval}`);
    if (!Array.isArray(js) || !js.length) break;
    rows.unshift(...js);
    if (js.length < +q.get("limit")) break;              // reached the coin's first candle
    endTime = js[0][0] - 1;
  }
  return rows.map(k => [Math.floor(k[0] / 1000), +k[1], +k[2], +k[3], +k[4], +k[5]]);   // + coin volume
}

// Kraken allows about one public request per second: callers go one at a time, and a
// "Too many requests" answer is retried after a pause.
async function krakenSeries(coin, minutes) {
  let js;
  for (let tries = 0; ; tries++) {
    js = await getJson(`${KRAKEN}?pair=${KRAKEN_NAME[coin] || coin}USD&interval=${minutes}`, `Kraken ${minutes}m`);
    const busy = (js.error || []).some(e => /too many requests|rate limit/i.test(e));
    if (!busy || tries >= 4) break;
    await new Promise(ok => setTimeout(ok, 2500 * (tries + 1)));
  }
  if (js.error && js.error.length) throw new Error(`Kraken: ${js.error.join(", ")}`);
  const key = Object.keys(js.result || {}).find(k => k !== "last");
  if (!key) throw new Error(`Kraken: no ${coin}/USD data`);
  return js.result[key].map(k => [+k[0], +k[1], +k[2], +k[3], +k[4], +k[6]]);   // + coin volume
}

// sorted, one candle per time
function clean(rows) {
  rows.sort((a, b) => a[0] - b[0]);
  return rows.filter((r, i) => i === 0 || r[0] !== rows[i - 1][0]);
}

async function cryptoFrames(coin) {
  const names = Object.keys(CRYPTO_SERIES);
  const errors = [];
  for (const [source, get, oneByOne] of [
    [`Binance ${coin}/USDT`, k => binanceSeries(coin, CRYPTO_SERIES[k][0], CRYPTO_SERIES[k][1]), false],
    [`Kraken ${coin}/USD`, k => krakenSeries(coin, CRYPTO_SERIES[k][2]), true],
  ]) {
    try {
      let got;
      if (oneByOne) {
        got = [];
        for (const k of names) {
          if (got.length) await new Promise(ok => setTimeout(ok, 1100));
          got.push(await get(k));
        }
      } else got = await Promise.all(names.map(get));
      if (!got[1].length) throw new Error("no daily candles");
      const frames = {};
      names.forEach((k, i) => frames[k] = clean(got[i]));
      return { source, frames };
    } catch (e) {
      errors.push(`${source}: ${e.message || e}`);
    }
  }
  throw new Error(errors.join(" · "));
}

const cors = { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Methods": "GET, POST, OPTIONS", "Access-Control-Allow-Headers": "Content-Type" };
const json = (body, status = 200, extra = {}) =>
  new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json", ...cors, ...extra } });

export default {
  async fetch(request, env, ctx) {
    if (request.method === "OPTIONS") return new Response(null, { headers: cors });
    const url = new URL(request.url);
    if (url.searchParams.has("options")) return options(url.searchParams.get("options"), env, ctx);
    if (url.searchParams.has("vp")) return volumeBars(url.searchParams, env, ctx);
    if (url.searchParams.has("quotes")) return quotes(url.searchParams.get("quotes"), env, ctx);
    if (url.searchParams.has("px")) return priceAlerts(request, url, env);
    if (url.searchParams.has("signals")) return tradeSignals(request, url, env);
    if (url.searchParams.has("volscan")) return volScan(url.searchParams.get("volscan"), env, ctx);
    if (url.searchParams.has("grid")) return gridBars(url.searchParams, env, ctx);
    if (url.searchParams.has("replay")) return replayBars(url.searchParams, env, ctx);
    if (url.searchParams.has("of")) return orderFlow(url.searchParams, env, ctx);
    if (url.searchParams.has("live")) return liveTicker(url.searchParams.get("live"), env, ctx);
    if (url.searchParams.has("tape")) return liveTape(url.searchParams, env);
    let sym = (url.searchParams.get("symbol") || "").trim().toUpperCase().replace(/\./g, "-");
    if (["SPX", "^SPX", "^GSPC"].includes(sym)) sym = "SPY";       // index: no Alpaca data
    const coin = isStock(sym) ? null : coinOf(sym);
    if (coin) return crypto(coin, ctx);
    if (!isStock(sym)) return json({ error: `${sym || "No ticker"}: only S&P 500 stocks, SPY and the app's 19 coins are available.` }, 400);
    if (!env.ALPACA_KEY_ID || !env.ALPACA_SECRET_KEY) return json({ error: "The Alpaca keys are not set on the Worker." }, 500);

    // same request within a minute: answer from the cache (older candles are cached separately for the day)
    const cache = typeof caches !== "undefined" ? caches.default : null;
    const ext = url.searchParams.get("hours") === "all";
    const key = new Request(`https://trendlines.cache/${sym}${ext ? "/ext" : ""}`);
    if (cache) { const hit = await cache.match(key); if (hit) return hit; }

    const end = Date.now() - LAG;                    // Algo Trader Plus: real-time SIP
    const alpacaSym = sym.replace(/-/g, ".");              // BRK-B -> BRK.B
    try {
      const names = Object.keys(SERIES);
      const got = await Promise.all(names.map(k => fetchSeriesFast(alpacaSym, SERIES[k][0], SERIES[k][1], end, env, cache)));
      const frames = {};
      names.forEach((k, i) => {
        frames[k] = shape(got[i], SERIES[k][2], ext);
      });
      if (!frames.D.length) return json({ error: `No data for ${sym}.` }, 404);
      const res = json({ symbol: sym, end: new Date(end).toISOString(), hours: ext ? "all" : "rth", frames }, 200, { "Cache-Control": "max-age=60" });
      if (cache) ctx?.waitUntil?.(cache.put(key, res.clone()));
      return res;
    } catch (e) {
      return json({ error: String(e.message || e) }, 502);
    }
  },
  // Cron Trigger: check the price alerts
  async scheduled(event, env, ctx) {
    ctx.waitUntil(checkPriceAlerts(env));
  },
};

async function crypto(coin, ctx) {
  const sym = `${coin}-USD`;
  const cache = typeof caches !== "undefined" ? caches.default : null;
  const key = new Request(`https://trendlines.cache/${sym}`);
  if (cache) { const hit = await cache.match(key); if (hit) return hit; }
  try {
    const { source, frames } = await cryptoFrames(coin);
    const last = Math.max(...Object.values(frames).map(f => f.length ? f[f.length - 1][0] : 0));
    const end = new Date((last + 5 * 60) * 1000).toISOString();   // end of the newest 5-minute candle
    const res = json({ symbol: sym, market: "crypto", source, end, frames }, 200, { "Cache-Control": "max-age=300" });
    if (cache) ctx?.waitUntil?.(cache.put(key, res.clone()));
    return res;
  } catch (e) {
    return json({ error: `No data for ${sym}. ${e.message || e}` }, 502);
  }
}

// ------------------------------------------------------------------ option chains
const OPT_SNAP = "https://data.alpaca.markets/v1beta1/options/snapshots/";
const thirdFriday = (y, m) => { const d = new Date(Date.UTC(y, m, 15)); d.setUTCDate(15 + ((5 - d.getUTCDay() + 7) % 7)); return d; };
function monthlyExpiries(n) {
  const today = new Date(); today.setUTCHours(0, 0, 0, 0);
  const out = [];
  for (let y = today.getUTCFullYear(), m = today.getUTCMonth(); out.length < n; m++) {
    if (m === 12) { m = 0; y++; }
    const f = thirdFriday(y, m);
    if (f >= today) out.push(f);
  }
  return out;
}
const iso = d => d.toISOString().slice(0, 10);

async function options(raw, env, ctx) {
  let sym = (raw || "").trim().toUpperCase().replace(/\./g, "-");
  if (["SPX", "^SPX", "^GSPC"].includes(sym)) sym = "SPY";
  if (!isStock(sym)) return json({ error: `${sym || "No ticker"}: options are available for S&P 500 stocks and SPY.` }, 400);
  if (!env.ALPACA_KEY_ID || !env.ALPACA_SECRET_KEY) return json({ error: "The Alpaca keys are not set on the Worker." }, 500);
  const cache = typeof caches !== "undefined" ? caches.default : null;
  const key = new Request(`https://trendlines.cache/options/${sym}`);
  if (cache) { const hit = await cache.match(key); if (hit) return hit; }
  const headers = { "APCA-API-KEY-ID": env.ALPACA_KEY_ID, "APCA-API-SECRET-KEY": env.ALPACA_SECRET_KEY };
  const aSym = sym.replace(/-/g, ".");
  try {
    // price: the latest trade (SIP, all exchanges), or the last daily close
    const sr = await fetch(`https://data.alpaca.markets/v2/stocks/${encodeURIComponent(aSym)}/snapshot?feed=${SNAP_FEED}`, { headers });
    if (!sr.ok) throw new Error(`Alpaca price: HTTP ${sr.status}`);
    const sj = await sr.json();
    const spot = sj.latestTrade?.p || sj.dailyBar?.c || sj.prevDailyBar?.c;
    if (!spot) throw new Error("no price");
    const exps = monthlyExpiries(4);
    const rows = [];
    await Promise.all(exps.map(async f => {
      // a holiday Friday (Good Friday) moves the expiry to Thursday: look at both days
      const params = new URLSearchParams({ feed: OPT_FEED, limit: "1000",
        expiration_date_gte: iso(new Date(f.getTime() - DAY)), expiration_date_lte: iso(f),
        strike_price_gte: (spot * 0.65).toFixed(2), strike_price_lte: (spot * 1.35).toFixed(2) });
      for (let page = 0; page < 6; page++) {
        const r = await fetch(`${OPT_SNAP}${encodeURIComponent(aSym)}?${params}`, { headers });
        if (!r.ok) throw new Error(`Alpaca options: HTTP ${r.status} ${(await r.text()).slice(0, 160)}`);
        const js = await r.json();
        for (const [occ, s] of Object.entries(js.snapshots || {})) {
          const t = occ.slice(-15);
          const exp = `20${t.slice(0, 2)}-${t.slice(2, 4)}-${t.slice(4, 6)}`;
          const q = s.latestQuote || {}, g = s.greeks || {};
          const num = v => (v == null || !isFinite(v)) ? null : +(+v).toFixed(5);
          rows.push([exp, t[6], +t.slice(7) / 1000, num(q.bp), num(q.ap), num(s.impliedVolatility),
            num(g.delta), num(g.gamma), num(g.theta), num(g.vega)]);
        }
        if (!js.next_page_token) break;
        params.set("page_token", js.next_page_token);
      }
    }));
    if (!rows.length) return json({ error: `No option quotes for ${sym} right now.` }, 404);
    rows.sort((a, b) => a[0].localeCompare(b[0]) || a[1].localeCompare(b[1]) || a[2] - b[2]);
    const expirations = [...new Set(rows.map(r => r[0]))];
    const res = json({ symbol: sym, spot, end: new Date().toISOString(), expirations, chain: rows }, 200, { "Cache-Control": "max-age=60" });
    if (cache) ctx?.waitUntil?.(cache.put(key, res.clone()));
    return res;
  } catch (e) {
    return json({ error: String(e.message || e) }, 502);
  }
}

// ------------------------------------------------------------------ volume profile (docs/volumeprofile.html)
// GET /?vp=AAPL&range=5&hours=rth  ->  { symbol, market, range, tf, hours, unit, end, sessions, bars }
// bars: [t, open, high, low, close, volume]. Stocks: full-market (SIP) bars, real time,
// t = New York wall-clock as if UTC; hours=rth keeps 9:30-16:00, hours=all keeps 4:00-20:00. The last `range`
// trading sessions. Crypto: Binance coin/USDT bars with their USDT volume (Kraken coin/USD as a fallback,
// volume in coins), t = UTC, the last `range` days. sessions = the dates covered (New York / UTC).
// range -> [Alpaca timeframe, minutes, Binance interval, minutes, Kraken minutes]
const VP_RANGES = {
  1:   ["1Min", 1, "1m", 1, 1],
  5:   ["1Min", 1, "5m", 5, 5],
  20:  ["5Min", 5, "15m", 15, 15],
  60:  ["15Min", 15, "1h", 60, 60],
  250: ["30Min", 30, "4h", 240, 240],
};
const short = x => +(+x).toPrecision(7);

async function volumeBars(q, env, ctx) {
  let sym = (q.get("vp") || "").trim().toUpperCase().replace(/\./g, "-");
  if (["SPX", "^SPX", "^GSPC"].includes(sym)) sym = "SPY";
  const range = VP_RANGES[q.get("range")] ? +q.get("range") : 5;
  const hours = q.get("hours") === "all" ? "all" : "rth";
  const coin = isStock(sym) ? null : coinOf(sym);
  if (!coin && !isStock(sym)) return json({ error: `${sym || "No ticker"}: only S&P 500 stocks, SPY and the app's 19 coins are available.` }, 400);
  if (!coin && (!env.ALPACA_KEY_ID || !env.ALPACA_SECRET_KEY)) return json({ error: "The Alpaca keys are not set on the Worker." }, 500);

  const name = coin ? `${coin}-USD` : sym;
  const cache = typeof caches !== "undefined" ? caches.default : null;
  const key = new Request(`https://trendlines.cache/vp/${name}/${range}/${coin ? "24h" : hours}`);
  if (cache) { const hit = await cache.match(key).catch(() => null); if (hit) return hit; }
  const [atf, amin, binterval, bmin, kmin] = VP_RANGES[range];
  try {
    let out;
    if (coin) {
      const want = Math.ceil(range * 1440 / bmin);
      let bars, source, unit = "USD";
      try {
        bars = await binanceVolume(coin, binterval, want);
        source = `Binance ${coin}/USDT`;
      } catch (e) {
        bars = await krakenVolume(coin, kmin);
        source = `Kraken ${coin}/USD`; unit = coin;
      }
      const from = Date.now() / 1000 - range * 86400;
      bars = clean(bars).filter(b => b[0] >= from - bmin * 60);
      if (!bars.length) return json({ error: `No data for ${name}.` }, 404);
      const sessions = [...new Set(bars.map(b => new Date(b[0] * 1000).toISOString().slice(0, 10)))];
      out = { symbol: name, market: "crypto", source, range, tf: bmin, hours: "24h", unit,
        end: new Date((bars[bars.length - 1][0] + bmin * 60) * 1000).toISOString(), sessions, bars };
    } else {
      const end = Date.now() - LAG;                      // Algo Trader Plus: real-time SIP
      const days = Math.ceil(range * 7 / 5) + 6;               // calendar days that hold `range` sessions
      const raw = await fetchSeries(sym.replace(/-/g, "."), atf, end - days * DAY, end, env);
      const lo = hours === "rth" ? 570 : 240, hi = hours === "rth" ? 960 : 1200;
      let bars = [], prev = null;
      for (const b of raw) {
        const t = nyWall(b.t);
        if (t === prev) continue;
        prev = t;
        const m = Math.floor((t % 86400) / 60);
        if (m >= lo && m < hi) bars.push([t, short(b.o), short(b.h), short(b.l), short(b.c), b.v]);
      }
      bars.sort((a, b) => a[0] - b[0]);
      const dateOf = t => new Date(t * 1000).toISOString().slice(0, 10);
      const sessions = [...new Set(bars.map(b => dateOf(b[0])))].slice(-range);
      bars = bars.filter(b => dateOf(b[0]) >= sessions[0]);
      if (!bars.length) return json({ error: `No data for ${sym}.` }, 404);
      out = { symbol: sym, market: "stock", source: "Alpaca (all US exchanges, SIP)", range, tf: amin, hours, unit: "shares",
        end: new Date(end).toISOString(), sessions, bars };
    }
    const res = json(out, 200, { "Cache-Control": `max-age=${range >= 60 ? 300 : 60}` });
    if (cache) ctx?.waitUntil?.(cache.put(key, res.clone()));
    return res;
  } catch (e) {
    return json({ error: String(e.message || e) }, 502);
  }
}

// newest `want` candles with their USDT (quote) volume
// ---------------------------------------------------------------- volume screener (VOLS)
// several stocks in one Alpaca request: { "AAPL": [bars], ... } (keys with "-" as in the app)
async function fetchMulti(syms, tf, start, end, env) {
  const fmt = d => new Date(d).toISOString().replace(/\.\d{3}Z$/, "Z");
  end = sipEnd(end);
  const params = new URLSearchParams({ symbols: syms.map(x => x.replace(/-/g, ".")).join(","), timeframe: tf, start: fmt(start),
    end: fmt(end), limit: "10000", adjustment: "all", feed: "sip" });
  const headers = { "APCA-API-KEY-ID": env.ALPACA_KEY_ID, "APCA-API-SECRET-KEY": env.ALPACA_SECRET_KEY };
  const out = {};
  for (let page = 0; page < 40; page++) {
    let r;
    for (let tries = 0; tries < 5; tries++) {
      r = await fetch(`${ALPACA}?${params}`, { headers });
      if (r.status !== 429) break;
      await new Promise(ok => setTimeout(ok, 1500 * (tries + 1)));
    }
    if (!r.ok) throw new Error(`Alpaca ${tf}: HTTP ${r.status} ${(await r.text()).slice(0, 200)}`);
    const js = await r.json();
    for (const [k, v] of Object.entries(js.bars || {})) (out[k.replace(/\./g, "-")] = out[k.replace(/\./g, "-")] || []).push(...v);
    if (!js.next_page_token) break;
    params.set("page_token", js.next_page_token);
  }
  return out;
}

async function volScan(list, env, ctx) {
  if (!env.ALPACA_KEY_ID || !env.ALPACA_SECRET_KEY) return json({ error: "The Alpaca keys are not set on the Worker." }, 500);
  const which = list === "sp500" ? "sp500" : "sp100";
  const cache = typeof caches !== "undefined" ? caches.default : null;
  const key = new Request(`https://trendlines.cache/volscan/${which}`);
  if (cache) { const hit = await cache.match(key).catch(() => null); if (hit) return hit; }
  try {
    const syms = [...new Set([...TICKERS, ...(which === "sp500" ? SP500 : [])])].filter(x => x !== "SPY");
    const end = Date.now() - LAG, start = end - 60 * DAY;
    const chunks = []; for (let i = 0; i < syms.length; i += 100) chunks.push(syms.slice(i, i + 100));
    const all = {};
    for (let i = 0; i < chunks.length; i += 3) {
      const got = await Promise.all(chunks.slice(i, i + 3).map(c => fetchMulti(c, "1Day", start, end, env)));
      got.forEach(g => Object.assign(all, g));
    }
    // is the last bar today's unfinished session?
    const nowNy = nyWall(new Date(end).toISOString()), today = new Date(nowNy * 1000).toISOString().slice(0, 10);
    const mins = Math.floor((nowNy % 86400) / 60), open = mins >= 570 && mins < 960;
    const pace = open ? Math.min(1, Math.max(0.04, (mins - 570) / 390)) : 1;
    const avg = xs => xs.length ? xs.reduce((a, b) => a + b, 0) / xs.length : null;
    const rows = {};
    for (const [k, bars] of Object.entries(all)) {
      if (!bars.length) continue;
      const last = bars[bars.length - 1], d = new Date(nyWall(last.t) * 1000).toISOString().slice(0, 10);
      const partial = open && d === today;
      const done = partial ? bars.slice(0, -1) : bars;
      const prev = bars.length > 1 ? bars[bars.length - 2].c : null;
      const base = done.slice(partial ? -10 : -11, partial ? undefined : -1);   // the 10 sessions before the latest
      const a10 = avg(done.slice(-10).map(b => b.v)), a30 = avg(done.slice(-30).map(b => b.v));
      const d10 = avg(done.slice(-10).map(b => b.v * b.c)), d30 = avg(done.slice(-30).map(b => b.v * b.c));
      const ref = avg(base.map(b => b.v));
      const rel = ref ? last.v / (ref * (partial ? pace : 1)) : null;
      rows[k] = [short(last.c), prev == null ? null : short(prev), prev ? +((last.c / prev - 1) * 100).toFixed(2) : null, last.v,
        a10 == null ? null : Math.round(a10), a30 == null ? null : Math.round(a30), d10 == null ? null : Math.round(d10),
        d30 == null ? null : Math.round(d30), rel == null ? null : +rel.toFixed(2), d];
    }
    const res = json({ list: which, end: new Date(end).toISOString(), partial: open, rows }, 200, { "Cache-Control": "max-age=300" });
    if (cache) ctx?.waitUntil?.(cache.put(key, res.clone()));
    return res;
  } catch (e) {
    return json({ error: String(e.message || e) }, 502);
  }
}

// tf -> [Alpaca timeframe, calendar days to ask for, regular-hours only, sessions/bars to keep (0 = all)]
const GRID_TF = { "1D": ["5Min", 7, true, 1], "5D": ["15Min", 12, true, 5], "1M": ["30Min", 38, true, 22],
  "3M": ["1Day", 100, false, 63], "6M": ["1Day", 190, false, 126], "YTD": ["1Day", 0, false, 0], "1Y": ["1Day", 370, false, 252], "5Y": ["1Week", 1835, false, 0] };
async function gridBars(q, env, ctx) {
  if (!env.ALPACA_KEY_ID || !env.ALPACA_SECRET_KEY) return json({ error: "The Alpaca keys are not set on the Worker." }, 500);
  const tf = GRID_TF[q.get("tf")] ? q.get("tf") : "5D";
  const syms = [...new Set((q.get("grid") || "").toUpperCase().replace(/\./g, "-").split(",").map(x => x.trim()).filter(isStock))].sort().slice(0, 30);
  if (!syms.length) return json({ error: "No S&P 500 tickers given." }, 400);
  const cache = typeof caches !== "undefined" ? caches.default : null;
  const key = new Request(`https://trendlines.cache/grid/${tf}/${syms.join(",")}`);
  if (cache) { const hit = await cache.match(key).catch(() => null); if (hit) return hit; }
  const [atf, days, rth, keep] = GRID_TF[tf];
  try {
    const end = Date.now() - LAG;
    const start = days ? end - days * DAY : Date.UTC(new Date(end).getUTCFullYear(), 0, 1) - 5 * DAY;
    const raw = await fetchMulti(syms, atf, start, end, env);
    const year = String(new Date(end).getUTCFullYear());
    const bars = {};
    for (const s of syms) {
      let b = (raw[s] || []).map(x => [nyWall(x.t), short(x.o), short(x.h), short(x.l), short(x.c), x.v]);
      if (rth) {
        b = b.filter(x => { const m = Math.floor((x[0] % 86400) / 60); return m >= 570 && m < 960; });
        const day = t => new Date(t * 1000).toISOString().slice(0, 10);
        const ses = [...new Set(b.map(x => day(x[0])))].slice(-keep);
        b = b.filter(x => day(x[0]) >= ses[0]);
      } else if (tf === "YTD") b = b.filter(x => new Date(x[0] * 1000).toISOString().slice(0, 4) === year);
      else if (keep) b = b.slice(-keep);
      bars[s] = b;
    }
    const res = json({ tf, end: new Date(end).toISOString(), bars }, 200, { "Cache-Control": `max-age=${rth ? 60 : 600}` });
    if (cache) ctx?.waitUntil?.(cache.put(key, res.clone()));
    return res;
  } catch (e) {
    return json({ error: String(e.message || e) }, 502);
  }
}

async function binanceVolume(coin, interval, want) {
  const rows = [];
  let endTime = null;
  while (rows.length < want) {
    const q = new URLSearchParams({ symbol: `${coin}USDT`, interval, limit: String(Math.min(1000, want - rows.length)) });
    if (endTime !== null) q.set("endTime", String(endTime));
    const js = await getJson(`${BINANCE}?${q}`, `Binance ${interval}`);
    if (!Array.isArray(js) || !js.length) break;
    rows.unshift(...js);
    if (js.length < +q.get("limit")) break;
    endTime = js[0][0] - 1;
  }
  if (!rows.length) throw new Error("no candles");
  return rows.map(k => [Math.floor(k[0] / 1000), +k[1], +k[2], +k[3], +k[4], Math.round(+k[7])]);
}

// Kraken: last 720 candles, volume in coins
async function krakenVolume(coin, minutes) {
  let js;
  for (let tries = 0; ; tries++) {
    js = await getJson(`${KRAKEN}?pair=${KRAKEN_NAME[coin] || coin}USD&interval=${minutes}`, `Kraken ${minutes}m`);
    const busy = (js.error || []).some(e => /too many requests|rate limit/i.test(e));
    if (!busy || tries >= 4) break;
    await new Promise(ok => setTimeout(ok, 2500 * (tries + 1)));
  }
  if (js.error && js.error.length) throw new Error(`Kraken: ${js.error.join(", ")}`);
  const k = Object.keys(js.result || {}).find(x => x !== "last");
  if (!k) throw new Error(`Kraken: no ${coin}/USD data`);
  return js.result[k].map(r => [+r[0], +r[1], +r[2], +r[3], +r[4], +r[6]]);
}

// ------------------------------------------------------------------ live quotes
async function stockQuotes(syms, env) {
  const headers = { "APCA-API-KEY-ID": env.ALPACA_KEY_ID, "APCA-API-SECRET-KEY": env.ALPACA_SECRET_KEY };
  const list = syms.map(s => s.replace(/-/g, "."));
  const out = {};
  for (let i = 0; i < list.length; i += 100) {
    const r = await fetch(`https://data.alpaca.markets/v2/stocks/snapshots?symbols=${encodeURIComponent(list.slice(i, i + 100).join(","))}&feed=${SNAP_FEED}`, { headers });
    if (!r.ok) throw new Error(`Alpaca ${r.status}`);
    const d = await r.json();
    for (const [k, v] of Object.entries(d || {})) {
      if (!v) continue;
      const p = v.latestTrade?.p ?? v.minuteBar?.c ?? v.dailyBar?.c;
      // pre-market: today's daily bar doesn't exist yet, so "yesterday" is dailyBar, not prevDailyBar
      const nyDay = t => t ? new Date(nyWall(t) * 1000).toISOString().slice(0, 10) : "";
      const tLast = v.latestTrade?.t || v.minuteBar?.t;
      const prev = v.dailyBar && tLast && nyDay(tLast) > nyDay(v.dailyBar.t) ? v.dailyBar.c : v.prevDailyBar?.c;
      if (p == null) continue;
      out[k.replace(/\./g, "-")] = [p, prev ?? null, prev ? +((p / prev - 1) * 100).toFixed(2) : null, v.latestTrade?.t || v.minuteBar?.t || null];
    }
  }
  return out;
}
async function coinQuotes(coins) {
  const out = {};
  const bin = coins.filter(c => c !== "XMR");
  try {
    const r = await fetch(`https://data-api.binance.vision/api/v3/ticker/24hr?symbols=${encodeURIComponent(JSON.stringify(bin.map(c => c + "USDT")))}`);
    if (r.ok) for (const x of await r.json()) {
      const c = x.symbol.replace(/USDT$/, ""), p = +x.lastPrice, o = +x.openPrice;
      out[`${c}-USD`] = [p, o, o ? +((p / o - 1) * 100).toFixed(2) : null, new Date(x.closeTime).toISOString()];
    }
  } catch {}
  const missing = coins.filter(c => !out[`${c}-USD`]);
  if (missing.length) {
    try {
      const pairs = missing.map(c => (KRAKEN_NAME[c] || c) + "USD");
      const r = await fetch(`https://api.kraken.com/0/public/Ticker?pair=${pairs.join(",")}`);
      const d = await r.json();
      for (const c of missing) {
        const k = Object.keys(d.result || {}).find(k => k.includes(KRAKEN_NAME[c] || c));
        if (!k) continue;
        const p = +d.result[k].c[0], o = +d.result[k].o;
        out[`${c}-USD`] = [p, o, o ? +((p / o - 1) * 100).toFixed(2) : null, new Date().toISOString()];
      }
    } catch {}
  }
  return out;
}
async function quotes(kind, env, ctx) {
  kind = kind === "crypto" ? "crypto" : kind === "sp500" ? "sp500" : "stocks";   // ?quotes=sp500: every S&P 500 stock
  const cache = typeof caches !== "undefined" ? caches.default : null;
  const key = new Request(`https://trendlines.cache/quotes-${kind}`);
  if (cache) { const hit = await cache.match(key); if (hit) return hit; }
  try {
    if (kind !== "crypto" && (!env.ALPACA_KEY_ID || !env.ALPACA_SECRET_KEY)) return json({ error: "The Alpaca keys are not set on the Worker." }, 500);
    const q = kind === "crypto" ? await coinQuotes([...COINS]) : await stockQuotes(kind === "sp500" ? [...new Set([...TICKERS, ...SP500])] : [...TICKERS], env);
    const res = json({ source: kind === "crypto" ? "Binance (Kraken for XMR)" : "Alpaca, real-time trades from all US exchanges (SIP)", at: new Date().toISOString(), q }, 200, { "Cache-Control": "max-age=5" });
    if (cache) ctx?.waitUntil?.(cache.put(key, res.clone()));
    return res;
  } catch (e) {
    return json({ error: String(e.message || e) }, 502);
  }
}

// ------------------------------------------------------------------ trade signals (ATAS → app)
// jack's ATAS indicator POSTs each live signal of his SNDK strategies here, and the Trade Journal app reads them.
// Like the price alerts, a long random channel id is the only key: whoever knows it can read and write that channel.
//   POST ?signals=<channel>   body {strategy, kind:"entry"|"exit", side, symbol, day:"2026-12-21", time:"09:56", price, stop?, target?, r?, level?, note?, notify?}
//   GET  ?signals=<channel>[&days=5]   → {signals:[...newest first]}
// Stored in the PX storage under sig:<channel>:<day>, kept 45 days. notify:true also pushes to ntfy.sh/<channel>.
const SIG_MAX_DAY = 200;
const sigChanOk = t => typeof t === "string" && /^[A-Za-z0-9_-]{20,64}$/.test(t);
const sigDayOk = d => typeof d === "string" && /^\d{4}-\d{2}-\d{2}$/.test(d);
async function tradeSignals(request, url, env) {
  if (!env.PX) return json({ error: "Signals need the PX storage on the Worker." }, 501);
  const ch = url.searchParams.get("signals");
  if (!sigChanOk(ch)) return json({ error: "bad channel" }, 400);
  if (request.method === "GET") {
    const n = Math.min(30, Math.max(1, +url.searchParams.get("days") || 5));
    const list = await env.PX.list({ prefix: `sig:${ch}:` });
    const keys = list.keys.map(k => k.name).sort().slice(-n);
    const out = [];
    for (const k of keys.reverse()) { try { out.push(...JSON.parse(await env.PX.get(k) || "[]").reverse()); } catch {} }
    return json({ signals: out }, 200, { "Cache-Control": "no-store" });
  }
  if (request.method !== "POST") return json({ error: "use GET or POST" }, 405);
  // ATAS's webhook alert may wrap the script's alert text: accept a JSON body, or {message|text|Message: "<json>"}, or the JSON text itself
  const raw = await request.text();
  let b = null;
  try { b = JSON.parse(raw); } catch {}
  for (const k of ["message", "Message", "text", "Text", "alert", "body"]) {
    if (b && typeof b[k] === "string") { try { const inner = JSON.parse(b[k]); if (inner && typeof inner === "object") { b = inner; break; } } catch {} }
  }
  if (!b || typeof b !== "object") { const m = raw.match(/\{[\s\S]*\}/); if (m) { try { b = JSON.parse(m[0]); } catch {} } }
  if (!b || typeof b !== "object") b = { note: raw.slice(0, 120), kind: "entry" };
  if (!b.day && b.date) b.day = b.date;
  if (!b.day) b.day = new Date(Date.now() - 5 * 3600e3).toISOString().slice(0, 10);   // New York date (close enough in trading hours)
  if (typeof b.side === "string") { const sd = b.side.toLowerCase(); if (sd === "exit") { b.kind = "exit"; } else b.side = sd; }
  if (!sigDayOk(b.day)) return json({ error: "bad day" }, 400);
  const num = v => (v == null || v === "" || !isFinite(+v)) ? null : Math.round(+v * 10000) / 10000;
  const txt = (v, n) => String(v ?? "").slice(0, n);
  const sig = {
    id: Math.random().toString(36).slice(2, 10), at: new Date().toISOString(),
    strategy: txt(b.strategy, 24), kind: b.kind === "exit" ? "exit" : "entry", side: b.side === "short" ? "short" : "long",
    symbol: txt(b.symbol, 12).toUpperCase(), day: b.day, time: txt(b.time, 8),
    price: num(b.price), stop: num(b.stop), target: num(b.target), r: num(b.r), level: txt(b.level, 24), note: txt(b.note, 120),
  };
  const key = `sig:${ch}:${b.day}`;
  let day = []; try { day = JSON.parse(await env.PX.get(key) || "[]"); } catch {}
  // the same signal sent twice (e.g. after an ATAS reload) is kept once
  if (day.some(x => x.strategy === sig.strategy && x.kind === sig.kind && x.time === sig.time && x.side === sig.side)) return json({ ok: true, duplicate: true });
  if (day.length >= SIG_MAX_DAY) return json({ error: "too many signals today" }, 429);
  day.push(sig);
  await env.PX.put(key, JSON.stringify(day), { expirationTtl: 45 * 86400 });
  if (b.notify) {
    const f = v => v == null ? "" : String(v);
    const title = sig.kind === "entry" ? `${sig.side === "long" ? "▲ LONG" : "▼ SHORT"} ${sig.symbol} · ${sig.strategy}` : `EXIT ${sig.symbol} · ${sig.strategy}${sig.r != null ? ` · ${sig.r}R` : ""}`;
    const body = sig.kind === "entry" ? `${sig.time} NY at ${f(sig.price)}${sig.stop != null ? ` · stop ${sig.stop}` : ""}${sig.target != null ? ` · target ${sig.target}` : ""}${sig.level ? ` · ${sig.level}` : ""}`
                                      : `${sig.time} NY at ${f(sig.price)}`;
    try { await fetch(`https://ntfy.sh/${ch}`, { method: "POST", body, headers: { Title: title, Priority: sig.kind === "entry" ? "high" : "default" } }); } catch {}
  }
  return json({ ok: true, signal: sig });
}

// ------------------------------------------------------------------ price alerts
const PX_KEY = "alerts", PX_MAX = 2000, PX_PER_TOPIC = 40;
const topicOk = t => typeof t === "string" && /^[a-z0-9_-]{12,64}$/.test(t);
async function pxLoad(env) { try { return JSON.parse(await env.PX.get(PX_KEY) || "[]"); } catch { return []; } }
async function priceAlerts(request, url, env) {
  if (!env.PX) return json({ error: "Price alerts aren't set up on the Worker yet (no PX storage)." }, 501);
  const op = url.searchParams.get("px");
  if (op === "list") {
    const topic = url.searchParams.get("topic");
    if (!topicOk(topic)) return json({ error: "bad channel" }, 400);
    return json({ alerts: (await pxLoad(env)).filter(a => a.topic === topic) });
  }
  if (request.method !== "POST") return json({ error: "use POST" }, 405);
  let b; try { b = await request.json(); } catch { return json({ error: "bad body" }, 400); }
  if (!topicOk(b.topic)) return json({ error: "bad channel" }, 400);
  const all = await pxLoad(env);
  if (op === "del") {
    const left = all.filter(a => !(a.topic === b.topic && (b.id === "*" || a.id === b.id)));
    await env.PX.put(PX_KEY, JSON.stringify(left));
    return json({ ok: true });
  }
  if (op === "add") {
    let sym = String(b.sym || "").toUpperCase().replace(/\./g, "-");
    const coin = isStock(sym) ? null : coinOf(sym);
    if (coin) sym = `${coin}-USD`;
    const level = +b.level;
    if (!isStock(sym) && !coin) return json({ error: "Only S&P 500 stocks and the app's coins." }, 400);
    if (!(level > 0)) return json({ error: "bad level" }, 400);
    if (all.length >= PX_MAX) return json({ error: "Too many alerts on the server right now." }, 429);
    if (all.filter(a => a.topic === b.topic).length >= PX_PER_TOPIC) return json({ error: `Up to ${PX_PER_TOPIC} alerts per channel.` }, 429);
    const a = { id: Math.random().toString(36).slice(2, 10), topic: b.topic, sym, level, dir: b.dir === "below" ? "below" : "above",
                note: String(b.note || "").slice(0, 80), created: new Date().toISOString() };
    all.push(a);
    await env.PX.put(PX_KEY, JSON.stringify(all));
    return json({ ok: true, alert: a });
  }
  return json({ error: "unknown" }, 400);
}
async function checkPriceAlerts(env) {
  if (!env.PX) return;
  const all = await pxLoad(env);
  if (!all.length) return;
  const stocks = [...new Set(all.filter(a => !a.sym.endsWith("-USD")).map(a => a.sym))];
  const coins = [...new Set(all.filter(a => a.sym.endsWith("-USD")).map(a => a.sym.replace(/-USD$/, "")))];
  const px = {};
  try { if (stocks.length && env.ALPACA_KEY_ID) Object.assign(px, await stockQuotes(stocks, env)); } catch {}
  try { if (coins.length) Object.assign(px, await coinQuotes(coins)); } catch {}
  const keep = [];
  for (const a of all) {
    const p = px[a.sym]?.[0];
    const hit = p != null && (a.dir === "above" ? p >= a.level : p <= a.level);
    if (!hit) { keep.push(a); continue; }
    const name = a.sym.replace(/-USD$/, "");
    try {
      await fetch(`https://ntfy.sh/${a.topic}`, { method: "POST", body: `${name} is ${a.dir} ${a.level}: last ${p}${a.note ? ` · ${a.note}` : ""}`,
        headers: { Title: `${name} ${a.dir === "above" ? "▲" : "▼"} ${a.level}`, Tags: a.dir === "above" ? "chart_with_upwards_trend" : "chart_with_downwards_trend",
                   Click: `https://thejackwar.github.io/signal-desk/#terminal-${a.sym}` } });
    } catch { keep.push(a); }
  }
  if (keep.length !== all.length) await env.PX.put(PX_KEY, JSON.stringify(keep));
}

// ---------------------------------------------------------------- bar replay (docs/replay.html)
// tf: [days of history before start, days after start]; sized to stay under one Alpaca page (10,000 bars)
// 1Min (trade replay in the Trade Journal app): just the start day itself, 4:00-20:00 New York.
const REPLAY = { "1Day": [400, 3650], "1Hour": [30, 365], "15Min": [8, 90], "5Min": [4, 30], "1Min": [0, 1] };
async function replayBars(q, env, ctx) {
  let sym = (q.get("replay") || "").trim().toUpperCase().replace(/\./g, "-");
  if (["SPX", "^SPX", "^GSPC"].includes(sym)) sym = "SPY";
  const coin = isStock(sym) ? null : coinOf(sym);
  if (coin && coin !== "BTC") return json({ error: `${coin}: only bitcoin (BTC) is available for crypto so far.` }, 400);
  // Replay also takes any US ticker outside the S&P 500 list (e.g. SNDK); Alpaca answers with no bars if it doesn't exist.
  if (!coin && !isStock(sym) && !/^[A-Z]{1,5}(-[A-Z])?$/.test(sym)) return json({ error: `${sym || "No ticker"}: not a US stock ticker (or BTC).` }, 400);
  if (!coin && (!env.ALPACA_KEY_ID || !env.ALPACA_SECRET_KEY)) return json({ error: "The Alpaca keys are not set on the Worker." }, 500);
  const tf = REPLAY[q.get("tf")] ? q.get("tf") : "1Day";
  const day = (q.get("start") || "").slice(0, 10);
  const start = Date.parse(day + "T00:00:00Z");
  if (!/^\d{4}-\d{2}-\d{2}$/.test(day) || !isFinite(start)) return json({ error: "Add a start date (start=YYYY-MM-DD)." }, 400);
  const now = Date.now() - LAG;                      // Algo Trader Plus: real-time SIP
  if (start > now) return json({ error: "The start date is in the future." }, 400);
  const [back, fwd] = REPLAY[tf];
  const from = Math.max(Date.UTC(2016, 0, 1), start - back * DAY), to = Math.min(now, start + fwd * DAY);
  const past = to < now - DAY;
  const cache = typeof caches !== "undefined" ? caches.default : null;
  const key = new Request(`https://trendlines.cache/replay/${coin ? coin + "-USD" : sym}/${tf}/${day}${past ? "" : "/" + Math.floor(now / 60e3)}`);
  if (cache) { const hit = await cache.match(key).catch(() => null); if (hit) return hit; }
  if (coin) {
    // Binance coin/USDT, around the clock, times in UTC (Binance history starts in August 2017)
    try {
      const iv = { "1Day": "1d", "1Hour": "1h", "15Min": "15m", "5Min": "5m", "1Min": "1m" }[tf];
      const bars = await binanceRange(coin, iv, Math.max(from, Date.UTC(2017, 7, 17)), Math.min(to, Date.now()));
      if (bars.length < 5) return json({ error: `No ${tf} candles for ${coin} around ${day}.` }, 404);
      const res = json({ symbol: `${coin}-USD`, market: "crypto", tf, start: day, end: new Date(to).toISOString(), source: `Binance ${coin}/USDT`, bars },
        200, { "Cache-Control": `max-age=${past ? 86400 : 60}` });
      if (cache) ctx?.waitUntil?.(cache.put(key, res.clone()));
      return res;
    } catch (e) {
      return json({ error: String(e.message || e) }, 502);
    }
  }
  try {
    const raw = await fetchSeries(sym.replace(/-/g, "."), tf, from, to, env);
    const intraday = tf !== "1Day";
    const bars = [];
    for (const b of raw) {
      if (intraday) { const m = Math.floor((nyWall(b.t) % 86400) / 60); if (m < 240 || m >= 1200) continue; }
      bars.push([Math.floor(Date.parse(b.t) / 1000), b.o, b.h, b.l, b.c, b.v]);
    }
    if (bars.length < 5) return json({ error: `No ${tf} candles for ${sym} around ${day}.` }, 404);
    const res = json({ symbol: sym, tf, start: day, end: new Date(to).toISOString(), source: "Alpaca (all US exchanges, SIP)", bars },
      200, { "Cache-Control": `max-age=${past ? 86400 : 60}` });
    if (cache) ctx?.waitUntil?.(cache.put(key, res.clone()));
    return res;
  } catch (e) {
    return json({ error: String(e.message || e) }, 502);
  }
}

// Binance candles between two times (ms), oldest first, 1000 per request: [t (s), o, h, l, c, coin volume]
async function binanceRange(coin, interval, from, to) {
  const rows = [];
  let start = from;
  for (let page = 0; page < 40 && start < to; page++) {
    const q = new URLSearchParams({ symbol: `${coin}USDT`, interval, startTime: String(start), endTime: String(to), limit: "1000" });
    const js = await getJson(`${BINANCE}?${q}`, `Binance ${interval}`);
    if (!Array.isArray(js) || !js.length) break;
    rows.push(...js);
    if (js.length < 1000) break;
    start = js[js.length - 1][0] + 1;
  }
  return rows.map(k => [Math.floor(k[0] / 1000), +k[1], +k[2], +k[3], +k[4], +k[5]]);
}

// ---------------------------------------------------------------- order flow (chart CVD, big trades)
// GET /?of=SNDK&from=<ms>&to=<ms>[&pt=][&lim=4000][&big=100000] (see the top of this file).
// Each trade is compared with the national best bid/offer (NBBO) standing when it printed, as ATAS does with dxFeed:
//   at or above the ask = buy, at or below the bid = sell ("At": the aggressive trades, what ATAS counts);
//   inside the spread: above the midpoint = buy, below = sell, exactly at it = same side as the last price change ("In").
// Skipped, as in engine/vwap_cvd.py: auction/cross prints (the opening cross has no buyer or seller side), average-price,
// out-of-sequence and derivatively-priced prints. Off-exchange prints (dark pools, wholesalers) are counted.
// Big trades: prints of the same side within 1 ms of each other are joined (one sweep across exchanges), kept when worth >= big $.
// One page of trades per call keeps the Worker within its CPU budget; the chart asks again with `pt` until there are no more.
const OF_SKIP = new Set("W Z 4 7 9 C G H P T U V O Q X 5 6 M".split(" "));
// RFC 3339 with nanoseconds -> milliseconds since 1970, sub-millisecond part kept as a fraction
function tMs(s) {
  const m = /^(.{19})(?:\.(\d+))?(.*)$/.exec(s);
  if (!m) return Date.parse(s);
  return Date.parse(m[1] + (m[3] || "Z")) + (m[2] ? Number("0." + m[2]) * 1000 : 0);
}
async function alpacaJson(kind, params, env) {
  params = { ...params };
  if (params.feed === "sip") {
    if (/snapshot/.test(kind)) params.feed = SNAP_FEED;
    else if (LAG) {                                    // trades / quotes: SIP only up to LAG ago on the free plan
      const end = sipEnd(params.end ? Date.parse(params.end) : Date.now());
      if (params.start && Date.parse(params.start) >= end) return { [kind]: {}, next_page_token: null };
      params.end = new Date(end).toISOString();
    }
  }
  const headers = { "APCA-API-KEY-ID": env.ALPACA_KEY_ID, "APCA-API-SECRET-KEY": env.ALPACA_SECRET_KEY };
  let r;
  for (let tries = 0; tries < 4; tries++) {
    r = await fetch(`https://data.alpaca.markets/v2/stocks/${kind}?${new URLSearchParams(params)}`, { headers });
    if (r.status !== 429 && r.status < 500) break;
    await new Promise(ok => setTimeout(ok, 800 * (tries + 1)));
  }
  if (!r.ok) throw new Error(`Alpaca ${kind}: HTTP ${r.status} ${(await r.text()).slice(0, 200)}`);
  return r.json();
}
async function orderFlow(q, env, ctx) {
  let sym = (q.get("of") || "").trim().toUpperCase().replace(/\./g, "-");
  if (["SPX", "^SPX", "^GSPC"].includes(sym)) sym = "SPY";
  if (!isStock(sym)) return json({ error: `${sym || "No ticker"}: order flow is available for S&P 500 stocks and SPY.` }, 400);
  if (!env.ALPACA_KEY_ID || !env.ALPACA_SECRET_KEY) return json({ error: "The Alpaca keys are not set on the Worker." }, 500);
  const now = Date.now(), from = +q.get("from"), to = Math.min(+q.get("to") || now, now);
  if (!(from > 0) || !(to > from) || to - from > 20 * 3600e3) return json({ error: "Give from and to (milliseconds, at most 20 hours apart)." }, 400);
  const lim = Math.min(10000, Math.max(500, Math.round(+q.get("lim") || 4000)));
  const big = Math.max(0, +q.get("big") || 100000), pt = q.get("pt") || "";
  const settled = to < now - 120e3;                        // a finished stretch never changes: cache it for the day
  const cache = typeof caches !== "undefined" ? caches.default : null;
  const key = new Request(`https://trendlines.cache/of/${sym}/${from}/${to}/${lim}/${big}/${encodeURIComponent(pt)}`);
  if (cache && settled) { const hit = await cache.match(key).catch(() => null); if (hit) return hit; }
  const aSym = sym.replace(/-/g, "."), iso = ms => new Date(ms).toISOString();
  try {
    const tp = { symbols: aSym, start: iso(from), end: iso(to), limit: String(lim), feed: "sip", sort: "asc" };
    if (pt) tp.page_token = pt;
    const tj = await alpacaJson("trades", tp, env);
    const trades = (tj.trades || {})[aSym] || [], next = tj.next_page_token || null;
    const out = { sym, off: null, n: trades.length, last: trades.length ? trades[trades.length - 1].t : null, pt: next, m: {}, big: [] };
    if (trades.length) {
      const t0 = tMs(trades[0].t), t1 = tMs(trades[trades.length - 1].t);
      // the quotes standing at each trade: from a few seconds before the first one to the last one (a few pages at most)
      const qt = [], qb = [], qa = [];
      const qp = { symbols: aSym, start: iso(Math.floor(t0) - 5000), end: iso(Math.ceil(t1) + 1), limit: "10000", feed: "sip", sort: "asc" };
      for (let page = 0; page < 8; page++) {
        const qj = await alpacaJson("quotes", qp, env);
        for (const x of (qj.quotes || {})[aSym] || []) {
          if (x.bp > 0 && x.ap > 0 && x.ap >= x.bp) { qt.push(tMs(x.t)); qb.push(x.bp); qa.push(x.ap); }
        }
        if (!qj.next_page_token) break;
        qp.page_token = qj.next_page_token;
      }
      const off = Math.round((nyWall(trades[0].t) - Math.floor(t0 / 1000)) / 60) * 60;   // New York offset, seconds
      out.off = off;
      const M = out.m, rnd = x => Math.round(x);
      let j = -1, lastP = null, tick = 0, run = null;
      const flush = () => {
        if (run && run.pv >= big) out.big.push([Math.round((run.t / 1000 + off) * 1000) / 1000, +(run.pv / run.s).toFixed(4), run.s, run.side]);
        run = null;
      };
      for (const tr of trades) {
        const c = tr.c || [];
        if (c.some(x => OF_SKIP.has(x))) continue;
        const t = tMs(tr.t), p = tr.p, s = tr.s;
        if (lastP !== null && p !== lastP) tick = p > lastP ? 1 : -1;
        lastP = p;
        while (j + 1 < qt.length && qt[j + 1] <= t) j++;
        const mk = Math.floor((t / 1000 + off) / 60) * 60;
        const row = M[mk] || (M[mk] = [0, 0, 0, 0, 0]);
        row[4] += s;
        let side = 0, at = false;
        if (j >= 0) {
          const b = qb[j], a = qa[j];
          if (p >= a) { side = 1; at = true; }
          else if (p <= b) { side = -1; at = true; }
          else { const mid = (a + b) / 2; side = p > mid ? 1 : p < mid ? -1 : tick; }
        } else side = tick;                                      // no quote yet (rare): the tick rule
        if (side > 0) row[at ? 0 : 2] += s; else if (side < 0) row[at ? 1 : 3] += s;
        if (side && run && run.side === side && t - run.tl <= 1) { run.pv += p * s; run.s += s; run.tl = t; }
        else { flush(); if (side) run = { t, tl: t, pv: p * s, s, side }; }
      }
      flush();
      for (const k in M) M[k] = M[k].map(rnd);
    }
    const res = json(out, 200, { "Cache-Control": settled ? "max-age=86400" : "max-age=2" });
    if (cache && settled) ctx?.waitUntil?.(cache.put(key, res.clone()));
    return res;
  } catch (e) {
    return json({ error: String(e.message || e) }, 502);
  }
}

// ------------------------------------------------------------------ live tape (the Live Flow page, flow.html)
// GET /?tape=NVDA[&since=<RFC 3339 of the last trade the page has>][&bars=1]
//   -> { sym, now, off, quote: { bp, bs, ap, as, t }, prev_close, trades: [[ms, price, size, side, at]], last,
//        bars?: { date, rows: [[time, o, h, l, c, v, vw]] } }
// Every SIP trade after `since` (at most the last 2 minutes; default the last 15 seconds), each split into buy (1) or
// sell (-1) by the NBBO standing when it printed - the same rule as orderFlow (at = hit the bid / lifted the ask).
// bars=1 adds the 1-minute candles of the latest session (pre-market included), times New York wall clock as if UTC.
function classifyTrades(trades, qt, qb, qa) {
  // trades: [{t (ms), p, s, c}] sorted; qt/qb/qa: quote times (ms), bids, asks, sorted. Returns [[t, p, s, side, at]].
  const out = [];
  let j = -1, lastP = null, tick = 0;
  for (const tr of trades) {
    if ((tr.c || []).some(x => OF_SKIP.has(x))) continue;
    const t = tr.t, p = tr.p;
    if (lastP !== null && p !== lastP) tick = p > lastP ? 1 : -1;
    lastP = p;
    while (j + 1 < qt.length && qt[j + 1] <= t) j++;
    let side = tick, at = 0;
    if (j >= 0) {
      const b = qb[j], a = qa[j];
      if (p >= a) { side = 1; at = 1; }
      else if (p <= b) { side = -1; at = 1; }
      else { const mid = (a + b) / 2; side = p > mid ? 1 : p < mid ? -1 : tick; }
    }
    out.push([Math.round(t * 1000) / 1000, p, tr.s, side, at]);
  }
  return out;
}
async function liveTape(q, env) {
  let sym = (q.get("tape") || "").trim().toUpperCase().replace(/\./g, "-");
  if (["SPX", "^SPX", "^GSPC"].includes(sym)) sym = "SPY";
  if (!isStock(sym)) return json({ error: `${sym || "No ticker"}: live flow is available for S&P 500 stocks and SPY (and crypto on the page itself).` }, 400);
  if (!env.ALPACA_KEY_ID || !env.ALPACA_SECRET_KEY) return json({ error: "The Alpaca keys are not set on the Worker." }, 500);
  const aSym = sym.replace(/-/g, "."), now = Date.now(), iso = ms => new Date(ms).toISOString();
  const sinceRaw = q.get("since") || "";
  let since = sinceRaw ? tMs(sinceRaw) : now - 15e3;
  if (!(since > 0) || since < now - 120e3) since = now - 120e3;
  try {
    const wantBars = q.get("bars") === "1";
    const [snap, tj, mins] = await Promise.all([
      alpacaJson(`${encodeURIComponent(aSym)}/snapshot`, { feed: "sip" }, env),
      alpacaJson("trades", { symbols: aSym, start: sinceRaw && since >= now - 120e3 ? sinceRaw : iso(since), limit: "10000", feed: "sip", sort: "asc" }, env),
      wantBars ? fetchSeries(aSym, "1Min", now - 4.5 * DAY, now, env) : null,
    ]);
    const raw = ((tj.trades || {})[aSym] || []).map(x => ({ t: tMs(x.t), p: x.p, s: x.s, c: x.c, iso: x.t }))
      .filter(x => x.t > since);
    const qu = snap.latestQuote || {};
    const out = { sym, now, off: Math.round((nyWall(iso(now)) - Math.floor(now / 1000)) / 60) * 60,
      quote: { bp: qu.bp, bs: qu.bs, ap: qu.ap, as: qu.as, t: qu.t },
      prev_close: snap.prevDailyBar?.c ?? null, trades: [], last: raw.length ? raw[raw.length - 1].iso : (sinceRaw || iso(since)),
      more: !!tj.next_page_token };
    if (raw.length) {
      const qt = [], qb = [], qa = [];
      const qp = { symbols: aSym, start: iso(Math.floor(raw[0].t) - 3000), end: iso(Math.ceil(raw[raw.length - 1].t) + 1), limit: "10000", feed: "sip", sort: "asc" };
      for (let page = 0; page < 4; page++) {
        const qj = await alpacaJson("quotes", qp, env);
        for (const x of (qj.quotes || {})[aSym] || []) if (x.bp > 0 && x.ap > 0 && x.ap >= x.bp) { qt.push(tMs(x.t)); qb.push(x.bp); qa.push(x.ap); }
        if (!qj.next_page_token) break;
        qp.page_token = qj.next_page_token;
      }
      out.trades = classifyTrades(raw, qt, qb, qa);
    }
    if (mins && mins.length) {
      const rows = mins.map(b => [nyWall(b.t), b.o, b.h, b.l, b.c, b.v, b.vw]);
      const date = new Date(rows[rows.length - 1][0] * 1000).toISOString().slice(0, 10);
      out.bars = { date, rows: rows.filter(r => new Date(r[0] * 1000).toISOString().slice(0, 10) === date) };
      // the previous regular session (9:30-16:00 New York) for the daily lines: open, high, low, close
      let pd = null;
      for (const r of rows) {
        const d = new Date(r[0] * 1000).toISOString().slice(0, 10), m = Math.floor((r[0] % 86400) / 60);
        if (d >= date || m < 570 || m >= 960) continue;
        if (!pd || pd.date !== d) pd = { date: d, o: r[1], h: r[2], l: r[3], c: r[4] };
        else { pd.h = Math.max(pd.h, r[2]); pd.l = Math.min(pd.l, r[3]); pd.c = r[4]; }
      }
      out.prev = pd;
    }
    return json(out, 200, { "Cache-Control": "no-store" });
  } catch (e) {
    return json({ error: String(e.message || e) }, 502);
  }
}

// ------------------------------------------------------------------ live ticker (the Terminal, one stock)
// GET /?live=NVDA  ->  everything the Terminal shows on one stock, as fresh as Alpaca has it (Algo Trader Plus):
//   { sym, at, session: "pre"|"open"|"after"|"closed", date,
//     px, prev, chg, bid, ask, bid_size, ask_size, last_t,
//     day: { open, high, low, vwap, vwap_sd, or5: [hi, lo], or15, or30, pm: [hi, lo, vol] },
//     flow:    the same fields as docs/data/terminal/flow.json "flow" (vol, avg_vol, rel_vol, buy_pct, buy_vol,
//              sell_vol, intra_date, buckets, px, chg) plus recent: buying share of the last 15 minutes,
//     options: the same fields as flow.json "options" (volume, put/call, at-the-money IV, expected move, busiest and
//              unusual contracts, by expiry), options_at: when they were built,
//     news:    [{ id, title, link, source, time, summary, tickers }] the latest Alpaca (Benzinga) headlines }
// Buying share: each 1-minute bar's volume split by where it closed in its range (the same estimate as
// engine/terminal_flow.py, on 1-minute instead of 5-minute bars). Exact bid/ask flow is the chart's ?of= route.
// Cached: the whole answer 3 seconds, options 60 seconds (10 minutes when the market is shut), news 30 seconds,
// daily bars and open interest for the day.
const LIVE_BAND = 0.25, LIVE_DAYS = 45;
const TRADING_HOSTS = ["https://api.alpaca.markets", "https://paper-api.alpaca.markets"];
const r2 = (x, n = 2) => x == null || !isFinite(x) ? null : +(+x).toFixed(n);
function clvShare(o, h, l, c) {
  const rng = h - l;
  if (rng > 0) return Math.min(Math.max((c - l) / rng, 0), 1);
  return c > o ? 1 : c < o ? 0 : 0.5;
}
// cache helper: the value of fn() kept for ttl seconds under name
async function kept(cache, name, ttl, fn, ctx) {
  const key = new Request(`https://trendlines.cache/live/${name}`);
  if (cache) { const hit = await cache.match(key).catch(() => null); if (hit) return hit.json(); }
  const v = await fn();
  if (cache) ctx?.waitUntil?.(cache.put(key, new Response(JSON.stringify(v), { headers: { "Content-Type": "application/json", "Cache-Control": `max-age=${ttl}` } })));
  return v;
}
async function liveOI(aSym, lo, hi, today, env) {
  const headers = { "APCA-API-KEY-ID": env.ALPACA_KEY_ID, "APCA-API-SECRET-KEY": env.ALPACA_SECRET_KEY };
  const until = iso(new Date(Date.parse(today) + LIVE_DAYS * DAY));
  let last;
  for (const base of TRADING_HOSTS) {
    try {
      const out = {};
      const params = new URLSearchParams({ underlying_symbols: aSym, status: "active", limit: "10000",
        expiration_date_gte: today, expiration_date_lte: until, strike_price_gte: lo.toFixed(0), strike_price_lte: hi.toFixed(0) });
      for (let page = 0; page < 5; page++) {
        const r = await fetch(`${base}/v2/options/contracts?${params}`, { headers });
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        const js = await r.json();
        for (const c of js.option_contracts || []) { const oi = +c.open_interest || 0; if (oi > 0) out[c.symbol] = oi; }
        if (!js.next_page_token) break;
        params.set("page_token", js.next_page_token);
      }
      return out;
    } catch (e) { last = e; }
  }
  throw new Error(`open interest: ${last?.message || last}`);
}
async function liveOptions(aSym, spot, today, env, cache, ctx) {
  const lo = spot * (1 - LIVE_BAND), hi = spot * (1 + LIVE_BAND);
  const headers = { "APCA-API-KEY-ID": env.ALPACA_KEY_ID, "APCA-API-SECRET-KEY": env.ALPACA_SECRET_KEY };
  const oi = await kept(cache, `oi/${aSym}/${today}`, 6 * 3600, () => liveOI(aSym, lo, hi, today, env), ctx).catch(() => ({}));
  const params = new URLSearchParams({ feed: OPT_FEED, limit: "1000", expiration_date_gte: today,
    expiration_date_lte: iso(new Date(Date.parse(today) + LIVE_DAYS * DAY)), strike_price_gte: lo.toFixed(0), strike_price_lte: hi.toFixed(0) });
  const rows = [];
  for (let page = 0; page < 15; page++) {
    const r = await fetch(`${OPT_SNAP}${encodeURIComponent(aSym)}?${params}`, { headers });
    if (!r.ok) throw new Error(`Alpaca options: HTTP ${r.status}`);
    const js = await r.json();
    for (const [occ, s] of Object.entries(js.snapshots || {})) {
      const t = occ.slice(-15), bar = s.dailyBar || s.prevDailyBar || {}, q = s.latestQuote || {};
      const mid = ((+q.bp || 0) + (+q.ap || 0)) / 2;
      rows.push({ exp: `20${t.slice(0, 2)}-${t.slice(2, 4)}-${t.slice(4, 6)}`, type: t[6], strike: +t.slice(7) / 1000,
        oi: oi[occ] || 0, vol: +bar.v || 0, px: +(bar.vw || bar.c || mid || 0), iv: s.impliedVolatility ?? null });
    }
    if (!js.next_page_token) break;
    params.set("page_token", js.next_page_token);
  }
  return optionStats(rows, spot, today);
}
// engine/terminal_flow.py options_stats, in JavaScript (vol_vs_usual is left to the page: it has the past days)
function optionStats(rows, spot, today) {
  const sum = (f, t) => rows.reduce((a, c) => a + (c.type === t ? f(c) : 0), 0);
  const cv = sum(c => c.vol, "C"), pv = sum(c => c.vol, "P"), coi = sum(c => c.oi, "C"), poi = sum(c => c.oi, "P");
  const out = { call_vol: Math.round(cv), put_vol: Math.round(pv), call_oi: Math.round(coi), put_oi: Math.round(poi),
    pc_vol: cv ? r2(pv / cv) : null, pc_oi: coi ? r2(poi / coi) : null,
    call_prem: Math.round(sum(c => c.vol * c.px * 100, "C")), put_prem: Math.round(sum(c => c.vol * c.px * 100, "P")), vol_vs_usual: null };
  const days = e => Math.round((Date.parse(e) - Date.parse(today)) / DAY);
  const exps = [...new Set(rows.filter(c => days(c.exp) >= 7).map(c => c.exp))].sort();
  if (exps.length) {
    const e = exps[0], near = rows.filter(c => c.exp === e && c.iv && c.iv > 0.01 && c.iv < 5);
    if (near.length) {
      const k = [...new Set(near.map(c => c.strike))].reduce((a, b) => Math.abs(b - spot) < Math.abs(a - spot) ? b : a);
      const ivs = near.filter(c => c.strike === k).map(c => c.iv), m = ivs.reduce((a, b) => a + b, 0) / ivs.length;
      out.atm_iv = r2(m * 100, 1); out.atm_exp = e;
      out.exp_move = r2(m * Math.sqrt(Math.max(days(e), 1) / 365) * 100, 1);
    }
  }
  const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const lbl = c => `${c.exp.slice(8, 10)} ${MON[+c.exp.slice(5, 7) - 1]} ${+c.strike}${c.type}`;
  const live = rows.filter(c => c.vol > 0);
  out.top = [...live].sort((a, b) => b.vol - a.vol).slice(0, 8)
    .map(c => [lbl(c), Math.round(c.vol), Math.round(c.oi), r2(c.px), Math.round(c.vol * c.px * 100), r2((c.iv || 0) * 100, 0)]);
  out.unusual = live.filter(c => c.vol >= 300 && c.vol >= 1.5 * Math.max(c.oi, 1) && c.vol * c.px * 100 >= 50000)
    .sort((a, b) => b.vol * b.px - a.vol * a.px).slice(0, 8)
    .map(c => [lbl(c), Math.round(c.vol), Math.round(c.oi), r2(c.px), Math.round(c.vol * c.px * 100), r2(c.vol / Math.max(c.oi, 1), 1)]);
  const be = {};
  for (const c of rows) { const x = be[c.exp] || (be[c.exp] = [0, 0]); x[c.type === "C" ? 0 : 1] += Math.round(c.vol); }
  out.by_exp = Object.keys(be).sort().slice(0, 6).map(e => [e, be[e][0], be[e][1]]);
  return out;
}
async function liveNews(aSym, env) {
  const headers = { "APCA-API-KEY-ID": env.ALPACA_KEY_ID, "APCA-API-SECRET-KEY": env.ALPACA_SECRET_KEY };
  const r = await fetch(`https://data.alpaca.markets/v1beta1/news?${new URLSearchParams({ symbols: aSym, limit: "15", sort: "desc" })}`, { headers });
  if (!r.ok) throw new Error(`Alpaca news: HTTP ${r.status}`);
  const js = await r.json();
  return (js.news || []).map(n => ({ id: `alp${n.id}`, title: n.headline || "", link: n.url || "",
    source: n.source ? n.source[0].toUpperCase() + n.source.slice(1) : "Alpaca",
    time: (n.created_at || "").slice(0, 16) + "Z", summary: (n.summary || "").slice(0, 400),
    tickers: (n.symbols || []).map(s => s.replace(/\./g, "-")) })).filter(n => n.title);
}
// the live numbers from a snapshot, today's 1-minute bars and the daily bars (pure: tested in tests/worker/test_live.mjs)
function liveCalc(snap, mins, daily, nowMs) {
  const nowNy = nyWall(new Date(nowMs).toISOString()), today = new Date(nowNy * 1000).toISOString().slice(0, 10);
  const wd = new Date(nowNy * 1000).getUTCDay(), mNow = Math.floor((nowNy % 86400) / 60);
  const session = wd === 0 || wd === 6 ? "closed" : mNow >= 240 && mNow < 570 ? "pre" : mNow >= 570 && mNow < 960 ? "open" : mNow >= 960 && mNow < 1200 ? "after" : "closed";
  const B = mins.map(b => { const w = nyWall(b.t); return { w, d: new Date(w * 1000).toISOString().slice(0, 10), m: Math.floor((w % 86400) / 60), o: b.o, h: b.h, l: b.l, c: b.c, v: b.v, vw: b.vw ?? (b.h + b.l + b.c) / 3 }; });
  const reg = b => b.m >= 570 && b.m < 960;
  // the session to read: today once it has opened, otherwise the last one with regular-hours bars
  const regDates = [...new Set(B.filter(reg).map(b => b.d))].sort();
  const date = regDates.includes(today) ? today : regDates[regDates.length - 1] || today;
  const R = B.filter(b => b.d === date && reg(b) && b.v > 0);
  const P = B.filter(b => b.d === today && b.m >= 240 && b.m < 570 && b.v > 0);
  const lt = snap?.latestTrade, lq = snap?.latestQuote;
  const px = lt?.p ?? snap?.minuteBar?.c ?? snap?.dailyBar?.c ?? (R.length ? R[R.length - 1].c : null);
  const nyDay = t => t ? new Date(nyWall(t) * 1000).toISOString().slice(0, 10) : "";
  const tLast = lt?.t || snap?.minuteBar?.t;
  const prev = snap?.dailyBar && tLast && nyDay(tLast) > nyDay(snap.dailyBar.t) ? snap.dailyBar.c : snap?.prevDailyBar?.c ?? null;
  const out = { at: new Date(nowMs).toISOString(), session, date, px: r2(px, 4), prev: r2(prev, 4), chg: prev && px ? r2((px / prev - 1) * 100) : null,
    bid: lq?.bp ?? null, ask: lq?.ap ?? null, bid_size: lq?.bs ?? null, ask_size: lq?.as ?? null, last_t: tLast || null };
  // the day: range, VWAP (and its 1 standard deviation), opening ranges, pre-market
  const day = {};
  if (R.length) {
    const V = R.reduce((a, b) => a + b.v, 0), vw = R.reduce((a, b) => a + b.vw * b.v, 0) / V;
    day.open = R[0].o; day.high = Math.max(...R.map(b => b.h)); day.low = Math.min(...R.map(b => b.l));
    day.vwap = r2(vw, 4); day.vwap_sd = r2(Math.sqrt(R.reduce((a, b) => a + b.v * (b.vw - vw) ** 2, 0) / V), 4);
    for (const n of [5, 15, 30]) { const x = R.filter(b => b.m < 570 + n); if (x.length && (R[R.length - 1].m >= 570 + n - 1 || date < today)) day["or" + n] = [Math.max(...x.map(b => b.h)), Math.min(...x.map(b => b.l))]; }
  }
  if (P.length) day.pm = [Math.max(...P.map(b => b.h)), Math.min(...P.map(b => b.l)), P.reduce((a, b) => a + b.v, 0)];
  out.day = day;
  // flow: the fields of flow.json, for the session being read
  const flow = { px: out.px, chg: out.chg };
  const D = (daily || []).map(b => ({ d: new Date(nyWall(b.t) * 1000).toISOString().slice(0, 10), v: b.v }));
  const before = D.filter(b => b.d < date).slice(-20);
  const avg = before.length ? before.reduce((a, b) => a + b.v, 0) / before.length : null;
  const dBar = D.find(b => b.d === date);
  const vol = date === today && snap?.dailyBar && nyDay(snap.dailyBar.t) === today ? snap.dailyBar.v : dBar ? dBar.v : R.reduce((a, b) => a + b.v, 0);
  const progress = session === "open" && date === today ? Math.max((mNow - 570) / 390, 0.05) : 1;
  flow.vol = Math.round(vol); flow.avg_vol = avg ? Math.round(avg) : null; flow.rel_vol = avg ? r2(vol / (avg * progress)) : null;
  if (R.length) {
    let buy = 0, tot = 0; const bk = {};
    for (const b of R) {
      const s = clvShare(b.o, b.h, b.l, b.c); buy += s * b.v; tot += b.v;
      const k = `${String(Math.floor(b.m / 60)).padStart(2, "0")}:${b.m % 60 < 30 ? "00" : "30"}`;
      const x = bk[k] || (bk[k] = [0, 0]); x[0] += b.v * s; x[1] += b.v * (1 - s);
    }
    flow.buy_pct = r2(buy / tot * 100, 1); flow.buy_vol = Math.round(buy); flow.sell_vol = Math.round(tot - buy);
    flow.intra_date = date;
    flow.buckets = Object.keys(bk).sort().map(k => [k, Math.round(bk[k][0]), Math.round(bk[k][1])]);
    const last = R.filter(b => b.m >= R[R.length - 1].m - 14);
    const lv = last.reduce((a, b) => a + b.v, 0);
    flow.recent = { mins: 15, buy_pct: lv ? r2(last.reduce((a, b) => a + clvShare(b.o, b.h, b.l, b.c) * b.v, 0) / lv * 100, 1) : null, vol: lv };
  }
  out.flow = flow;
  return out;
}
async function liveTicker(raw, env, ctx) {
  let sym = (raw || "").trim().toUpperCase().replace(/\./g, "-");
  if (["SPX", "^SPX", "^GSPC"].includes(sym)) sym = "SPY";
  if (!isStock(sym)) return json({ error: `${sym || "No ticker"}: live data is available for S&P 500 stocks and SPY.` }, 400);
  if (!env.ALPACA_KEY_ID || !env.ALPACA_SECRET_KEY) return json({ error: "The Alpaca keys are not set on the Worker." }, 500);
  const cache = typeof caches !== "undefined" ? caches.default : null;
  const key = new Request(`https://trendlines.cache/live/all/${sym}`);
  if (cache) { const hit = await cache.match(key).catch(() => null); if (hit) return hit; }
  const aSym = sym.replace(/-/g, "."), now = Date.now();
  try {
    const nowNy = nyWall(new Date(now).toISOString()), today = new Date(nowNy * 1000).toISOString().slice(0, 10);
    const [snap, mins, daily] = await Promise.all([
      alpacaJson(`${encodeURIComponent(aSym)}/snapshot`, { feed: "sip" }, env),
      fetchSeries(aSym, "1Min", now - 4.5 * DAY, now, env),                       // covers a weekend; one page
      kept(cache, `daily/${aSym}/${today}`, 3600, () => fetchSeries(aSym, "1Day", now - 45 * DAY, now, env), ctx),
    ]);
    const out = { sym, ...liveCalc(snap, mins, daily, now) };
    const shut = out.session === "closed";
    const [opt, news] = await Promise.all([
      out.px ? kept(cache, `opt/${aSym}`, shut ? 600 : 60, async () => ({ at: new Date().toISOString(), o: await liveOptions(aSym, out.px, today, env, cache, ctx) }), ctx).catch(e => ({ err: String(e.message || e) })) : null,
      kept(cache, `news/${aSym}`, 30, () => liveNews(aSym, env), ctx).catch(() => null),
    ]);
    if (opt?.o) { out.options = opt.o; out.options_at = opt.at; } else if (opt?.err) out.options_err = opt.err;
    out.news = news || [];
    const res = json(out, 200, { "Cache-Control": "max-age=3" });
    if (cache) ctx?.waitUntil?.(cache.put(key, res.clone()));
    return res;
  } catch (e) {
    return json({ error: String(e.message || e) }, 502);
  }
}
