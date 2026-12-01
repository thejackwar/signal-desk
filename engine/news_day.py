"""News Day: the morning news scanner for day trading (Giacomo, Dec 2026).

The idea: stocks have fundamentals, but day to day they move on news (NVDA and the AI names are the
obvious case). Before the open, read every fresh story about every stock, decide which way each one
points, check whether the pre-market already agrees, and rank the names worth trading right after
09:30 New York.

What it reads (all free, or already paid for; a dead feed never stops the scan):
  Alpaca news         Benzinga wire, whole US market, real time (ALPACA_KEY_ID / ALPACA_SECRET_KEY)
  SEC EDGAR           live 8-K filings: earnings, deals, CEO exits, restatements, bankruptcy
  Press-release wires GlobeNewswire, PR Newswire, Business Wire (companies' own announcements)
  Media               CNBC, MarketWatch, Seeking Alpha, Investing.com, Nasdaq, Yahoo Finance top news
  Per stock           Yahoo Finance and Google News, which bring in Reuters, Bloomberg, WSJ, FT, Barron's,
                      CNBC... headlines; Finnhub company news if FINNHUB_API_KEY is set (free key)
  Social              Reddit (wallstreetbets, stocks, StockMarket, investing, options), StockTwits
                      trending - attention only, they barely count for direction
  The whole market    Alpaca's top movers and most active stocks right now, so a big mover with no
                      story we caught still shows up ("moving without news")
  Not possible        X/Twitter (paid API) and Bloomberg Terminal (no outside API).

Which news counts: published after the previous session's close (16:00 New York) and before the scan.
A story loses half its weight every 6 hours, so a 08:45 headline beats one from 17:00 yesterday.

How a headline is read: catalyst rules (earnings beat/miss, guidance raised/cut, upgrade/downgrade,
price target change, deal/partnership, M&A, FDA, buyback, share sale, probe/lawsuit, CEO exit, export
curbs, ...) give a direction and a strength; plain tone words only count when no catalyst matches.
The same rules run in the backtest (engine/news_day_backtest.py), so live and tested scores match.

Per stock:
  news      -1..+1 from its fresh headlines (credibility of source x strength x freshness), +AI spill-over:
            a strong story on one AI name moves the others a little (NVDA export rules hit AMD too)
  gap       last pre-market price vs yesterday's close
  pm trend  last pre-market price vs the pre-market VWAP (is the reaction still building or fading?)
  score     0.55 news + 0.30 gap + 0.15 pm trend (gap and trend squashed so 2% / 0.5% count fully)
  read      "confirmed"  news and pre-market point the same way
            "fighting"   news one way, pre-market the other (fade risk / market doesn't believe it)
            "unpriced"   strong news, flat pre-market
            "no story"   big pre-market move without news we found (in the movers list)

    python engine/news_day.py             # live (needs Alpaca keys; other sources need no key)
    python engine/news_day.py --demo      # made-up headlines and prices, no internet
Output: docs/data/newsday/today.json (+ docs/data/newsday/days/<date>.json, the last scan of each day)
"""
from __future__ import annotations

import argparse
import html
import json
import math
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as XML
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
ENGINE = ROOT / "engine"
OUT_DIR = ROOT / "docs" / "data" / "newsday"
NY = ZoneInfo("America/New_York")
DATA = "https://data.alpaca.markets"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
SEC_UA = os.getenv("SEC_USER_AGENT", "SignalDesk Research signal-desk-bot@users.noreply.github.com")   # SEC wants "Name email"
TIMEOUT = 20

HALF_LIFE_H = 6.0
W_NEWS, W_GAP, W_TREND = 0.55, 0.30, 0.15
GAP_FULL, TREND_FULL = 0.02, 0.005
MIN_NEWS = 0.30          # |news| needed to be on the watchlist (one fresh tone-only headline is not enough)
AI_SPILL = 0.25
MAX_SYMBOLS_PER_ITEM = 6  # round-ups tagging many tickers say little about any one of them

SOURCE_WEIGHT = {
    "benzinga": 1.0, "sec": 1.0, "finnhub": 0.9, "globenewswire": 0.9, "prnewswire": 0.9,
    "businesswire": 0.9, "cnbc": 0.8, "marketwatch": 0.8, "investing": 0.7, "nasdaq": 0.7,
    "seekingalpha": 0.7, "yahoo": 0.7, "yahoo_stock": 0.7, "finnhub_stock": 0.9, "google": 0.6, "reddit": 0.25, "stocktwits": 0.25,
}

AI_COMPLEX = {"ANT", "NVDA", "AMD", "AVGO", "MSFT", "GOOGL", "GOOG", "META", "AMZN", "ORCL", "PLTR", "QCOM",
              "INTC", "MU", "SMCI", "ARM", "TSM", "ANET", "DELL", "IBM", "NOW", "CRM", "TSLA", "MRVL"}


@dataclass
class Item:
    src: str                  # key of SOURCE_WEIGHT
    title: str
    t: datetime               # UTC
    url: str = ""
    summary: str = ""
    syms: list[str] = field(default_factory=list)
    publisher: str = ""
    pre: tuple | None = None  # (direction, strength, catalysts) for archived items that have no text


