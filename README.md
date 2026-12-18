# Stock Catalyst — watchlist catalyst diff over MCP

**Not investment advice / 투자 조언이 아닙니다.** Everything here is aggregated public data for
information only. Prices move, filings are amended, sources rate-limit. Verify before acting.

A local [MCP](https://modelcontextprotocol.io) server that answers one question for a watchlist:
**what changed since yesterday** — new SEC filings, insider trades, news volume, social chatter and the
pre-market move, as one page your agent can read.

> **Building this for your own agent? Answer 4 questions (30 seconds) →**
> **[Demand survey / waitlist](https://github.com/splee73/stock-catalyst-mcp/issues/new?template=demand-survey.yml)**
> (price model · watchlist size · run frequency · would you pay)

A real run (watchlist `MU, NKE, AMD`, the 24h before the 2026-12-18 close) returned this shape:

```
$ watchlist_diff(["MU", "NKE", "AMD"])

| Ticker | Priority | What changed                                        | Last close    | Premarket |
|--------|----------|-----------------------------------------------------|---------------|-----------|
| MU     | HIGH     | 8-K 2.02 earnings release; 10-Q quarterly report; … | $859.81 (+7.2%) | -5.7%   |
| NKE    | HIGH     | 8-K 2.02 earnings release; news spike 2.32x         | $34.01 (+1.3%)  | -3.1%   |
| AMD    | HIGH     | Form 4 open-market sale $20.6M                      | $507.18 (+11.6%)| -2.1%   |
```

(Values are that run's snapshot, not live quotes. Run it yourself for today.)

A real dated run is in [`sample-report-2026-12-18.md`](sample-report-2026-12-18.md) with its machine copy
[`sample-output.json`](sample-output.json) — 5 tickers, 24.3h window, 12 new SEC filings, every filing
linked to its EDGAR original.

## Why a diff, not another quote API

| | Alpha Vantage Premium | Finnhub Fundamental-1 | Stock Catalyst (this server) |
|---|---|---|---|
| Price | **$49.99/mo** | **$50/mo** per market, billed quarterly | **$0** — local, no account |
| What you get | quotes, fundamentals, news sentiment | news/social sentiment, fundamentals, filings | **only what changed**: new filings + insider trades + news spike + chatter + pre-market |
| Insider trades parsed | raw filing text | raw filing text | Form 4 broken into sold/withheld/acquired shares and $ value |
| Agent-native | REST, you write the wrapper | REST | **MCP tool, runs on your machine** |
| Rate limits | 75 req/min premium | 60 calls/min | SEC fair-access 10 req/s, others unpaced |

The point is not sentiment scoring ($29–50/mo is a crowded market). It is the **delta**: an 8-K that
landed after the close, a CEO sale filed the next morning, a news count that doubled overnight.

## Install

Python 3.10+. No API key, no account, no payment.

**Run once with `uvx` (nothing to install):**

```bash
uvx --from git+https://github.com/splee73/stock-catalyst-mcp stock-catalyst-mcp
```

**Claude Desktop / Claude Code** (`claude_desktop_config.json` or `.mcp.json`):

```json
{
  "mcpServers": {
    "stock-catalyst": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/splee73/stock-catalyst-mcp", "stock-catalyst-mcp"]
    }
  }
}
```

**Cursor** (`.cursor/mcp.json`): same block. A ready rule file is in
[`.cursor/rules/stock-catalyst.mdc`](.cursor/rules/stock-catalyst.mdc).

**From a clone, for development:**

```bash
git clone https://github.com/splee73/stock-catalyst-mcp
cd stock-catalyst-mcp
python -m venv .venv && . .venv/bin/activate
pip install -e .
stock-catalyst-mcp            # speaks JSON-RPC over stdio
```

**Set your own SEC contact** (SEC answers HTTP 403 to unattributed agents; the default is a placeholder):

```bash
export STOCK_CATALYST_USER_AGENT="your-app/0.1 (contact: you@example.com)"
```

## Tools

| Tool | Arguments | Returns |
|---|---|---|
| `watchlist_diff` | `tickers` (list or `"MU,NKE"`, max 20) · `window_hours` (default 24, max 336) | one-page markdown: priority table + per-ticker filings with EDGAR links, news spike, headline tone, Bluesky counts, pre-market |
| `ticker_catalysts` | `ticker` · `window_hours` · `include_earnings_excerpt` (default false) | one ticker in detail, Form 4 sold/withheld/acquired breakdown, optional verbatim 8-K 2.02 exhibit excerpt |

Priority rules are printed with the data, not hidden:

- **HIGH** — 8-K item 2.02 earnings release with |pre-market| ≥ 3% or news ≥ 2×, **or** open-market
  insider sale ≥ $10M
- **MEDIUM** — other material filing (10-Q, 10-K, S-3ASR, S-4/A), or an insider sale under $10M
- **LOW** — nothing material in the window

## Sources and their honest limits

| Source | Auth | Limit seen |
|---|---|---|
| SEC EDGAR (`data.sec.gov` submissions, Archives, Form 4 XML) | none, User-Agent required | fair access ≤10 req/s |
| CNBC quick quote (last close + pre-market) | none | unofficial endpoint, no published limit |
| Google News RSS search | none | 100 items per query; short-window 429s (retried) |
| Bluesky `app.bsky.feed.searchPosts` | none | max 100 posts/query, cursor page 2 is 403 → counts marked `≥` |
| Alpha Vantage `EARNINGS_CALENDAR` | demo key works; free key 25 req/day | 1 call per run |

Known gaps: US-listed filers only (SEC CIK map); keyword chatter includes non-financial brand talk;
headline tone is a word list, an ingredient not a product; pre-market values are a snapshot before the
open; a window scan does not deduplicate against a previous run (your scheduler or agent memory does
that — keep yesterday's output and diff it).

## What the survey is about

This server is free and MIT-licensed. A hosted version is being considered — same diff, no local
Python, a stable schedule, and an HTTP/MCP endpoint for cloud agents. Before building it we are asking
whether anyone wants it, and at what price:

| Option | Cost for one day | Cost for a month of daily runs |
|---|---|---|
| `$0.05` per ticker (pay per report) | 10 tickers = **$0.50/day** | ~$15 (cap: 20 tickers = **$1.00/run**) |
| `$9/mo` subscription | — | flat, up to 10 tickers |
| `$19/mo` subscription | — | flat, up to 30 tickers |
| Free only | — | — |

Price compared: Alpha Vantage $49.99/mo, Finnhub $50/mo, sentiment APIs $29–50/mo.

**[Answer the 4-question survey →](https://github.com/splee73/stock-catalyst-mcp/issues/new?template=demand-survey.yml)**
(price model · watchlist size · daily or weekly · would you pay). More detail in
[`PRICING.md`](PRICING.md). Survey answers are public GitHub issues — leave out anything you would not
post publicly; a ticker list and a price opinion is all that is asked.

## Files

| Path | What |
|---|---|
| `src/stock_catalyst_mcp/sources.py` | SEC EDGAR, CNBC, Google News, Bluesky, Alpha Vantage readers |
| `src/stock_catalyst_mcp/report.py` | priority rules, markdown rendering |
| `src/stock_catalyst_mcp/server.py` | the two MCP tools |
| `tests/` | offline unit tests + a live stdio JSON-RPC test |
| `sample-report-2026-12-18.md`, `sample-output.json` | a real dated run (2026-12-18 20:31 KST) |
| `PRICING.md` | competitive anchors, unit economics, validation gates |
| `skills/stock-catalyst/SKILL.md` | drop-in Claude skill |
| `.cursor/rules/stock-catalyst.mdc` | drop-in Cursor rule |
| `llms.txt` | one-file description for agents that read `llms.txt` |

## License

MIT. Data belongs to its sources: SEC filings are public domain; Google News, CNBC and Bluesky content
is theirs, linked not copied. Use it politely — the collector paces itself, keep it that way.

**Not investment advice.** No warranty. Do not build trading decisions on a single run of this.
