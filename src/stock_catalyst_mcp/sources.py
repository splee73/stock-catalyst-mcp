"""Free public data sources used by Stock Catalyst.

Every source here is public and needs no paid plan:

1. SEC EDGAR (``data.sec.gov`` submissions + Archives documents). Public, free,
   but SEC requires a User-Agent that identifies the caller. Set
   ``STOCK_CATALYST_USER_AGENT`` (or ``SEC_USER_AGENT``) to your own
   "app/version (contact: you@example.com)" string — SEC answers HTTP 403 to
   generic library agents and to look-alike strings that are not a real contact.
2. CNBC quick quote (last close + pre-market extended quote). Public, unofficial.
3. Google News RSS search (article counts + headlines).
4. Bluesky ``app.bsky.feed.searchPosts`` (unauthenticated; max 100 posts per query).
5. Alpha Vantage ``EARNINGS_CALENDAR`` (demo key works for this endpoint; a free
   API key is 25 requests/day — set ``ALPHAVANTAGE_API_KEY`` to use yours).

None of this is investment advice.
"""

from __future__ import annotations

import csv
import datetime as dt
import gzip
import html
import io
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zoneinfo

KST = zoneinfo.ZoneInfo("Asia/Seoul")
UTC = dt.timezone.utc

DEFAULT_UA = "stock-catalyst-mcp/0.1 (contact: stock-catalyst-mcp@example.com)"
BROWSER_UA = "Mozilla/5.0 (compatible; stock-catalyst-mcp/0.1)"
SEC_HOME = "https://www.sec.gov"

FILING_FORMS = ("8-K", "8-K/A", "10-Q", "10-K", "S-3ASR", "S-4/A", "S-4", "4", "3", "144")


class SourceError(RuntimeError):
    """A source could not be read (network, HTTP error, bad payload)."""


# --------------------------------------------------------------------------- meter
class Meter:
    """Counts requests so a run can report what it actually cost."""

    def __init__(self) -> None:
        self.t0 = time.time()
        self.calls: list[dict] = []
        self.by_host: dict[str, dict] = {}

    def fetch(self, url: str, headers: dict, timeout: int = 30, max_retry: int = 2,
              pace: float = 0.1) -> bytes:
        host = urllib.parse.urlsplit(url).netloc
        attempt = 0
        while True:
            attempt += 1
            t = time.time()
            rec = {"host": host, "url": url, "attempt": attempt}
            try:
                req = urllib.request.Request(url, headers=headers)
                with urllib.request.urlopen(req, timeout=timeout) as r:
                    raw = r.read()
                    if r.headers.get("Content-Encoding") == "gzip":
                        raw = gzip.decompress(raw)
                    rec.update({"status": r.status, "bytes": len(raw), "sec": round(time.time() - t, 3)})
                self.calls.append(rec)
                h = self.by_host.setdefault(host, {"calls": 0, "bytes": 0, "errors": 0, "rate_limited": 0})
                h["calls"] += 1
                h["bytes"] += rec["bytes"]
                time.sleep(pace)
                return raw
            except urllib.error.HTTPError as e:
                rec.update({"status": e.code, "error": str(e), "sec": round(time.time() - t, 3)})
                self.calls.append(rec)
                h = self.by_host.setdefault(host, {"calls": 0, "bytes": 0, "errors": 0, "rate_limited": 0})
                h["calls"] += 1
                h["errors"] += 1
                if e.code == 429:
                    h["rate_limited"] += 1
                if attempt <= max_retry and e.code in (429, 500, 502, 503, 504):
                    time.sleep(2.0 * attempt)
                    continue
                raise SourceError(f"HTTP {e.code} from {host}: {url}") from e
            except Exception as e:  # network errors
                rec.update({"status": None, "error": repr(e), "sec": round(time.time() - t, 3)})
                self.calls.append(rec)
                h = self.by_host.setdefault(host, {"calls": 0, "bytes": 0, "errors": 0, "rate_limited": 0})
                h["calls"] += 1
                h["errors"] += 1
                if attempt <= max_retry:
                    time.sleep(2.0 * attempt)
                    continue
                raise SourceError(f"network error from {host}: {e}") from e

    def summary(self) -> dict:
        return {
            "http_requests": len(self.calls),
            "http_requests_by_host": self.by_host,
            "total_bytes": sum(c.get("bytes", 0) for c in self.calls),
            "elapsed_seconds": round(time.time() - self.t0, 1),
            "rate_limited_429": sum(c.get("status") == 429 for c in self.calls),
            "errors": sum(1 for c in self.calls if c.get("status") is None or (c.get("status") or 0) >= 400),
        }