# ======================================================================= headline -> direction
# (name, pattern, direction, strength). First matches win per family; strengths add up, capped at 1.
# Ordered so specific catalysts come before generic tone.
_C = re.IGNORECASE
CATALYSTS: list[tuple[str, re.Pattern, int, float]] = [(n, re.compile(p, _C), d, s) for n, p, d, s in [
    # earnings and guidance
    ("guidance up", r"\b(raises?|raised|lifts?|boosts?|hikes?|ups|increases?|above)\b[^.]{0,40}\b(guidance|outlook|forecast|view)\b|guidance above|strong (guidance|outlook|forecast)", 1, 0.9),
    ("guidance down", r"\b(cuts?|lowers?|lowered|slashes?|trims?|reduces?|withdraws?|suspends?|below)\b[^.]{0,40}\b(guidance|outlook|forecast|view)\b|(weak|soft|disappointing|downbeat) (guidance|outlook|forecast)|guidance below|profit warning", -1, 0.9),
    ("earnings beat", r"\b(beats?|tops?|topped|exceeds?|exceeded|surpass(es|ed)?|crush(es|ed)?)\b[^.]{0,50}\b(estimates?|expectations|consensus|forecasts?|views?)\b|better[- ]than[- ]expected|record (quarterly )?(revenue|sales|profit|earnings)", 1, 0.8),
    ("earnings miss", r"\b(miss(es|ed)?|falls? short|fell short|trails?|lags?)\b[^.]{0,50}\b(estimates?|expectations|consensus|forecasts?|views?)\b|worse[- ]than[- ]expected", -1, 0.8),
    # analysts
    ("upgrade", r"\bupgrade[sd]?\b|\b(raised|raises|lifts?|lifted|moves?|moved|bumps?|bumped) to (buy|outperform|overweight)\b|initiat\w* [^.]{0,30}\b(buy|outperform|overweight)\b", 1, 0.5),
    ("downgrade", r"\bdowngrade[sd]?\b|\b(cut|cuts|lowered|lowers|moves?|moved) to (sell|underperform|underweight|neutral|hold)\b|initiat\w* [^.]{0,30}\b(sell|underperform|underweight)\b", -1, 0.5),
    # deals, products, AI
    ("acquired (target)", r"\b(to be acquired|agrees? to be (bought|acquired)|buyout offer|takeover (bid|offer|approach)|receives? [^.]{0,20}(bid|offer)|go[- ]private)\b", 1, 1.0),
    ("big contract / partnership", r"\b(wins?|won|awarded|secures?|lands?|inks?|signs?)\b[^.]{0,40}\b(contract|deal|order|agreement|partnership)\b|\b(strategic|multi-?year|multibillion|billion[- ]dollar) (partnership|deal|agreement|collaboration|contract)\b|\bpartners? with\b", 1, 0.6),
    ("AI deal / demand", r"\b(ai|artificial intelligence|data ?cent(er|re)s?|gpus?|accelerators?|chips?|openai|anthropic|xai|stargate)\b[^.]{0,40}\b(deal|order|orders|partnership|contract|agreement|demand (surge|boom|jumps?|soars?))\b", 1, 0.4),
    ("FDA approval", r"\bfda\b[^.]{0,30}\b(approv\w*|clear\w*|grants?)\b|\bapproval\b[^.]{0,30}\b(fda|ema)\b|positive (phase|trial|topline)|met (its )?primary endpoint", 1, 0.9),
    ("FDA setback", r"\bfda\b[^.]{0,30}\b(rejects?|declines?|delays?|complete response)\b|\bcomplete response letter\b|(trial|study) (fails?|failed|halted)|missed (its )?primary endpoint|clinical hold", -1, 0.9),
    ("buyback / dividend up", r"\b(buyback|repurchase)\b|\b(raises?|hikes?|increases?|boosts?)\b[^.]{0,20}\bdividend\b|special dividend", 1, 0.4),
    ("stock split", r"\bstock split\b", 1, 0.4),
    ("IPO priced strong", r"\b(prices?|priced)\b[^.]{0,30}\babove (the )?(marketed |expected )?range\b|\bupsized?\b[^.]{0,20}\bipo\b|\bipo\b[^.]{0,30}\b(oversubscribed|soars?|pops?|jumps?)\b", 1, 0.6),
    ("IPO priced weak", r"\b(prices?|priced)\b[^.]{0,30}\bbelow (the )?(marketed |expected )?range\b|\bipo\b[^.]{0,30}\b(downsized?|postponed|pulled|delayed|flops?|slumps?)\b", -1, 0.6),
    ("delay / launch setback", r"\b(delay(s|ed)?|postpone[sd]?|scrubbed|pushed back)\b|\b(launch|rocket|starship|test)\b[^.]{0,25}\b(fails?|failed|failure|explodes?|exploded)\b", -1, 0.3),
    ("index add", r"\b(join|added to|to join|inclusion in)\b[^.]{0,20}\b(s&p 500|nasdaq[- ]100|dow)\b", 1, 0.6),
    # bad stuff
    ("share sale / dilution", r"\b(public offering|secondary offering|share sale|stock offering|convertible (notes|senior notes|offering)|at[- ]the[- ]market offering|prices? [^.]{0,20}offering)\b", -1, 0.6),
    ("probe / lawsuit", r"\b(probe|investigat\w*|subpoena|lawsuit|sued|sues|class action|antitrust|indict\w*|fraud|sec charges|doj|accus\w*|alleg\w*|stole|steal\w*|trade secrets|whistleblower)\b", -1, 0.5),
    ("recall / outage / breach", r"\b(recall\w*|outage|data breach|hack(ed)?|cyberattack|grounded|crash(es)?|explosion|fire at)\b", -1, 0.5),
    ("CEO / CFO exit", r"\b(ceo|cfo|chief executive|chief financial officer|founder)\b[^.]{0,40}\b(resigns?|steps? down|departs?|ousted|fired|to leave|exit)\b", -1, 0.6),
    ("export curbs / tariffs / ban", r"\b(export (curbs?|controls?|restrictions?|ban)|tariffs?|sanctions?|banned|ban on|blacklist\w*|entity list)\b", -1, 0.5),
    ("restatement / delisting / bankruptcy", r"\b(restate\w*|non-reliance|delist\w*|bankruptcy|chapter 11|going concern|default\w*)\b", -1, 1.0),
    ("layoffs / restructuring", r"\b(layoffs?|job cuts|cut[s]? [\d,]+ jobs|restructuring|impairment|write-?down)\b", -1, 0.3),
]]
# 8-K item numbers (SEC) with a known direction; the rest are context only
SEC_ITEM_DIR = {"1.03": ("bankruptcy filing", -1, 1.0), "3.01": ("delisting notice", -1, 0.8),
                "4.02": ("restatement", -1, 1.0), "2.06": ("impairment", -1, 0.4), "2.05": ("restructuring", -1, 0.3),
                "5.02": ("officer change", -1, 0.2)}

POS_WORDS = re.compile(r"\b(surges?|soars?|jumps?|rall(y|ies)|climbs?|gains?|rises?|spikes?|rockets?|bullish|strong|record high|all-time high|beats?|wins?)\b", _C)
NEG_WORDS = re.compile(r"\b(plunges?|plummets?|sinks?|tumbles?|slumps?|drops?|falls?|slides?|crash\w*|bearish|weak|slows?|warns?|concerns?|fears?|worst)\b", _C)
# headlines that only describe a price move already seen (e.g. "NVDA shares are trading higher") say
# nothing new; they count a little less
PRICE_ONLY = re.compile(r"\b((rises?|falls?|jumps?|drops?|gains?|slides?|soars?|sinks?|surges?|plunges?|climbs?|tumbles?|up|down) "
                        r"\d+(\.\d+)?(?=%)|shares (are )?(trading|moving)|stock (is )?(up|down|higher|lower)|movers?|mid-day|premarket movers|what's going on)\b", _C)
