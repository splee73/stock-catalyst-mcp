# Pricing, unit economics and the validation gate

**Not investment advice.** Prices below are what a hosted version of this diff *would* cost; the
local MCP server in this repository is free and MIT-licensed. Measured 2026-12-18/19; costs are Apify
compute-equivalent estimates, not cash spent. A real sample run used 47 HTTP requests in 18.1 s and
$0 cash.

## 1. What the market charges for "stock data + sentiment"

| Service | Plan | Price | What it bundles | Free tier |
|---|---|---|---|---|
| **Alpha Vantage** | Premium | **$49.99/mo** (75 req/min, 15-min delay) | quotes, fundamentals, `NEWS_SENTIMENT` (premium only) | 25 req/day |
| **Finnhub** | Fundamental-1 | **$50/mo per market**, billed quarterly ($150/qtr) | news + social sentiment, fundamentals, SEC filings | 60 calls/min, sentiment excluded |
| Adanos | Hobby | $29/mo | Reddit/X/news/Polymarket buzz | 250 req/mo |
| SentiStream | Hobby | $29/mo | Reddit/X/Bluesky/news/YouTube sentiment | 250 req/mo |
| Marketaux | Basic | $29/mo | news entity sentiment | 25 req/day |
| EODHD | — | €19.99/mo | news sentiment | 20 calls/day |
| Massive (ex-Polygon) | Starter | $29/mo | per-article sentiment | — |

Sources checked 2026-12-18: [Alpha Vantage Premium](https://www.alphavantage.co/premium/),
[Finnhub news-sentiment docs](https://finnhub.io/docs/api/news-sentiment),
[SentiStream comparison](https://sentistream.dev/blog/best-stock-sentiment-apis) (vendor page).

**Positioning:** we do not sell a sentiment score — that is a crowded $29–50/mo field. We sell the
**delta on your own watchlist**: which 8-K, Form 4, earnings release, news spike or chatter burst is
new since your last check, in one page, with the EDGAR original linked. Headline tone is one line
inside it, not the product.

## 2. Price options for a hosted version

### Option A — pay per ticker report: **$0.05 / ticker**

| | Amount |
|---|---|
| 1 ticker | $0.05 |
| **10-ticker watchlist, daily** | **$0.50 / day** ≈ **$15 / month** |
| Per-run cap | **20 tickers = $1.00 per run** |
| Our net per $0.05 ticket after the 20% marketplace fee | **$0.0393** (≈ **78.6%** of the price) |
| Compute cost per ticker (measured) | $0.00071 |
| Net for a 10-ticker daily customer, per month | ≈ $11.79 ($12.00 after fee, minus $0.21 compute) |

### Option B — light subscription

| Plan | Price | Covers | Net after 2.7% + $0.30 (Whop) |
|---|---|---|---|
| Starter | **$9/mo** | up to 10 tickers, daily diff | ≈ $8.46 |
| Pro | **$19/mo** | up to 30 tickers, daily diff + weekly summary | ≈ $18.19 |

### Option C — free only
The local server (this repo) stays free. The survey asks whether a hosted version is worth paying
for at all.

### A vs B

| | A: $0.05/ticker | B: $9–19/mo |
|---|---|---|
| 10 tickers, daily | $15/mo | $9 / $19 |
| Light user (2 tickers, weekly) | $0.40/mo | $9/mo |
| Who it suits | irregular or large watchlists | steady daily use |
| Infrastructure needed | marketplace billing (existing) | payment + landing page |

### On the "$5 free credit" threshold
The platform's free credit is a **paid-plan conversion threshold**, not revenue: a run that stays
inside the free credit produces **no income** for us. Real revenue only starts with a customer on a
paid plan. Example: a 10-ticker weekly run costs $2.15/mo and is absorbed by the free credit ($0
income), while a 10-ticker daily run at $15/mo crosses it. This is why the survey also asks for
**run frequency** — the same watchlist at weekly frequency can be worth nothing at $0.05/ticker.

## 3. Why the existing Actor lineup can't be chained into this

The only existing Actor that overlaps is the Bluesky monitor, whose input cost is $0.04 per watched
target per run. At a $0.05 sale price that is an 80% input cost and ≤20% margin — worse than calling
the free public APIs directly, which is what this server does. Chaining Actors is not the path;
packaging the diff is.

## 4. Demand validation — the gate agreed before any further build

A hosted product (and any new Actor publication) only proceeds if, **within 30 days** of this repo
going public, **at least 2 of these 3** are met:

1. **10** waitlist / survey responses (the issue form in this repo),
2. **3** externally reported or observed installs of the MCP server (someone else's agent calling it,
   a star plus an issue, a fork used in the wild — self-installs do not count),
3. **1** stated intent to pay (survey answer "yes" or a direct enquiry).

**Plus**, over the first 7 days, no quality miss: every run either returns correct linked filings or
says which source failed — no silent empty reports.

**Stop rule:** 30 days with no signal (no responses, no external installs, no paid intent) → do not
build it; keep the free server as a distribution asset and move the effort elsewhere.

Current status as of 2026-12-19: gate **not yet measurable** (repository just published; 0 responses,
0 external installs, 0 paid intent).

## 5. What the survey asks (and why each question exists)

| Question | Why it is needed |
|---|---|
| Preferred price model: `$0.05/ticker` vs `$9/mo` vs `$19/mo` vs free only | decides pay-per-use vs subscription before building either |
| Watchlist size | a 40-ticker user and a 3-ticker user need different plans and different caps |
| Run frequency: daily vs weekly | weekly at $0.05/ticker may never produce revenue (see §2) |
| Would you pay: yes / maybe / no | the "1 paid intent" part of the gate |
