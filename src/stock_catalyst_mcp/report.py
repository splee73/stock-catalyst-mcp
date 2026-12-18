"""Build and render a watchlist diff report from the free sources."""

from __future__ import annotations

import datetime as dt
from typing import Iterable

from . import DISCLAIMER
from .sources import (KST, Meter, SourceError, collect_bluesky, collect_earnings_calendar,
                      collect_filings, collect_news, collect_quote, iso_kst)

MAX_TICKERS = 20
MATERIAL_FORMS = {"8-K", "8-K/A", "10-Q", "10-K", "S-3ASR", "S-4", "S-4/A"}


def normalize_tickers(tickers) -> list[str]:
    if isinstance(tickers, str):
        parts = tickers.replace(";", ",").split(",")
    else:
        parts = [str(t) for t in (tickers or [])]
    seen, out = set(), []
    for p in parts:
        t = p.strip().upper().lstrip("$")
        if t and t not in seen:
            seen.add(t)
            out.append(t)
    if not out:
        raise ValueError("Give at least one ticker, e.g. ['MU', 'NKE'].")
    if len(out) > MAX_TICKERS:
        raise ValueError(f"At most {MAX_TICKERS} tickers per run (got {len(out)}).")
    return out


def insider_sold_usd(filings: Iterable[dict]) -> float:
    return sum((f.get("transaction_summary", {}).get("open_market_sold_value_usd") or 0)
               for f in filings if f.get("form") in ("4", "4/A"))


def classify(ticker_row: dict) -> dict:
    quote = ticker_row.get("quote") or {}
    pm = (quote.get("premarket") or {}).get("change_pct")
    filings = ticker_row.get("new_sec_filings") or []
    forms = [f.get("form") for f in filings]
    sold = ticker_row.get("insider_open_market_sold_usd") or 0
    news = ticker_row.get("news") or {}
    spike = news.get("spike_x")
    social = ticker_row.get("social") or {}

    types, hits = [], []
    if any(f.get("form", "").startswith("8-K") and "2.02" in (f.get("items") or "") for f in filings):
        types.append("8-K 2.02 earnings release")
        hits.append("8-K item 2.02")
    if "10-Q" in forms:
        types.append("10-Q quarterly report")
    if "10-K" in forms:
        types.append("10-K annual report")
    if "S-3ASR" in forms:
        types.append("S-3ASR shelf registration")
    if any(f in forms for f in ("S-4", "S-4/A")):
        types.append("S-4/A merger registration")
    if sold > 0:
        types.append(f"Form 4 open-market sale ${sold / 1e6:.1f}M")
        hits.append(f"insider open-market sale ${sold / 1e6:.1f}M" + (" (>= $10M)" if sold >= 10_000_000 else ""))
    if news.get("capped") and (news.get("articles_window") or 0) >= 100:
        types.append("news count at 100+ cap")
    elif spike and spike >= 1.5:
        types.append(f"news spike {spike}x")
    if social.get("lower_bound") or (social.get("mentions_24h") or 0) >= 50:
        types.append("Bluesky mentions active")
    if pm is not None and abs(pm) >= 3:
        hits.append(f"premarket {pm:+.1f}%")
    d1 = (quote.get("last_close") or {}).get("change_pct")
    if d1 is not None and abs(d1) >= 5:
        hits.append(f"prior close {d1:+.1f}%")

    if ("8-K 2.02 earnings release" in types) and ((pm is not None and abs(pm) >= 3) or (spike and spike >= 2)):
        priority = "high"
    elif sold >= 10_000_000:
        priority = "high"
    elif types or any(f in MATERIAL_FORMS for f in forms) or sold > 0:
        priority = "medium"
    else:
        priority = "low"
    return {"priority": priority, "catalyst_types": types, "rule_hits": hits}