OPINION = re.compile(r"(\?\s*$|\b(price prediction|stock forecast|should you|is it time|best (ai )?stocks?|top \d+|\d+ (best|top) |"
                     r"stocks? to (buy|sell|watch)|buy now|could soar|millionaire|forever|prediction:|here's why|here's what|"
                     r"what to (expect|know|watch)|feature highlights|bull of the day|bear of the day|motley fool|zacks)\b)", _C)
PT_RE = re.compile(r"price target", _C)
PT_FROM = re.compile(r"to \$?([\d,]+(?:\.\d+)?)\s+from \$?([\d,]+(?:\.\d+)?)", _C)
MACRO = re.compile(r"\b(fed|fomc|powell|rate (cut|hike)|cpi|inflation|pce|jobs report|payrolls|unemployment|gdp|"
                   r"treasury yields?|tariffs?|recession|shutdown|opec|geopolitic\w*|war|ceasefire)\b", _C)


def read_headline(title: str, summary: str = "") -> tuple[int, float, list[str]]:
    """Direction (-1/0/+1), strength 0..1 and the catalysts found."""
    text = title
    found: list[str] = []
    total = 0.0
    m = PT_RE.search(text) and PT_FROM.search(text)
    if m:                                   # "raises price target to $230 from $200": the numbers decide
        new, old = (float(g.replace(",", "")) for g in m.groups())
        if old > 0 and new != old:
            ch = new / old - 1
            total += math.copysign(min(0.6, 0.2 + 3 * abs(ch)), ch)
            found.append("price target up" if ch > 0 else "price target cut")
    for name, pat, d, s in CATALYSTS:
        if pat.search(text) or (summary and s >= 0.8 and pat.search(summary)):
            # "raises guidance" also matches the earnings-beat family's "raises"; avoid double counts
            if name == "earnings beat" and "guidance up" in found and not re.search(r"beat|top|exceed|surpass|record", text, _C):
                continue
            found.append(name)
            total += d * s
    if not found:                           # no catalyst: plain tone words, weak
        p, n = len(POS_WORDS.findall(text)), len(NEG_WORDS.findall(text))
        if p != n:
            total = 0.25 * (1 if p > n else -1)
            found.append("tone")
    if PRICE_ONLY.search(text):
        total *= 0.5
    if OPINION.search(text):
        total *= 0.3
    total = max(-1.0, min(1.0, total))
    d = 0 if abs(total) < 1e-9 else (1 if total > 0 else -1)
    return d, round(abs(total), 3), found


# ======================================================================= ticker tagging
def load_names() -> dict[str, str]:
    """ticker -> company name: S&P 500 (engine/names500.json) + your added stocks (engine/extra_tickers.json)."""
    raw = json.loads((ENGINE / "names500.json").read_text())
    names = {k.replace("-", "."): v[0] for k, v in raw.items()}
    names.update(load_extras())
    return names


def load_extras() -> dict[str, str]:
    """Stocks added by hand (e.g. ANT Anthropic, SPCX SpaceX): always scanned, always eligible for the watchlist."""
    f = ENGINE / "extra_tickers.json"
    if not f.exists():
        return {}
    return {k.upper(): v[0] for k, v in json.loads(f.read_text()).items() if not k.startswith("_")}


def load_sp100() -> set[str]:
    lines = (ENGINE / "tickers.txt").read_text().splitlines()
    return {l.strip().replace("-", ".") for l in lines if l.strip() and not l.startswith("#")}


_SUFFIX = re.compile(r"\b(inc|corp|corporation|co|company|plc|ltd|holdings?|group|the|class [a-c]|technologies|"
                     r"laboratories|platforms|incorporated)\b\.?", _C)
EXTRA_ALIASES = {"google": "GOOGL", "youtube": "GOOGL", "waymo": "GOOGL", "facebook": "META", "instagram": "META",
                 "whatsapp": "META", "aws": "AMZN", "jp morgan": "JPM", "jpmorgan": "JPM", "berkshire": "BRK.B",
                 "lilly": "LLY", "exxon": "XOM", "coca-cola": "KO", "p&g": "PG", "j&j": "JNJ", "goldman": "GS",
                 "schwab": "SCHW", "ford": "F", "boeing": "BA", "raytheon": "RTX", "ge aerospace": "GE", "ge vernova": "GEV"}
# names that are ordinary words and would tag the wrong stock
AMBIGUOUS = {"target", "visa", "gap", "match", "block", "ball", "fox", "news", "general", "progressive",
             "southern", "nasdaq", "dow", "aes", "loews", "ross", "global", "the trade desk", "united", "corning"}
# tickers that are also everyday capitalised words: only tagged as $CASHTAG or (NYSE: X)
TICKER_WORDS = {"ALL", "NOW", "KEY", "CAT", "LOW", "HAS", "CAN", "ARE", "IT", "ON", "A", "C", "D", "F", "K", "L", "O",
                "T", "V", "MO", "MA", "MS", "GS", "PM", "SO", "DE", "GE", "HD", "BA", "CB", "ED", "ES", "FE", "PG",
                "BK", "CI", "CL", "DG", "EA", "EL", "IP", "IR", "LH", "LW", "MU", "PH", "RF", "RL", "TT", "USB",
                "AI", "EV", "CEO", "CFO", "FDA", "SEC", "IPO", "ETF", "GDP", "CPI", "FED", "USA", "NYSE", "COST",
                "TECH", "WELL", "FAST", "META", "BALL", "ROST", "AME", "ATO", "AEE", "AEP", "AMP", "APA", "ETR", "HUM",
                "MET", "PEG", "PPL", "SPG", "STT", "TEL", "VST", "WAT", "WM", "ZTS", "DAY", "HAL", "LUV", "MAR", "NI"}
