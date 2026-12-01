"""News Day: headline reading, ticker tagging, scoring, feed parsing and the backtest's trade rules.

    python -m pytest tests/newsday -q
"""
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "engine"))

import news_day as nd  # noqa: E402
import news_day_backtest as bt  # noqa: E402

NOW = datetime(2026, 12, 1, 14, 25, tzinfo=timezone.utc)   # 09:25 New York


def d(h):
    return nd.read_headline(h)[0]


def test_headline_directions():
    assert d("Nvidia Q3 revenue tops estimates, raises outlook") == 1
    assert d("Intel misses estimates, cuts guidance") == -1
    assert d("AMD upgraded to Buy at Goldman Sachs") == 1
    assert d("Morgan Stanley Lowers Apple Price Target to $230 from $250") == -1
    assert d("Morgan Stanley Raises Apple Price Target to $260 from $250") == 1
    assert d("Pfizer prices $5 billion public offering") == -1
    assert d("Eli Lilly obesity drug wins FDA approval") == 1
    assert d("FDA issues complete response letter for Biogen drug") == -1
    assert d("Tesla CFO to step down") == -1
    assert d("US tightens export controls on Nvidia AI chips") == -1
    assert d("Apple to hold annual shareholder meeting") == 0


def test_strength_is_capped_and_price_only_headlines_count_less():
    dr, s, _ = nd.read_headline("Nvidia beats estimates, raises guidance, record revenue, announces buyback")
    assert dr == 1 and s <= 1.0
    _, plain, _ = nd.read_headline("Nvidia shares surge")
    _, move, _ = nd.read_headline("Nvidia shares are trading higher")
    assert move <= plain


def test_tagger():
    t = nd.Tagger(nd.load_names())
    tag = lambda h, src="cnbc", syms=(): t.tag(nd.Item(src, h, NOW, syms=list(syms)))
    assert tag("AMD upgraded to Buy at Goldman Sachs") == ["AMD"]          # the broker is not the news
    assert tag("Goldman Sachs profit jumps") == ["GS"]
    assert tag("Apple unveils new iPhone") == ["AAPL"]
    assert tag("Nvidia (NASDAQ: NVDA) partners with Nokia") == ["NVDA"]    # not Nasdaq Inc
    assert tag("Dow futures rise as Nasdaq gains") == []
    assert tag("$TSLA ripping premarket") == ["TSLA"]
    assert tag("ALL OF THIS IS NOW") == []
    assert tag("Some headline naming Apple", "benzinga", ["MSFT"]) == ["MSFT"]   # Benzinga's own tags win


def test_score_freshness_and_spillover():
    fresh = nd.Item("benzinga", "Nvidia beats estimates, raises outlook", NOW - timedelta(minutes=30), syms=["NVDA"])
    stale = nd.Item("benzinga", "Microsoft beats estimates, raises outlook", NOW - timedelta(hours=16), syms=["MSFT"])
    sc = nd.score_news([fresh, stale], NOW)
    assert sc["NVDA"]["news"] > 0.5
    assert 0 < sc["MSFT"]["news"] < sc["NVDA"]["news"]
    assert sc["AMD"]["news"] > 0 and sc["AMD"]["spill"] == "NVDA"           # AI names move together
    assert "KO" not in sc


def test_social_counts_less_than_wire():
    wire = nd.score_news([nd.Item("benzinga", "Boeing faces FAA probe", NOW, syms=["BA"])], NOW)["BA"]["news"]
    social = nd.score_news([nd.Item("reddit", "Boeing faces FAA probe", NOW, syms=["BA"])], NOW)["BA"]["news"]
    assert wire < social < 0


def test_dedupe_keeps_most_credible():
    a = nd.Item("google", "Nvidia beats estimates, raises outlook - Reuters", NOW)
    b = nd.Item("benzinga", "Nvidia beats estimates, raises outlook", NOW)
    out = nd.dedupe([a, b])
    assert len(out) == 1 and out[0].src == "benzinga"