def user_agent() -> str:
    return os.environ.get("STOCK_CATALYST_USER_AGENT") or os.environ.get("SEC_USER_AGENT") or DEFAULT_UA


# ------------------------------------------------------------------------- helpers
def iso_kst(d: dt.datetime) -> str:
    return d.astimezone(KST).strftime("%Y-%m-%d %H:%M KST")


def from_iso_z(s: str) -> dt.datetime:
    s = s.replace("Z", "+00:00")
    if "." in s:
        head, tail = s.split(".", 1)
        frac = re.sub(r"[^0-9]", "", tail)[:6].ljust(6, "0")
        s = f"{head}.{frac}+00:00"
    return dt.datetime.fromisoformat(s)


def strip_html_tokens(h: str) -> str:
    h = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", h, flags=re.S | re.I)
    t = re.sub(r"<[^>]+>", " ", h)
    return re.sub(r"\s+", " ", html.unescape(t)).strip()


def num(s):
    try:
        return float(str(s).replace(",", "").strip())
    except Exception:
        return None


LEGAL_SUFFIX = re.compile(
    r"(,?\s+(inc|incorporated|corp|corporation|co|company|holdings?|group|plc|ltd|limited|"
    r"technolog(y|ies)|labs?|the)\.?)+\.?$",
    re.I,
)


def clean_company_name(name: str) -> str:
    """'Micron Technology, Inc.' -> 'Micron'; 'Advanced Micro Devices, Inc.' -> 'Advanced Micro Devices'."""
    n = (name or "").strip().rstrip(".")
    n = re.sub(r",\s*(inc|corp|corporation|co|company|ltd|limited|plc)\.?$", "", n, flags=re.I).strip()
    n = re.sub(r"\s+(inc|corp|corporation|co|company|ltd|limited|plc)\.?$", "", n, flags=re.I).strip()
    n = re.sub(r"\s+technolog(y|ies)$", "", n, flags=re.I).strip()
    return n or (name or "").strip()


# ----------------------------------------------------------------------------- SEC
ITEM_DESC = {
    "1.01": "Entry into a Material Definitive Agreement",
    "2.02": "Results of Operations and Financial Condition (earnings release)",
    "2.05": "Costs Associated with Exit or Disposal Activities",
    "3.02": "Unregistered Sales of Equity Securities",
    "5.02": "Departure of Directors or Certain Officers",
    "5.07": "Submission of Matters to a Vote of Security Holders",
    "7.01": "Regulation FD Disclosure",
    "8.01": "Other Events",
    "9.01": "Financial Statements and Exhibits",
}
FORM_DESC = {
    "8-K": "Current report (8-K)",
    "8-K/A": "Current report amendment (8-K/A)",
    "10-Q": "Quarterly report (10-Q)",
    "10-K": "Annual report (10-K)",
    "S-3ASR": "Automatic shelf registration (S-3ASR)",
    "S-4/A": "Merger/proxy registration amendment (S-4/A)",
    "S-4": "Merger/proxy registration (S-4)",
    "4": "Insider ownership change (Form 4)",
    "3": "Initial insider ownership (Form 3)",
    "144": "Notice of proposed sale (Form 144)",
}

_TICKER_MAP: dict[str, dict] | None = None