# banks are also the analysts: "AMD upgraded at Goldman Sachs" is not Goldman news
BROKER_TICKERS = {"GS", "MS", "JPM", "C", "BAC", "WFC", "SCHW", "RJF", "JEF", "UBS", "BCS", "DB", "HSBC", "EVR", "PJT"}
ANALYST = re.compile(r"\b(upgrade|downgrade|price target|rating|initiat|maintains|reiterat|analysts?|"
                     r"overweight|underweight|outperform|underperform|neutral|equal[- ]weight|top pick|says|warns|sees|expects|predicts|(cuts?|raises?|lifts?|lowers?) (its )?(price )?target)\w*", _C)
TRUST_SOURCE_TAGS = {"benzinga", "sec"}       # these tag their own tickers well; don't guess from names
BUSINESS = re.compile(r"\b(shares?|stocks?|earnings|revenue|profit|sales|guidance|outlook|forecast|analysts?|price target|"
                      r"upgrade\w*|downgrade\w*|deal|acquir\w*|merger|takeover|buyout|fda|sec|lawsuit|investors?|ceo|cfo|"
                      r"quarter\w*|billion|million|contract|tariffs?|probe|regulators?|antitrust|layoffs?|dividend|buyback|"
                      r"offering|ipo|valuation|market|nasdaq|nyse|premarket|recall|outage|guidance|order|partnership)\b", _C)
# automated / content-farm publishers (Google shows them after " - "): their stories count 40%
CONTENT_FARMS = re.compile(r" - (simply wall st|marketbeat|gotrade|wisevoter|biggo finance|mexc|blockchain\.news|ad-hoc-news\S*|"
                           r"kotak neo|equitypandit|tradingview|zacks|the motley fool|motley fool|investorplace|24/7 wall st\.?|"
                           r"benzinga india|stocktitan|stock titan|tipranks|ainvest|coincentral|finimize)$", _C)
# law-firm "investor alert" press releases: they trail old news and say nothing new
LAW_FIRM = re.compile(r"\b(rosen|pomerantz|levi & korsinsky|bronstein|glancy|faruqi|kessler topaz|robbins geller|bragar|"
                      r"schall law|gainey mckenna|portnoy|frank r\. cruz|howard g\. smith|investor alert|shareholder alert|"
                      r"encourages .{0,40}investors|class action filed|lead plaintiff deadline|investors? (who|with) losses)\b", _C)
PER_STOCK_FEEDS = {"yahoo_stock", "google", "finnhub_stock"}   # feed per ticker: keep the ticker only if the headline names it


class Tagger:
    def __init__(self, names: dict[str, str]):
        self.tickers = set(names)
        alias: dict[str, str] = {}
        short: dict[str, str] = {}                   # 4 letters or fewer ("UPS", "AMD", "3M"): exact case only
        for t, n in names.items():
            name = re.sub(r"\s+", " ", _SUFFIX.sub("", n).strip(" ,.&"))
            if len(name) <= 4 and len(name) >= 2:
                short[name] = t
            elif len(name) >= 5:
                alias[name.lower()] = t
        for k, v in EXTRA_ALIASES.items():
            if v in self.tickers:
                if len(k) > 4:
                    alias[k] = v
                else:
                    short[k.title() if k.isalpha() and len(k) == 4 else k.upper()] = v
        # the ambiguous ones need "shares"/"stock"/"Inc"... nearby
        self.safe = {a: t for a, t in alias.items() if a not in AMBIGUOUS}
        self.ambig = {a: t for a, t in alias.items() if a in AMBIGUOUS}
        self.short = {a: t for a, t in short.items() if a.lower() not in AMBIGUOUS and a.upper() not in TICKER_WORDS}
        self.safe_re = re.compile(r"\b(" + "|".join(sorted(map(re.escape, self.safe), key=len, reverse=True)) + r")('s)?\b", _C)
        self.ambig_re = re.compile(r"\b(" + "|".join(sorted(map(re.escape, self.ambig), key=len, reverse=True)) + r")('s)?\b"
                                   r"(?=[^.]{0,25}\b(shares|stock|inc|corp|earnings|ceo|revenue|sales|quarter)\b)", _C)
        self.short_re = re.compile(r"(?<![\w-])(" + "|".join(sorted(map(re.escape, self.short), key=len, reverse=True)) + r")('s)?(?![\w-])")
        self.upper_re = re.compile(r"\b([A-Z]{3,5})\b")
        self.cashtag = re.compile(r"\$([A-Z]{1,5}(?:\.[AB])?)\b")
        self.exch = re.compile(r"\((?:NYSE|NASDAQ|Nasdaq|NasdaqGS|NasdaqGM|NYSE American|Cboe)[^:)]*:\s*([A-Z]{1,5}(?:\.[AB])?)\)")

    def tag(self, it: Item) -> list[str]:
        found = {s.replace("-", ".").upper() for s in it.syms}
        if it.src in TRUST_SOURCE_TAGS:
            return sorted(found & self.tickers)
        text = f"{it.title} {it.summary[:300]}"
        found |= set(self.cashtag.findall(text)) | set(self.exch.findall(text))
        by_name = {self.ambig[m[0].lower()] for m in self.ambig_re.findall(it.title)}
        by_name |= {self.safe[m[0].lower()] for m in self.safe_re.findall(it.title)}
        by_name |= {self.short[m[0]] for m in self.short_re.findall(it.title)}
        by_name |= {w for w in self.upper_re.findall(it.title) if w in self.tickers and w not in TICKER_WORDS}
        if ANALYST.search(it.title):
            by_name -= BROKER_TICKERS
        if it.src in PER_STOCK_FEEDS:
            return sorted((found & by_name | set(self.cashtag.findall(text)) & found) & self.tickers)
        found |= by_name
        if "GOOGL" in found:
            found.discard("GOOG")
        return sorted(found & self.tickers)


# ======================================================================= fetching
def _get(url: str, params: dict | None = None, headers: dict | None = None, tries: int = 3) -> bytes:
    if params:
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
    for k in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and k < tries - 1:
                time.sleep(3 * (k + 1))
                continue
            raise
        except (urllib.error.URLError, TimeoutError):
            if k < tries - 1:
                time.sleep(2)
                continue
            raise
    raise RuntimeError("unreachable")


def _alpaca_headers() -> dict:
    return {"APCA-API-KEY-ID": os.environ.get("ALPACA_KEY_ID", ""),
            "APCA-API-SECRET-KEY": os.environ.get("ALPACA_SECRET_KEY", "")}


def _alpaca(path: str, params: dict) -> dict:
    return json.loads(_get(DATA + path, params, _alpaca_headers()))


_TAG = re.compile(r"<[^>]+>")