def test_combine_reads():
    assert nd.combine(0.6, 0.03, 0.002)["read"] == "confirmed"
    assert nd.combine(0.6, -0.03, 0.0)["read"] == "fighting"
    assert nd.combine(-0.6, 0.001, 0.0)["read"] == "unpriced"
    assert nd.combine(0.0, 0.05, 0.0, has_news=False)["read"] == "no story"
    assert nd.combine(0.6, 0.03, 0.002)["score"] > nd.combine(0.6, -0.03, -0.002)["score"]


def test_feed_parsing_rss_and_atom():
    rss = b"""<rss><channel><item><title>Apple beats estimates</title><link>https://x/a</link>
      <pubDate>Tue, 01 Dec 2026 12:00:00 GMT</pubDate><description>&lt;p&gt;Strong &amp;amp; quarter&lt;/p&gt;</description></item></channel></rss>"""
    atom = b"""<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>8-K - NVIDIA CORP (0001045810) (Filer)</title>
      <link href="https://sec/x"/><updated>2026-12-01T07:00:00-05:00</updated><summary>Item 2.02: Results</summary></entry></feed>"""
    r = nd.parse_feed(rss, "cnbc", "CNBC")
    a = nd.parse_feed(atom, "sec", "SEC")
    assert r[0].title == "Apple beats estimates" and r[0].t.hour == 12 and "Strong" in r[0].summary
    assert a[0].url == "https://sec/x" and a[0].t.hour == 12
    assert nd.parse_feed(b"not xml", "x") == []


def test_pm_facts():
    bars = [{"c": 101, "v": 100, "vw": 100.5}, {"c": 102, "v": 300, "vw": 101.5}]
    f = nd.pm_facts(bars, 100)
    assert abs(f["gap"] - 0.02) < 1e-9 and f["trend"] > 0 and f["usd"] > 0


# ---------------------------------------------------------------- backtest trade rules
def cand(bars, news=0.6):
    o = bars[0][1]
    return {"s": "X", "d": "2025-01-02", "pc": 100, "news": news, "gap": 0.02, "cat": "earnings beat", "read": "confirmed",
            "o": o, "orh": bars[0][2], "orl": bars[0][3], "bars": bars, "px": {}}


def test_orb_long_target_time_exit():
    bars = [(570, 100, 101, 99.5, 100.5), (575, 100.6, 101.4, 100.4, 101.2), (580, 101.2, 102, 101, 101.8)] + \
           [(m, 101.8, 102.2, 101.6, 102) for m in range(585, 960, 5)]
    t = bt.trade(cand(bars), {"signal": "follow", "entry": "orb", "stop": "or", "exit": "eod"})
    assert t["side"] == "long" and t["in"] == 101 and t["sl"] == 99.5 and t["why"] == "time" and t["out"] == 102
    assert t["at"] == "16:00" and t["ent_at"] == "09:35"


def test_stop_and_gap_through():
    bars = [(570, 100, 101, 99.5, 100.5), (575, 100.6, 101.4, 100.4, 101.2), (580, 99.0, 99.2, 98.5, 98.8)]
    t = bt.trade(cand(bars), {"signal": "follow", "entry": "orb", "stop": "or", "exit": "eod"})
    assert t["why"] == "stop" and t["out"] == 99.0          # opened below the stop: filled at the open
    t2 = bt.trade(cand(bars), {"signal": "fade", "entry": "open", "stop": "2", "exit": "1030"})
    assert t2["side"] == "short" and t2["in"] == 100 and t2["sl"] == 102 and t2["pct"] > 0


def test_no_breakout_no_trade():
    bars = [(570, 100, 101, 99.5, 100.5)] + [(m, 100.5, 100.8, 100.2, 100.5) for m in range(575, 960, 5)]
    assert bt.trade(cand(bars), {"signal": "follow", "entry": "orb", "stop": "or", "exit": "eod"}) is None