def sec_ticker_map(met: Meter) -> dict[str, dict]:
    """ticker -> {cik, title} from SEC's public company_tickers.json (cached per process)."""
    global _TICKER_MAP
    if _TICKER_MAP is None:
        raw = met.fetch(f"{SEC_HOME}/files/company_tickers.json",
                        {"User-Agent": user_agent(), "Accept-Encoding": "gzip"}, timeout=40)
        data = json.loads(raw.decode("utf-8", "ignore"))
        _TICKER_MAP = {row["ticker"].upper(): {"cik": f"{int(row['cik_str']):010d}", "title": row["title"]}
                       for row in data.values()}
    return _TICKER_MAP


def parse_form4(xml_text: str):
    root = ET.fromstring(xml_text)

    def txt(el, path):
        e = el.find(path)
        return (e.text or "").strip() if e is not None and e.text else ""

    owners = []
    for ro in root.findall(".//reportingOwner"):
        rel = ro.find("reportingOwnerRelationship")
        owners.append({
            "name": txt(ro, "reportingOwnerId/rptOwnerName"),
            "isDirector": txt(rel, "isDirector") if rel is not None else "",
            "isOfficer": txt(rel, "isOfficer") if rel is not None else "",
            "officerTitle": txt(rel, "officerTitle") if rel is not None else "",
            "isTenPercentOwner": txt(rel, "isTenPercentOwner") if rel is not None else "",
        })
    txns = []
    for t in root.findall(".//nonDerivativeTransaction"):
        shares = num(txt(t, "transactionAmounts/transactionShares/value"))
        price = num(txt(t, "transactionAmounts/transactionPricePerShare/value"))
        txns.append({
            "date": txt(t, "transactionDate/value"),
            "code": txt(t, "transactionCoding/transactionCode"),
            "ad": txt(t, "transactionAmounts/transactionAcquiredDisposedCode/value"),
            "shares": shares,
            "price_per_share": price,
            "value_usd": round(shares * price, 2) if shares is not None and price is not None else None,
        })
    sold = [x for x in txns if x["code"] == "S" and x["ad"] == "D"]
    withheld = [x for x in txns if x["code"] == "F" and x["ad"] == "D"]
    acquired = [x for x in txns if x["ad"] == "A"]
    summary = {
        "open_market_sold_shares": sum(x["shares"] or 0 for x in sold),
        "open_market_sold_value_usd": round(sum(x["value_usd"] or 0 for x in sold), 2),
        "tax_withholding_shares": sum(x["shares"] or 0 for x in withheld),
        "tax_withholding_value_usd": round(sum(x["value_usd"] or 0 for x in withheld), 2),
        "acquired_shares": sum(x["shares"] or 0 for x in acquired),
    }
    role = ""
    if owners:
        o = owners[0]
        role = o.get("officerTitle") or ("Director" if o.get("isDirector") == "1" else
                                        ("10% owner" if o.get("isTenPercentOwner") == "1" else "insider"))
    return owners, txns, summary, role