def clean(s: str | None) -> str:
    return re.sub(r"\s+", " ", html.unescape(_TAG.sub(" ", s or ""))).strip()


def parse_time(s: str | None) -> datetime | None:
    if not s:
        return None
    s = s.strip()
    try:
        d = parsedate_to_datetime(s)
    except (TypeError, ValueError):
        try:
            d = datetime.fromisoformat(s.replace("Z", "+00:00"))
        except ValueError:
            return None
    return (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).astimezone(timezone.utc)


def parse_feed(raw: bytes, src: str, publisher: str = "", syms: list[str] | None = None) -> list[Item]:
    """RSS 2.0 or Atom, standard library only."""
    try:
        root = XML.fromstring(raw)
    except XML.ParseError:
        return []
    out = []
    for node in root.iter():
        if node.tag.rsplit("}", 1)[-1] not in ("item", "entry"):
            continue
        f: dict[str, str] = {}
        for ch in node:
            name = ch.tag.rsplit("}", 1)[-1]
            if name == "link" and ch.get("href"):
                f.setdefault("link", ch.get("href"))
            elif ch.text and name not in f:
                f[name] = ch.text
        t = parse_time(f.get("pubDate") or f.get("published") or f.get("updated") or f.get("date"))
        title = clean(f.get("title"))
        if title and t:
            out.append(Item(src, title, t, (f.get("link") or "").strip(),
                            clean(f.get("description") or f.get("summary"))[:500], list(syms or []),
                            clean(f.get("source")) or publisher))
    return out


def rss(url: str, src: str, publisher: str, syms: list[str] | None = None) -> list[Item]:
    return parse_feed(_get(url), src, publisher, syms)


def alpaca_news(start: datetime, end: datetime, symbols: list[str] | None = None, pages: int = 100) -> list[Item]:
    out, p = [], {"start": _iso(start), "end": _iso(end), "limit": 50, "sort": "desc", "include_content": "false"}
    if symbols:
        p["symbols"] = ",".join(symbols)
    for _ in range(pages):
        js = _alpaca("/v1beta1/news", p)
        for n in js.get("news", []):
            t = parse_time(n.get("created_at"))
            if t and n.get("headline"):
                out.append(Item("benzinga", clean(n["headline"]), t, n.get("url") or "", clean(n.get("summary"))[:500],
                                 [s.upper() for s in n.get("symbols") or []], n.get("author") or "Benzinga"))
        if not js.get("next_page_token"):
            break
        p["page_token"] = js["next_page_token"]
    return out


def _iso(d: datetime) -> str:
    return d.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


SEC_ITEMS = {"1.01": "material agreement", "1.02": "agreement ended", "1.03": "bankruptcy",
             "2.01": "acquisition/disposal completed", "2.02": "results of operations", "2.05": "restructuring",
             "2.06": "impairment", "3.01": "delisting notice", "4.02": "restatement",
             "5.02": "officer/director change", "7.01": "Reg FD disclosure", "8.01": "other events"}


def sec_8k() -> list[Item]:
    ciks = {int(v["cik_str"]): v["ticker"].upper().replace("-", ".")
            for v in json.loads(_get("https://www.sec.gov/files/company_tickers.json", headers={"User-Agent": SEC_UA})).values()}
    raw = _get("https://www.sec.gov/cgi-bin/browse-edgar?action=getcurrent&type=8-K&company=&dateb=&owner=include"
               "&count=100&output=atom", headers={"User-Agent": SEC_UA})
    out = []
    for it in parse_feed(raw, "sec", "SEC EDGAR"):
        m = re.search(r"\((\d{6,10})\)", it.title)
        tk = ciks.get(int(m.group(1))) if m else None
        if not tk:
            continue
        company = it.title.split(" - ", 1)[-1].split("(")[0].strip().title()
        items = re.findall(r"Item (\d\.\d\d)", it.summary)
        it.title = f"{company} 8-K: " + ("; ".join(SEC_ITEMS.get(i, "item " + i) for i in items) or "current report")
        it.summary = " ".join(items)
        it.syms = [tk]
        out.append(it)
    return out


BROAD_FEEDS = [
    ("globenewswire", "GlobeNewswire", "https://www.globenewswire.com/RssFeed/orgclass/1/feedTitle/GlobeNewswire%20-%20News%20about%20Public%20Companies"),
    ("prnewswire", "PR Newswire", "https://www.prnewswire.com/rss/news-releases-list.rss"),
    ("businesswire", "Business Wire", "https://feed.businesswire.com/rss/home/?rss=G1QFDERJXkJeGVtRWA=="),
    ("cnbc", "CNBC", "https://www.cnbc.com/id/20910258/device/rss/rss.html"),
    ("cnbc", "CNBC", "https://www.cnbc.com/id/10001147/device/rss/rss.html"),
    ("cnbc", "CNBC", "https://www.cnbc.com/id/19854910/device/rss/rss.html"),     # technology
    ("marketwatch", "MarketWatch", "https://feeds.content.dowjones.io/public/rss/mw_topstories"),
    ("marketwatch", "MarketWatch", "https://feeds.content.dowjones.io/public/rss/mw_marketpulse"),
    ("investing", "Investing.com", "https://www.investing.com/rss/news_25.rss"),
    ("nasdaq", "Nasdaq", "https://www.nasdaq.com/feed/rssoutbound?category=Markets"),
    ("seekingalpha", "Seeking Alpha", "https://seekingalpha.com/market_currents.xml"),
]
# Reddit refuses GitHub's servers without OAuth: off unless REDDIT_ON=1 (e.g. when run from a home PC)
REDDIT = ["wallstreetbets", "stocks", "StockMarket", "investing", "options"] if os.getenv("REDDIT_ON") == "1" else []


def yahoo(sym: str) -> list[Item]:
    return rss(f"https://feeds.finance.yahoo.com/rss/2.0/headline?s={sym.replace('.', '-')}&region=US&lang=en-US",
               "yahoo_stock", "Yahoo Finance", [sym])


def google(sym: str, name: str) -> list[Item]:
    q = f'"{name}" OR "{sym} stock" when:1d'
    return rss("https://news.google.com/rss/search?" + urllib.parse.urlencode(
        {"q": q, "hl": "en-US", "gl": "US", "ceid": "US:en"}), "google", "Google News", [sym])


