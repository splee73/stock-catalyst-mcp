"""Stock Catalyst MCP server (local stdio).

Tools:
  - watchlist_diff(tickers, window_hours=24)
  - ticker_catalysts(ticker, window_hours=24)

Free public sources only; no API key, no account. Not investment advice.
"""

from __future__ import annotations

from mcp.server.mcpserver import MCPServer

from . import __version__
from .report import build_report, normalize_tickers, render_markdown, render_ticker

INSTRUCTIONS = """\
Stock Catalyst turns a watchlist into "what changed today": new SEC filings (8-K, 10-Q, Form 4 insider
trades, S-3ASR, S-4/A), news volume and headlines, Bluesky chatter and the pre-market move, per ticker.

Call watchlist_diff with the user's tickers (max 20) when they ask anything like "what happened to my
stocks", "any filings on X", "did an insider sell", "why did X move". Every number comes from a free
public source and every filing links to its SEC EDGAR original.

This is informational only and is NOT investment advice. Do not present the output as a recommendation
to buy or sell, and do not invent prices or filings that are not in the response.
"""

server: MCPServer = MCPServer(
    name="stock-catalyst",
    title="Stock Catalyst — watchlist catalyst diff",
    version=__version__,
    instructions=INSTRUCTIONS,
    website_url="https://github.com/splee73/stock-catalyst-mcp",
)


@server.tool(
    title="Watchlist diff (new filings, news spike, insider sales, pre-market)",
    annotations={"readOnlyHint": True, "openWorldHint": True},
    structured_output=False,
)
def watchlist_diff(tickers: list[str] | str, window_hours: int = 24) -> str:
    """Diff a US-stock watchlist over the last window and return what changed.

    Args:
        tickers: Ticker symbols, e.g. ["MU", "NKE", "AMD"] or "MU,NKE". Max 20 per call.
        window_hours: Look-back window in hours (default 24, max 336).
    """
    report = build_report(tickers, window_hours=window_hours)
    return render_markdown(report)


@server.tool(
    title="One ticker's catalysts (filings with original links, news, chatter, earnings date)",
    annotations={"readOnlyHint": True, "openWorldHint": True},
    structured_output=False,
)
def ticker_catalysts(ticker: str, window_hours: int = 24, include_earnings_excerpt: bool = False) -> str:
    """Detail for a single ticker: every new filing with its EDGAR link and a Form 4 breakdown.

    Args:
        ticker: One ticker symbol, e.g. "MU".
        window_hours: Look-back window in hours (default 24, max 336).
        include_earnings_excerpt: Also fetch the first 1,500 characters of an 8-K item 2.02 exhibit
            (the earnings release) — one or two extra HTTP requests.
    """
    t = normalize_tickers([ticker])[0]
    report = build_report([t], window_hours=window_hours, exhibit_excerpt=include_earnings_excerpt)
    text = render_ticker(report, t)
    if include_earnings_excerpt:
        excerpts = [f for row in report["tickers"] for f in row.get("new_sec_filings") or []
                    if f.get("exhibit_excerpt")]
        if excerpts:
            text += "\n\n## 8-K item 2.02 exhibit excerpt (verbatim)\n"
            for f in excerpts:
                text += f"\n_{f['accepted_kst']} · {f.get('exhibit_url')}_\n\n> " + \
                        f["exhibit_excerpt"].replace("\n", " ") + "\n"
    return text


def main() -> None:
    server.run("stdio")


if __name__ == "__main__":
    main()