def test_backtest_facts_use_only_premarket_before_0925():
    def bar(h, m, c):
        t = datetime(2025, 1, 2, h, m, tzinfo=nd.NY).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        return {"t": t, "o": c, "h": c, "l": c, "c": c, "v": 100, "vw": c}
    bars = [bar(8, 0, 101), bar(9, 20, 102), bar(9, 25, 150), bar(9, 30, 103), bar(15, 55, 104)]
    f = bt.facts(bars, 100)
    assert abs(f["gap"] - 0.02) < 1e-9            # the 09:25 bar (closes 09:30) is not known at 09:25
    assert f["o"] == 103 and f["px"]["eod"] == 104


# ---------------------------------------------------------------- found on the first live run (1 Dec 2026)
def test_per_stock_feed_must_name_the_company():
    t = nd.Tagger(nd.load_names())
    tag = lambda h, src, sym: t.tag(nd.Item(src, h, NOW, syms=[sym]))
    assert tag("Some NTSB documents allowed in UPS plane crash lawsuit", "google", "UPS") == ["UPS"]
    assert tag("Over 100 celebrate birthday as actor recalls costume mix-ups", "google", "UPS") == []
    assert tag("Compass upgraded by Morgan Stanley, price target raised to $13", "google", "TGT") == []
    assert tag("Atlantic American gets Nasdaq delisting notice", "google", "NDAQ") == []


def test_ai_name_drop_is_not_a_deal():
    assert d("Apple accuses OpenAI of stealing trade secrets") == -1          # a lawsuit, not a deal
    assert d("Microsoft AI chief criticises Anthropic") == 0
    assert d("Oracle signs $30 billion AI data center contract") == 1


def test_many_weak_opinion_pieces_do_not_saturate():
    junk = [nd.Item("yahoo_stock", f"Nvidia: 5 best AI stocks to buy now #{i}", NOW, syms=["NVDA"]) for i in range(80)]
    real = [nd.Item("benzinga", "Nvidia beats estimates, raises outlook", NOW, syms=["NVDA"])]
    assert nd.score_news(junk, NOW, nd.Tagger(nd.load_names()))["NVDA"]["news"] < 0.3
    assert nd.score_news(real, NOW)["NVDA"]["news"] > 0.7


def test_non_english_dropped():
    sc = nd.score_news([nd.Item("cnbc", "英伟达 股价 大涨 创新高 Nvidia", NOW, syms=["NVDA"])], NOW)
    assert "NVDA" not in sc


def test_google_brand_noise_law_firms_and_brokers():
    t = nd.Tagger(nd.load_names())
    noise = [nd.Item("google", "Man accused in Uber driver attack arrested", NOW, syms=["UBER"]),
             nd.Item("google", "4 injured in crash involving Amazon vehicle", NOW, syms=["AMZN"]),
             nd.Item("cnbc", "ROSEN, LEADING TRIAL ATTORNEYS, Encourages Netflix Investors to Secure Counsel", NOW),
             nd.Item("google", "Bank of America downgrades Volvo to neutral from buy", NOW, syms=["BAC"])]
    assert nd.score_news(noise, NOW, t) == {}
    real = nd.score_news([nd.Item("google", "Uber shares fall after FTC sues over subscriptions", NOW, syms=["UBER"])], NOW, t)
    assert real["UBER"]["news"] < 0


def test_added_stocks_and_ipo_rules():
    t = nd.Tagger(nd.load_names())
    assert t.tag(nd.Item("cnbc", "SpaceX IPO prices above range", NOW)) == ["SPCX"]
    assert "ANT" in t.tag(nd.Item("cnbc", "Anthropic signs AI compute deal with Google", NOW))
    assert d("SpaceX IPO prices above range") == 1
    assert d("Elon Musk says SpaceX Starship launch delayed") == -1
    assert d("Starship test flight explodes after liftoff") == -1