def reddit(sub: str) -> list[Item]:
    js = json.loads(_get(f"https://www.reddit.com/r/{sub}/new.json", {"limit": 100}))
    return [Item("reddit", clean(d["title"]), datetime.fromtimestamp(d["created_utc"], timezone.utc),
                 "https://www.reddit.com" + d.get("permalink", ""), clean(d.get("selftext"))[:300], [], f"r/{sub}")
            for d in (c["data"] for c in js.get("data", {}).get("children", []))]


def stocktwits() -> list[Item]:
    js = json.loads(_get("https://api.stocktwits.com/api/2/trending/symbols.json"))
    now = datetime.now(timezone.utc)
    return [Item("stocktwits", f"{s['symbol']} trending on StockTwits", now, f"https://stocktwits.com/symbol/{s['symbol']}",
                 "", [s["symbol"].upper()], "StockTwits") for s in js.get("symbols", [])]


def finnhub(sym: str | None, day: datetime) -> list[Item]:
    key = os.getenv("FINNHUB_API_KEY")
    if not key:
        return []
    if sym:
        js = json.loads(_get("https://finnhub.io/api/v1/company-news", {
            "symbol": sym, "from": (day - timedelta(days=2)).strftime("%Y-%m-%d"), "to": day.strftime("%Y-%m-%d"), "token": key}))
    else:
        js = json.loads(_get("https://finnhub.io/api/v1/news", {"category": "general", "token": key}))
    return [Item("finnhub_stock" if sym else "finnhub", clean(n.get("headline")), datetime.fromtimestamp(n.get("datetime", 0), timezone.utc),
                 n.get("url", ""), clean(n.get("summary"))[:500],
                 [sym] if sym else [x for x in (n.get("related") or "").split(",") if x], n.get("source", "Finnhub"))
            for n in js if n.get("headline")]


def movers() -> dict:
    m = _alpaca("/v1beta1/screener/stocks/movers", {"top": 50})
    a = _alpaca("/v1beta1/screener/stocks/most-actives", {"by": "volume", "top": 50})
    return {"gainers": m.get("gainers", []), "losers": m.get("losers", []), "actives": a.get("most_actives", [])}


def run_jobs(jobs: list[tuple]) -> tuple[list[Item], dict]:
    def one(job):
        name, fn, *args = job
        t0 = time.time()
        try:
            res = fn(*args)
            return name, res, {"ok": True, "n": len(res), "s": round(time.time() - t0, 1)}
        except Exception as e:  # noqa: BLE001 - a dead source is reported, never fatal
            return name, [], {"ok": False, "err": f"{type(e).__name__}: {e}"[:160]}
    items, status = [], {}
    with ThreadPoolExecutor(max_workers=10) as ex:
        for name, res, st in ex.map(one, jobs):
            items += [i for i in res if i.title and i.t]
            status[name] = st
    return items, status


# ======================================================================= scoring
_NORM = re.compile(r"[^a-z0-9 ]")


def dedupe(items: list[Item]) -> list[Item]:
    """Same story from several feeds -> keep the most credible copy (earliest if tied)."""
    best: dict[str, Item] = {}
    for it in sorted(items, key=lambda i: (-SOURCE_WEIGHT.get(i.src, 0.5), i.t)):
        words = _NORM.sub(" ", it.title.lower().split(" - ")[0]).split()
        key = " ".join(sorted(set(w for w in words if len(w) > 3))[:8])
        if key and key not in best:
            best[key] = it
    return list(best.values())


def score_news(items: list[Item], at: datetime, tagger: Tagger | None = None) -> dict[str, dict]:
    """Per ticker: news score -1..+1, how many stories/sources, catalysts and the top stories."""
    per: dict[str, dict] = defaultdict(lambda: {"raw": 0.0, "n": 0, "srcs": set(), "cats": defaultdict(float), "top": []})
    for it in items:
        if sum(ord(ch) > 0x2FF for ch in it.title) > 3 or LAW_FIRM.search(it.title):   # not English / law-firm ads
            continue
        if it.src == "google" and not BUSINESS.search(it.title):                       # everyday stories about a brand
            continue
        syms = tagger.tag(it) if tagger else it.syms
        if not syms or len(syms) > MAX_SYMBOLS_PER_ITEM:
            continue
        d, s, cats = it.pre if it.pre else read_headline(it.title, it.summary)
        if it.src == "sec":
            for code in it.summary.split():
                if code in SEC_ITEM_DIR:
                    name, dd, ss = SEC_ITEM_DIR[code]
                    d, s, cats = dd, max(s, ss), cats + [name]
        age_h = max(0.0, (at - it.t).total_seconds() / 3600)
        fresh = 0.5 ** (age_h / HALF_LIFE_H)
        w = SOURCE_WEIGHT.get(it.src, 0.5) * fresh / (1 + 0.3 * (len(syms) - 1))   # shared stories count less
        if CONTENT_FARMS.search(it.title):
            w *= 0.4
        for sym in syms:
            p = per[sym]
            p["raw"] += d * s * w
            p["n"] += 1
            p["srcs"].add(it.src)
            for c in cats:
                p["cats"][c] += d * s * w if d else w * 0.01
            p["top"].append((abs(d * s * w) + 0.01 * w, it, d, cats))
    out = {}
    for sym, p in per.items():
        top = sorted(p["top"], key=lambda x: -x[0])[:6]
        # the three strongest stories decide (a pile of weak opinion pieces must not add up to a catalyst)
        out[sym] = {"news": round(math.tanh(sum(x[2] * x[0] for x in top[:3] if x[2]) * 1.2), 3), "n": p["n"], "sources": len(p["srcs"]),
                    "catalysts": [c for c, _ in sorted(p["cats"].items(), key=lambda kv: -abs(kv[1])) if c != "tone"][:4],
                    "stories": [{"title": it.title if it.src != "benzinga" else None, "src": it.publisher or it.src,
                                 "feed": it.src, "url": it.url, "t": it.t.astimezone(NY).strftime("%m-%d %H:%M"),
                                 "dir": dd, "why": cats[:2]} for _, it, dd, cats in top]}
    # AI spill-over: the strongest AI story moves the rest of the group a little
    ai = [(s, v["news"]) for s, v in out.items() if s in AI_COMPLEX and abs(v["news"]) >= 0.5]
    if ai:
        lead, val = max(ai, key=lambda x: abs(x[1]))
        for s in AI_COMPLEX:
            if s != lead:
                v = out.setdefault(s, {"news": 0.0, "n": 0, "sources": 0, "catalysts": [], "stories": []})
                v["news"] = round(max(-1, min(1, v["news"] + AI_SPILL * val)), 3)
                v["spill"] = lead
    return out