def collect_filings(met: Meter, ticker: str, window_start: dt.datetime,
                    exhibit_excerpt: bool = False) -> tuple[list[dict], dict]:
    """Filings accepted inside (window_start, now]. Returns (filings, meta)."""
    tmap = sec_ticker_map(met)
    row = tmap.get(ticker.upper())
    if not row:
        raise SourceError(f"{ticker}: not in SEC company_tickers.json (only US-listed filers are covered)")
    cik = row["cik"]
    sub = json.loads(met.fetch(f"https://data.sec.gov/submissions/CIK{cik}.json",
                               {"User-Agent": user_agent(), "Accept-Encoding": "gzip"},
                               timeout=40, pace=0.15).decode("utf-8", "ignore"))
    r = sub["filings"]["recent"]
    filings: list[dict] = []
    total_recent = len(r["form"])
    for i in range(total_recent):
        form = r["form"][i]
        accepted = from_iso_z(r["acceptanceDateTime"][i])
        if accepted < window_start:
            break  # the recent list is newest-first
        if form not in FILING_FORMS:
            continue
        acc = r["accessionNumber"][i]
        acc_nodash = acc.replace("-", "")
        primary = r["primaryDocument"][i] or ""
        items_raw = r["items"][i] if "items" in r else ""
        base = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc_nodash}/"
        item = {
            "form": form,
            "filing_date": r["filingDate"][i],
            "accepted_utc": accepted.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "accepted_kst": iso_kst(accepted),
            "accession": acc,
            "primary_document": primary,
            "items": items_raw,
            "description": FORM_DESC.get(form, form),
            "index_url": base + f"{acc}-index.htm",
        }
        if form.startswith("8-K"):
            codes = [c.strip() for c in items_raw.split(",") if c.strip()]
            item["item_descriptions"] = [{"item": c, "description": ITEM_DESC.get(c, c)} for c in codes]
        if form == "4":
            raw_name = primary.split("/")[-1]
            xml_bytes = met.fetch(base + raw_name, {"User-Agent": user_agent()}, timeout=40, pace=0.15)
            owners, txns, summary, role = parse_form4(xml_bytes.decode("utf-8", "ignore"))
            item.update({"url": base + raw_name, "owners": owners, "role": role,
                         "transactions": txns, "transaction_summary": summary})
        elif form in ("8-K", "8-K/A") and "2.02" in items_raw and exhibit_excerpt:
            try:
                idx = json.loads(met.fetch(base + "index.json", {"User-Agent": user_agent()},
                                           timeout=40, pace=0.15))
                ex = [it["name"] for it in idx["directory"]["item"]
                      if re.search(r"(ex99|exhibit99|ex-99)", it["name"], re.I)
                      and it["name"].lower().endswith((".htm", ".html"))]
                if ex:
                    item["exhibit_url"] = base + ex[0]
                    item["exhibit_excerpt"] = strip_html_tokens(
                        met.fetch(item["exhibit_url"], {"User-Agent": user_agent()},
                                  timeout=40, pace=0.15).decode("utf-8", "ignore"))[:1500]
            except SourceError:
                pass
            item.setdefault("url", item["index_url"])
        else:
            item["url"] = item["index_url"] if form not in ("S-3ASR", "S-4/A", "S-4") else base + primary
        filings.append(item)
    meta = {"cik": cik, "sec_title": row["title"], "recent_filings_scanned": total_recent}
    return filings, meta


# -------------------------------------------------------------------------- quote
def collect_quote(met: Meter, ticker: str) -> dict:
    url = (f"https://quote.cnbc.com/quote-html-webservice/quote.htm?symbols={urllib.parse.quote(ticker)}"
           "&requestMethod=quick&noform=1&partnerId=2&fund=1&exthrs=1&output=json")
    d = json.loads(met.fetch(url, {"User-Agent": BROWSER_UA}, timeout=30).decode("utf-8", "ignore"))
    qq = d["QuickQuoteResult"]["QuickQuote"]
    q = qq[0] if isinstance(qq, list) else qq
    ex = q.get("ExtendedMktQuote") or {}
    return {
        "source": "CNBC quick quote (quote.cnbc.com, unofficial public endpoint)",
        "name": q.get("name"),
        "exchange": q.get("exchange"),
        "currency": q.get("currencyCode"),
        "market_status": q.get("curmktstatus"),
        "as_of_quote_time": q.get("responseTime"),
        "last_close": {"date": q.get("last_time"), "price": num(q.get("last")),
                       "change_pct": num(q.get("change_pct"))},
        "premarket": ({"type": ex.get("type") or q.get("curmktstatus"), "price": num(ex.get("last")),
                       "change_pct": num(ex.get("change_pct")), "time": ex.get("last_time")}
                      if ex.get("last") else None),
    }


# --------------------------------------------------------------------------- news
POS_WORDS = ["beat", "beats", "record", "surge", "jump", "jumps", "rally", "rise", "rises", "gain", "gains",
             "upgrade", "raise", "raises", "boost", "boosts", "strong", "growth", "wins", "win", "outperform",
             "rebound", "bullish", "higher", "top pick", "sold out", "expands", "approval", "approved"]