def build_report(tickers, window_hours: int = 24, exhibit_excerpt: bool = False) -> dict:
    tickers = normalize_tickers(tickers)
    window_hours = max(1, min(int(window_hours), 24 * 14))
    met = Meter()
    now = dt.datetime.now(dt.timezone.utc)
    window_start = now - dt.timedelta(hours=window_hours)
    warnings: list[str] = []

    earnings = collect_earnings_calendar(met, tickers)
    rows = []
    for t in tickers:
        row: dict = {"ticker": t}
        try:
            filings, sec_meta = collect_filings(met, t, window_start, exhibit_excerpt=exhibit_excerpt)
            row["new_sec_filings"] = filings
            row["cik"] = sec_meta["cik"]
            row["insider_open_market_sold_usd"] = insider_sold_usd(filings)
        except SourceError as e:
            row["new_sec_filings"] = []
            warnings.append(f"{t}: SEC — {e}")
        try:
            row["quote"] = collect_quote(met, t)
        except SourceError as e:
            row["quote"] = {}
            warnings.append(f"{t}: quote — {e}")
        company = (row.get("quote") or {}).get("name") or ""
        try:
            row["news"] = collect_news(met, t, window_hours, now)
        except SourceError as e:
            row["news"] = {}
            warnings.append(f"{t}: news — {e}")
        try:
            row["social"] = collect_bluesky(met, t, company, now)
        except SourceError as e:
            row["social"] = {}
            warnings.append(f"{t}: Bluesky — {e}")
        row["earnings_calendar_upcoming"] = (earnings.get("matched") or {}).get(t, [])
        row["signal"] = classify(row)
        rows.append(row)

    report = {
        "schema_version": "0.1",
        "generated_at_utc": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "generated_at_kst": iso_kst(now),
        "window_hours": window_hours,
        "window": {"from_utc": window_start.strftime("%Y-%m-%dT%H:%M:%SZ"),
                   "from_kst": iso_kst(window_start),
                   "to_kst": iso_kst(now)},
        "watchlist": tickers,
        "diff_mode": "window scan — this server keeps no baseline; everything accepted inside the window is listed. "
                     "Run it from a scheduler or your agent's memory to compare against yesterday's output.",
        "tickers": rows,
        "warnings": warnings,
        "cost_metrics": met.summary(),
        "disclaimer": DISCLAIMER,
    }
    return report


# ------------------------------------------------------------------------- render
def _fmt_pct(v):
    return "—" if v is None else f"{v:+.1f}%"


def _fmt_usd(v):
    if not v:
        return "$0"
    return f"${v / 1e6:.1f}M" if v >= 1e6 else f"${v / 1e3:.0f}K"