def combine(news: float, gap: float | None, trend: float | None, has_news: bool = True) -> dict:
    g = math.tanh((gap or 0) / GAP_FULL)
    tr = math.tanh((trend or 0) / TREND_FULL)
    score = W_NEWS * news + W_GAP * g + W_TREND * tr
    if gap is None:
        read = "no pre-market"
    elif abs(news) < MIN_NEWS:
        read = ("weak news" if has_news else "no story") if abs(gap) >= 0.02 else "quiet"
    elif abs(gap) < 0.003:
        read = "unpriced"
    elif (gap > 0) == (news > 0):
        read = "confirmed"
    else:
        read = "fighting"
    return {"score": round(score, 3), "read": read}


# ======================================================================= pre-market
def premarket(symbols: list[str], day: str, prev_close: dict[str, float]) -> dict[str, dict]:
    """Last pre-market price, gap vs yesterday's close, pre-market VWAP and dollar volume."""
    sys.path.insert(0, str(ENGINE))
    from open_breakout import fetch  # noqa: E402 - shared Alpaca bar loader
    start = datetime.fromisoformat(day + "T04:00").replace(tzinfo=NY)
    end = min(datetime.now(timezone.utc), datetime.fromisoformat(day + "T09:30").replace(tzinfo=NY).astimezone(timezone.utc))
    bars: dict[str, list] = {}
    if end <= start + timedelta(minutes=1):          # before 04:00 New York: no pre-market yet
        return {}
    for i in range(0, len(symbols), 100):
        bars.update(fetch(symbols[i:i + 100], "1Min", _iso(start), _iso(end)))
    return {s: pm_facts(b, prev_close.get(s)) for s, b in bars.items() if b}


def pm_facts(bars: list[dict], pc: float | None) -> dict:
    vol = sum(b["v"] for b in bars)
    vwap = sum(b.get("vw", b["c"]) * b["v"] for b in bars) / vol if vol else None
    last = bars[-1]["c"]
    return {"last": last, "pc": pc, "gap": (last / pc - 1) if pc else None,
            "trend": (last / vwap - 1) if vwap else None, "usd": round(vol * (vwap or last))}


def prev_closes(symbols: list[str], day: str) -> tuple[dict[str, float], str]:
    """Yesterday's regular-session close per symbol, and that session's date."""
    js = _alpaca("/v2/stocks/snapshots", {"symbols": ",".join(symbols), "feed": "sip"})
    out, pd = {}, ""
    for s, snap in js.items():
        daily, prev = snap.get("dailyBar") or {}, snap.get("prevDailyBar") or {}
        # before the open, dailyBar can still be yesterday's bar
        bar = daily if daily.get("t", "")[:10] < day else prev
        if bar.get("c"):
            out[s] = bar["c"]
            pd = max(pd, bar["t"][:10])
    return out, pd


# ======================================================================= the scan
def scan(now: datetime, demo: bool = False) -> dict:
    names = load_names()
    sp100 = load_sp100()
    tagger = Tagger(names)
    day = now.astimezone(NY).date().isoformat()
    universe = sorted(names)

    if demo:
        items, status, pm, mv, prev_day = demo_data(now, universe)
    else:
        closes: dict[str, float] = {}
        prev_day = ""
        for i in range(0, len(universe), 200):
            c, pd = prev_closes(universe[i:i + 200], day)
            closes.update(c)
            prev_day = max(prev_day, pd)
        since = datetime.fromisoformat((prev_day or day) + "T16:00").replace(tzinfo=NY)
        if since >= now:
            since = now - timedelta(hours=18)
        broad = [("benzinga", alpaca_news, since, now), ("sec 8-K", sec_8k), ("stocktwits", stocktwits),
                 ("finnhub general", finnhub, None, now)]
        broad += [(f"{pub} {k}", rss, url, src, pub) for k, (src, pub, url) in enumerate(BROAD_FEEDS)]
        broad += [(f"reddit {s}", reddit, s) for s in REDDIT]
        items, status = run_jobs(broad)
        items = [i for i in items if i.t >= since]
        hot = {s for i in items for s in tagger.tag(i)}
        extras = set(load_extras())
        deep_syms = sorted(extras) + sorted((sp100 | (hot & set(universe))) - extras)[:300]
        deep = [(f"yahoo {s}", yahoo, s) for s in deep_syms]
        deep += [(f"google {s}", google, s, _SUFFIX.sub("", names[s]).strip(" ,.")) for s in deep_syms]
        if os.getenv("FINNHUB_API_KEY"):
            deep += [(f"finnhub {s}", finnhub, s, now) for s in deep_syms]
        more, st2 = run_jobs(deep)
        items += [i for i in more if i.t >= since]
        status.update(summarise_status(st2))
        try:
            mv = movers()
        except Exception as e:  # noqa: BLE001
            mv, status["alpaca movers"] = {}, {"ok": False, "err": str(e)[:160]}
        before_open = now.astimezone(NY).hour * 60 + now.astimezone(NY).minute < 570
        news_syms = sorted({s for i in items for s in tagger.tag(i)} & set(universe))
        want = sorted(set(news_syms) | sp100 | set(load_extras()) | {"SPY", "QQQ", "SMH", "IWM"})
        if before_open:
            try:
                cl, _ = prev_closes(["SPY", "QQQ", "SMH", "IWM"], day)
                closes.update(cl)
                pm = premarket(want, day, closes)
                status["alpaca pre-market"] = {"ok": True, "n": len(pm)}
            except Exception as e:  # noqa: BLE001 - the news still publishes without prices
                pm, status["alpaca pre-market"] = {}, {"ok": False, "err": f"{type(e).__name__}: {e}"[:160]}
        else:
            pm = {}

    items = dedupe(items)
    news = score_news(items, now, tagger)
    rows = []
    added = set(load_extras())
    for s in sorted(set(news) | {k for k in pm if k in names}):
        n = news.get(s, {"news": 0.0, "n": 0, "sources": 0, "catalysts": [], "stories": []})
        p = pm.get(s, {})
        c = combine(n["news"], p.get("gap"), p.get("trend"), n["n"] > 0)
        if abs(n["news"]) < MIN_NEWS and c["read"] not in ("no story", "weak news"):
            continue
        rows.append({"s": s, "name": names.get(s, s), "sp100": s in sp100, "added": s in added, "dir": "long" if c["score"] > 0 else "short",
                     **c, "news": n["news"], "stories_n": n["n"], "sources": n["sources"],
                     "catalysts": n["catalysts"], "spill": n.get("spill"),
                     "gap": _pct(p.get("gap")), "trend": _pct(p.get("trend")), "pm_usd": p.get("usd"),
                     "last": p.get("last"), "pc": p.get("pc"), "stories": n["stories"]})
    order = {"confirmed": 0, "unpriced": 1, "fighting": 2, "no pre-market": 3, "weak news": 4, "no story": 5}
    rows.sort(key=lambda r: (order.get(r["read"], 5), -abs(r["score"])))
    watch = [r for r in rows if r["read"] in ("confirmed", "unpriced", "no pre-market")][:8]

    macro = [{"title": i.title if i.src != "benzinga" else None, "src": i.publisher or i.src, "url": i.url,
              "t": i.t.astimezone(NY).strftime("%m-%d %H:%M"), "dir": read_headline(i.title)[0]}
             for i in sorted(items, key=lambda i: -i.t.timestamp()) if MACRO.search(i.title)
             and i.src not in ("reddit", "stocktwits")][:15]
    market = {e: {"gap": _pct(pm[e]["gap"]), "trend": _pct(pm[e]["trend"])} for e in ("SPY", "QQQ", "SMH", "IWM") if e in pm}
    no_story = []
    for side in ("gainers", "losers"):
        for m in mv.get(side, [])[:25]:
            sym = m.get("symbol", "")
            if sym not in news and m.get("price", 0) >= 5:
                no_story.append({"s": sym, "chg": round(m.get("percent_change", 0), 1), "price": m.get("price")})
    return {
        "generated": now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M+00:00"),
        "ny_time": now.astimezone(NY).strftime("%Y-%m-%d %H:%M"),
        "day": day, "news_since": prev_day + " 16:00 NY" if prev_day else None,
        "stories": len(items), "tagged": sum(v["n"] for v in news.values()),
        "watchlist": watch, "all": rows[:120], "market": market, "macro": macro,
        "moving_without_news": no_story[:20],
        "sources": status, "sources_ok": sum(1 for v in status.values() if v.get("ok")), "sources_total": len(status),
        "rules": __doc__.split("Per stock:")[1].split("    python")[0].strip(),
    }


