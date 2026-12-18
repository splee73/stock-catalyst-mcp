"""Live end-to-end test over real stdio JSON-RPC.

Spawns ``stock-catalyst-mcp`` as a subprocess, runs the MCP handshake the way a
real client does (initialize -> initialized -> tools/list -> tools/call) and
prints what came back. This hits the real public sources, so it needs network.

    python tests/test_stdio_live.py [TICKER]

Set STOCK_CATALYST_TEST_CMD to test another launch path, e.g. the published package:

    STOCK_CATALYST_TEST_CMD="uvx --from git+https://github.com/splee73/stock-catalyst-mcp stock-catalyst-mcp" \
        python tests/test_stdio_live.py MU

Exit code 0 means initialize, tools/list and tools/call all answered.
"""

from __future__ import annotations

import asyncio
import json
import os
import shlex
import sys

from mcp import types
from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client


async def main(ticker: str) -> int:
    override = os.environ.get("STOCK_CATALYST_TEST_CMD")
    if override:
        parts = shlex.split(override)
        params = StdioServerParameters(command=parts[0], args=parts[1:], env={**os.environ})
    else:
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "stock_catalyst_mcp"],
            env={**os.environ},
        )
    async with stdio_client(params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            init = await session.initialize()
            print("== initialize ==")
            print("server:", init.server_info.name, init.server_info.version)
            print("protocol:", init.protocol_version)
            print("instructions:", (init.instructions or "")[:120].replace("\n", " "), "...")

            listing = await session.list_tools()
            print("\n== tools/list ==")
            for tool in listing.tools:
                schema = tool.input_schema if hasattr(tool, "input_schema") else tool.inputSchema
                print(f"- {tool.name}: {(tool.description or '').splitlines()[0]}")
                print("  params:", sorted((schema or {}).get("properties", {})))

            print(f"\n== tools/call watchlist_diff(['{ticker}']) ==")
            result = await session.call_tool("watchlist_diff", {"tickers": [ticker], "window_hours": 24})
            text = "\n".join(c.text for c in result.content if isinstance(c, types.TextContent))
            print(text)
            ok = bool(text) and "Not investment advice" in text and ticker in text
            print("\nnot_investment_advice present:", "Not investment advice" in text)
            print("isError:", result.is_error)
            if not ok:
                print("FAIL: response missing expected content")
                return 1

            print(f"\n== tools/call ticker_catalysts('{ticker}') ==")
            result2 = await session.call_tool("ticker_catalysts", {"ticker": ticker, "window_hours": 24})
            text2 = "\n".join(c.text for c in result2.content if isinstance(c, types.TextContent))
            print(text2[:1200])
            print("isError:", result2.is_error)
            if not text2 or result2.is_error:
                print("FAIL: ticker_catalysts returned nothing")
                return 1
            return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "MU")))
