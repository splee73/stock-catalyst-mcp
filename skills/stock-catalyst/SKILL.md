---
name: stock-catalyst
description: Answer "what changed on my watchlist today" for US stocks — new SEC filings (8-K earnings, Form 4 insider sales, 10-Q, S-3ASR, S-4/A), news volume spike, Bluesky chatter and the pre-market move, per ticker, with the EDGAR original linked. Use when the user asks what happened to a stock or their watchlist, whether an insider sold, whether a filing landed, or why a ticker moved. Informational only — not investment advice.
---

# Stock Catalyst — watchlist catalyst diff

This skill is a thin workflow over the `stock-catalyst` MCP server. If the server is not connected yet,
tell the user to add it once:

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

## When to use it

Use it for questions like:

- "What happened to my stocks today?" / "오늘 내 종목에 무슨 일 있었어?"
- "Did any insider sell at NVDA?" / "임원 매도 공시 있었어?"
- "Any 8-K or earnings release for MU since yesterday?"
- "Why did NKE drop after hours?"
- "Give me a daily digest of my watchlist at 08:00."

Do **not** use it for: real-time prices (it reports a snapshot), options chains, crypto, Korean
(KRX) listings — SEC coverage is US filers only — or anything that needs a recommendation.

## How to call it

1. Collect the tickers the user cares about. If they never named any, ask once, or use the list they
   used last time; do not invent a watchlist.
2. `watchlist_diff(tickers=["MU","NKE","AMD"], window_hours=24)` — one page, priority table first.
3. For a single name the user is digging into, `ticker_catalysts(ticker="MU", window_hours=72)`; add
   `include_earnings_excerpt=True` when they want the actual numbers from the earnings release rather
   than the filing list.
4. Read the priority column before writing anything: HIGH means an earnings release plus a ≥3%
   pre-market move or a ≥2× news spike, or an insider sale ≥ $10M. Say which rule fired.

## How to report it

- Lead with what changed, not with the price: "MU filed its 10-Q yesterday and an S-3ASR shelf this
  morning; the stock is down 6% after a record quarter."
- Quote the filing link whenever you mention a filing — the user should be able to open EDGAR.
- Say when a count is a floor: Bluesky `≥` means the 100-post cap was hit.
- Say when something is missing: `S-4/A` is usually a step in an already-announced deal, and a window
  scan has no baseline, so "new" means "inside the window", not "never seen before".
- Never add a buy/sell view, a target price, or a prediction. End with the disclaimer when the answer
  is more than one line: **투자 조언이 아닙니다 / Not investment advice.**

## Daily digest pattern

For "every morning at 08:00 send me what changed":

1. Call `watchlist_diff` once with the user's tickers and `window_hours=24`.
2. Keep the previous day's output yourself; only report tickers whose priority or filing set changed.
3. Post the markdown as-is (it already carries links, limits and the disclaimer).

## Limits to state honestly

- US-listed SEC filers only; tickers outside the SEC map return a warning, not a guess.
- Google News returns at most 100 items per query and occasionally throttles (the server retries).
- Bluesky search returns at most 100 posts per query, so busy tickers are lower bounds.
- Pre-market values are a snapshot from before the open.
- Free public sources can change or rate-limit; a failed source is reported as partial data.