def summarise_status(st: dict) -> dict:
    """Per-stock feeds collapse to one line each (yahoo: 98/100 ok)."""
    groups: dict[str, list] = defaultdict(list)
    for k, v in st.items():
        groups[k.split()[0]].append(v)
    return {f"{g} (per stock)": {"ok": any(x["ok"] for x in v), "n": sum(x.get("n", 0) for x in v),
                                 "feeds_ok": f"{sum(x['ok'] for x in v)}/{len(v)}"} for g, v in groups.items()}


def _pct(x: float | None) -> float | None:
    return None if x is None else round(100 * x, 2)


# ======================================================================= demo
def demo_data(now: datetime, universe: list[str]):
    import random
    rng = random.Random(now.date().toordinal())
    heads = [("NVDA", "Nvidia lands multibillion-dollar AI chip deal with OpenAI", 1),
             ("TSLA", "Tesla CFO to step down, company says", -1),
             ("AAPL", "Apple beats quarterly revenue estimates on strong iPhone sales", 1),
             ("BA", "Boeing faces new FAA probe after 737 MAX door incident", -1),
             ("JPM", "JPMorgan raises full-year guidance as trading revenue jumps", 1),
             ("PFE", "Pfizer announces $5 billion public offering of common stock", -1),
             ("AMD", "AMD upgraded to Buy at Goldman Sachs, price target raised to $250 from $200", 1),
             ("INTC", "Intel misses estimates, cuts outlook for the fourth quarter", -1)]
    items = []
    for s, h, _ in heads:
        items.append(Item(rng.choice(["benzinga", "cnbc", "yahoo", "globenewswire"]), h,
                          now - timedelta(minutes=rng.randint(10, 900)), "https://example.com/", "", [s], "demo"))
    items.append(Item("cnbc", "Stock futures rise ahead of CPI inflation report", now - timedelta(hours=1), "https://example.com/", "", [], "CNBC"))
    pm = {}
    for s, _, d in heads:
        pm[s] = {"last": 100.0, "pc": 100.0, "gap": d * rng.uniform(-0.005, 0.04), "trend": d * rng.uniform(-0.002, 0.006), "usd": 25_000_000}
    for e in ("SPY", "QQQ", "SMH", "IWM"):
        pm[e] = {"last": 1.0, "pc": 1.0, "gap": rng.uniform(-0.006, 0.006), "trend": rng.uniform(-0.002, 0.002), "usd": 1e9}
    mv = {"gainers": [{"symbol": "XYZ", "percent_change": 18.2, "price": 12.4}], "losers": []}
    status = {"demo": {"ok": True, "n": len(items)}}
    return items, status, pm, mv, (now - timedelta(days=1)).date().isoformat()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true")
    a = ap.parse_args()
    now = datetime.now(timezone.utc)
    ny_now = now.astimezone(NY)
    day_file = OUT_DIR / "days" / f"{ny_now.date().isoformat()}.json"
    if not a.demo and ny_now.hour * 60 + ny_now.minute >= 570 and day_file.exists():
        # summer-time duplicate of the 09:25 slot lands at 10:25: keep the pre-market scan
        print("after the open and today's morning scan exists - nothing to do")
        return
    res = scan(now, demo=a.demo)
    out = Path("/tmp/newsday-demo.json") if a.demo else OUT_DIR / "today.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, separators=(",", ":"), default=str))
    if not a.demo:
        (OUT_DIR / "days").mkdir(exist_ok=True)
        (OUT_DIR / "days" / f"{res['day']}.json").write_text(json.dumps(res, separators=(",", ":"), default=str))
    print(f"{res['stories']} stories, {res['sources_ok']}/{res['sources_total']} sources ok -> {out}")
    for r in res["watchlist"]:
        print(f"  {r['s']:6} {r['dir']:5} score {r['score']:+.2f}  news {r['news']:+.2f}  gap {r['gap']}%  {r['read']}  {', '.join(r['catalysts'])}")


if __name__ == "__main__":
    main()