NEG_WORDS = ["miss", "misses", "cut", "cuts", "fall", "falls", "falling", "drop", "drops", "decline", "declines",
             "slump", "weak", "weakness", "warn", "warns", "lawsuit", "probe", "settlement", "crash", "halt",
             "slide", "slides", "sliding", "downgrade", "risk", "risks", "loss", "losses", "lower", "layoff",
             "layoffs", "job cuts", "sell", "sells", "sinks", "disaster", "underwhelm", "underwhelms", "pressure",
             "trouble", "worst", "slowing"]
POS_RE = re.compile(r"\b(" + "|".join(re.escape(w) for w in sorted(POS_WORDS, key=len, reverse=True)) + r")\b", re.I)
NEG_RE = re.compile(r"\b(" + "|".join(re.escape(w) for w in sorted(NEG_WORDS, key=len, reverse=True)) + r")\b", re.I)


def parse_rss_items(raw: bytes) -> list[dict]:
    root = ET.fromstring(raw)
    items = []
    for it in root.findall(".//item"):
        pub = it.findtext("pubDate") or ""
        try:
            d = dt.datetime.strptime(pub, "%a, %d %b %Y %H:%M:%S %Z").replace(tzinfo=UTC)
        except Exception:
            d = None
        src_el = it.find("source")
        items.append({"title": (it.findtext("title") or "").strip(),
                      "source": src_el.text if src_el is not None else "",
                      "published_utc": d.strftime("%Y-%m-%dT%H:%M:%SZ") if d else pub,
                      "_dt": d,
                      "link": (it.findtext("link") or "").strip()})
    return items


def _gnews(met: Meter, query: str) -> list[dict]:
    url = "https://news.google.com/rss/search?" + urllib.parse.urlencode(
        {"q": query, "hl": "en-US", "gl": "US", "ceid": "US:en"})
    return parse_rss_items(met.fetch(url, {"User-Agent": BROWSER_UA}, timeout=30))


def collect_news(met: Meter, ticker: str, window_hours: int, now: dt.datetime,
                 top_n: int = 5) -> dict:
    secs = window_hours * 3600
    q_win = f"{ticker} stock when:{max(1, round(window_hours / 24))}d"
    items_win = _gnews(met, q_win)
    in_win = [it for it in items_win if it["_dt"] and (now - it["_dt"]).total_seconds() <= secs]

    end = (now - dt.timedelta(seconds=secs)).date()
    start = (end - dt.timedelta(days=max(1, round(window_hours / 24))))
    q_prev = f"{ticker} stock after:{start.isoformat()} before:{end.isoformat()}"
    items_prev = _gnews(met, q_prev)

    pos = sum(1 for it in in_win if NEG_RE.search(it["title"]) is None and POS_RE.search(it["title"]))
    neg = sum(1 for it in in_win if NEG_RE.search(it["title"]))
    capped = len(items_win) >= 100 or len(items_prev) >= 100
    spike = None if capped or not items_prev else round(len(in_win) / len(items_prev), 2)
    top = sorted(in_win, key=lambda x: x["_dt"] or dt.datetime(1970, 1, 1, tzinfo=UTC), reverse=True)[:top_n]
    for it in items_win + items_prev:
        it.pop("_dt", None)
    return {
        "source": "Google News RSS search",
        "query_window": q_win,
        "articles_window": len(in_win),
        "capped": capped,
        "query_previous": q_prev,
        "articles_previous": len(items_prev),
        "spike_x": spike,
        "tone": {"articles_scored": len(in_win), "positive_headlines": pos, "negative_headlines": neg,
                 "net_tone_pct": round((pos - neg) / max(1, len(in_win)) * 100, 1),
                 "method": "deterministic lexicon on headlines — one ingredient, not a sentiment product"},
        "top_headlines": [{"title": it["title"], "source": it["source"],
                           "published_utc": it["published_utc"], "link": it["link"]} for it in top],
    }