def render_markdown(report: dict, max_headlines: int = 3) -> str:
    r = report
    lines: list[str] = []
    lines.append(f"# Watchlist diff — {', '.join(r['watchlist'])}")
    lines.append("")
    lines.append(f"Window: last {r['window_hours']}h ({r['window']['from_kst']} → {r['window']['to_kst']}) · "
                 f"built {r['generated_at_kst']}")
    lines.append(f"_{r['disclaimer']}_")
    lines.append("")
    lines.append("| Ticker | Priority | What changed | Last close | Premarket | News | Bluesky 24h |")
    lines.append("|---|---|---|---|---|---|---|")
    for t in r["tickers"]:
        q = t.get("quote") or {}
        lc = q.get("last_close") or {}
        pm = (q.get("premarket") or {}).get("change_pct")
        news = t.get("news") or {}
        soc = t.get("social") or {}
        lb = " (≥)" if soc.get("lower_bound") else ""
        news_txt = (f"{news.get('articles_window')}+" if news.get("capped")
                    else str(news.get("articles_window", "—")))
        if news.get("spike_x"):
            news_txt += f" · {news['spike_x']}x"
        cat = "; ".join(t["signal"]["catalyst_types"]) or "nothing material"
        lines.append("| {tk} | {pr} | {cat} | {px} ({d1}) | {pm} | {news} | {bs}{lb} |".format(
            tk=t["ticker"], pr=t["signal"]["priority"].upper(), cat=cat,
            px=lc.get("price", "—"), d1=_fmt_pct(lc.get("change_pct")),
            pm=_fmt_pct(pm), news=news_txt, bs=soc.get("mentions_24h", "—"), lb=lb))
    lines.append("")
    for t in r["tickers"]:
        lines.append(f"## {t['ticker']} — {t['signal']['priority'].upper()}"
                     + (f" ({t.get('quote', {}).get('name')})" if t.get("quote", {}).get("name") else ""))
        filings = t.get("new_sec_filings") or []
        if filings:
            lines.append(f"**New SEC filings ({len(filings)})**")
            for f in filings:
                extra = ""
                if f.get("form") == "4":
                    s = f.get("transaction_summary") or {}
                    parts = []
                    if s.get("open_market_sold_shares"):
                        parts.append(f"open-market sold {s['open_market_sold_shares']:,.0f} sh = "
                                     f"{_fmt_usd(s.get('open_market_sold_value_usd'))}")
                    if s.get("tax_withholding_shares"):
                        parts.append(f"tax withholding {s['tax_withholding_shares']:,.0f} sh")
                    owner = ", ".join(o.get("name", "") for o in f.get("owners") or [])
                    extra = f" — {owner}" + (f" ({f.get('role')})" if f.get("role") else "")
                    if parts:
                        extra += ": " + "; ".join(parts)
                elif f.get("item_descriptions"):
                    extra = " — " + "; ".join(f"item {i['item']}: {i['description']}"
                                              for i in f["item_descriptions"])
                lines.append(f"- {f['accepted_kst']} · **{f['form']}**{extra} — {f.get('url') or f.get('index_url')}")
        else:
            lines.append("**New SEC filings:** none in window")
        if filings and "S-4/A" in [f.get("form") for f in filings]:
            lines.append("_S-4/A is usually a step in an already-announced deal — check the filing before "
                         "treating it as new news._")
        news = t.get("news") or {}
        if news:
            tone = news.get("tone") or {}
            lines.append(f"**News:** {news.get('articles_window')} in window vs {news.get('articles_previous')} "
                         f"previous ({'spike ' + str(news['spike_x']) + 'x' if news.get('spike_x') else 'spike n/a'}), "
                         f"headline tone {tone.get('net_tone_pct')} ({tone.get('positive_headlines')}+/"
                         f"{tone.get('negative_headlines')}−)")
            for h in (news.get("top_headlines") or [])[:max_headlines]:
                lines.append(f"  - [{h['title']}]({h['link']}) — {h['source']}, {h['published_utc']}")
        soc = t.get("social") or {}
        if soc:
            lines.append(f"**Bluesky:** {soc.get('mentions_24h')}{' (≥)' if soc.get('lower_bound') else ''} in 24h · "
                         f"cashtag {soc.get('cashtag_mentions_24h')} · {soc.get('mentions_6h')} in 6h")
            for s in (soc.get("sample_texts") or [])[:2]:
                lines.append(f"  - “{s['text']}”")
        if t.get("earnings_calendar_upcoming"):
            for e in t["earnings_calendar_upcoming"][:2]:
                lines.append(f"**Next earnings (Alpha Vantage calendar):** {e.get('reportDate')} "
                             f"(EPS est. {e.get('estimate') or 'n/a'})")
        if t.get("insider_open_market_sold_usd"):
            lines.append(f"**Open-market insider sold in window:** {_fmt_usd(t['insider_open_market_sold_usd'])}")
        lines.append("")
    cm = r.get("cost_metrics") or {}
    lines.append(f"---\nSources: SEC EDGAR · CNBC quote · Google News RSS · Bluesky searchPosts · "
                 f"Alpha Vantage calendar. {cm.get('http_requests')} HTTP requests, "
                 f"{cm.get('elapsed_seconds')}s, no paid plan: $0 cash.")
    if r.get("warnings"):
        lines.append("")
        lines.append("**Partial data:** " + " | ".join(r["warnings"]))
    lines.append("")
    lines.append(f"_{r['disclaimer']}_")
    return "\n".join(lines)


def render_ticker(report: dict, ticker: str) -> str:
    single = dict(report)
    single["tickers"] = [t for t in report["tickers"] if t["ticker"] == ticker]
    return render_markdown(single, max_headlines=5)