# ------------------------------------------------------------------------ Bluesky
def collect_bluesky(met: Meter, ticker: str, company: str, now: dt.datetime) -> dict:
    short = clean_company_name(company) if company else ticker
    queries = list(dict.fromkeys([f"${ticker}", ticker, short]))[:3]
    posts: dict[str, dict] = {}
    per_q = []
    for q in queries:
        url = "https://api.bsky.app/xrpc/app.bsky.feed.searchPosts?" + urllib.parse.urlencode(
            {"q": q, "limit": 100, "sort": "latest"})
        try:
            d = json.loads(met.fetch(url, {"User-Agent": BROWSER_UA}, timeout=30, pace=0.25)
                           .decode("utf-8", "ignore"))
        except SourceError as e:
            per_q.append({"query": q, "error": str(e)})
            continue
        ps = d.get("posts", [])
        ages = []
        for p in ps:
            posts.setdefault(p["cid"], p)
            ca = p.get("record", {}).get("createdAt")
            if ca:
                ages.append((now - from_iso_z(ca)).total_seconds() / 3600)
        per_q.append({"query": q, "returned": len(ps),
                      "covered_hours": round(max(ages), 1) if ages else None,
                      "capped_at_100": len(ps) >= 100,
                      "capped_within_24h": len(ps) >= 100 and bool(ages) and max(ages) < 24})
    cashtag_re = re.compile(r"\$" + re.escape(ticker) + r"\b", re.I)
    name_l = short.lower()

    def matches(p):
        txt = p.get("record", {}).get("text", "") or ""
        return bool(cashtag_re.search(txt)) or (name_l and name_l in txt.lower())

    sel = []
    for p in posts.values():
        ca = p.get("record", {}).get("createdAt")
        if not ca or not matches(p):
            continue
        sel.append(((now - from_iso_z(ca)).total_seconds() / 3600, p, bool(cashtag_re.search(p["record"].get("text", "")))))
    capped24 = any(q.get("capped_within_24h") for q in per_q)
    return {
        "source": "Bluesky app.bsky.feed.searchPosts (unauthenticated)",
        "queries": per_q,
        "unique_posts_retrieved": len(posts),
        "matched_posts": len(sel),
        "mentions_6h": sum(1 for a, _, _ in sel if a <= 6),
        "mentions_24h": sum(1 for a, _, _ in sel if a <= 24),
        "cashtag_mentions_24h": sum(1 for a, _, c in sel if c and a <= 24),
        "lower_bound": capped24,
        "method_note": "max 100 posts per query (cursor page 2 is 403); when the cap is hit inside 24h the "
                       "count is a lower bound (>=). Keyword search includes non-financial chatter.",
        "sample_texts": [{"published_utc": p["record"]["createdAt"], "has_cashtag": c,
                          "text": (p["record"].get("text") or "").replace("\n", " ")[:160]}
                         for _, p, c in sorted(sel, key=lambda x: (not x[2], x[0]))[:3]],
    }


# ----------------------------------------------------------------------- earnings
def collect_earnings_calendar(met: Meter, tickers: list[str]) -> dict:
    key = os.environ.get("ALPHAVANTAGE_API_KEY", "demo")
    url = f"https://www.alphavantage.co/query?function=EARNINGS_CALENDAR&horizon=3month&apikey={key}"
    try:
        raw = met.fetch(url, {"User-Agent": BROWSER_UA}, timeout=40).decode("utf-8", "ignore")
        rows = list(csv.DictReader(io.StringIO(raw)))
    except SourceError as e:
        return {"source": "Alpha Vantage EARNINGS_CALENDAR", "error": str(e), "matched": {}}
    want = {t.upper() for t in tickers}
    matched: dict[str, list] = {}
    for row in rows:
        sym = (row.get("symbol") or "").upper()
        if sym in want:
            matched.setdefault(sym, []).append({k: row.get(k) for k in
                                                ("symbol", "name", "reportDate", "fiscalDateEnding",
                                                 "estimate", "currency", "timeOfTheDay")})
    return {"source": "Alpha Vantage EARNINGS_CALENDAR", "horizon": "3month",
            "matched": matched, "rows_total": len(rows)}
