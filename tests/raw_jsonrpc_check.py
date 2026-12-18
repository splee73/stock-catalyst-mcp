"""Protocol-level check: raw newline-delimited JSON-RPC over the server's stdin/stdout.

Independent of any client library. Verifies that the server answers
``initialize``, ``tools/list`` and ``tools/call`` with the expected JSON-RPC
shapes, and that it rejects an unknown tool without crashing.

    python tests/raw_jsonrpc_check.py
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time

CMD = [sys.executable, "-m", "stock_catalyst_mcp"]


def send(proc, msg):
    proc.stdin.write(json.dumps(msg) + "\n")
    proc.stdin.flush()


def read_reply(proc, want_id, timeout=180):
    deadline = time.time() + timeout
    while time.time() < deadline:
        line = proc.stdout.readline()
        if not line:
            raise RuntimeError("server closed stdout")
        msg = json.loads(line)
        if msg.get("id") == want_id and ("result" in msg or "error" in msg):
            return msg
    raise TimeoutError(f"no reply for id={want_id}")


def main() -> int:
    env = {**os.environ, "PYTHONUNBUFFERED": "1"}
    proc = subprocess.Popen(CMD, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True, env=env)
    checks = []

    send(proc, {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
        "protocolVersion": "2025-06-18",
        "capabilities": {"roots": {"listChanged": False}},
        "clientInfo": {"name": "raw-jsonrpc-check", "version": "0.0.1"},
    }})
    init = read_reply(proc, 1)
    ok = "result" in init and init["result"]["serverInfo"]["name"] == "stock-catalyst"
    checks.append(("initialize", ok, init["result"].get("protocolVersion")))
    send(proc, {"jsonrpc": "2.0", "method": "notifications/initialized"})

    send(proc, {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
    tl = read_reply(proc, 2)
    names = sorted(t["name"] for t in tl["result"]["tools"])
    checks.append(("tools/list", names == ["ticker_catalysts", "watchlist_diff"], names))

    send(proc, {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {
        "name": "watchlist_diff", "arguments": {"tickers": ["MU"], "window_hours": 24}}})
    call = read_reply(proc, 3)
    text = "\n".join(c.get("text", "") for c in call["result"].get("content", []))
    checks.append(("tools/call watchlist_diff", bool(text) and "MU" in text, f"{len(text)} chars"))
    checks.append(("disclaimer in output", "Not investment advice" in text, ""))
    checks.append(("isError false", call["result"].get("isError") is False, call["result"].get("isError")))

    send(proc, {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {
        "name": "does_not_exist", "arguments": {}}})
    bad = read_reply(proc, 4)
    # Protocol 2025-06-18 allows either a JSON-RPC error or a result flagged isError.
    reported = "error" in bad or (bad.get("result") or {}).get("isError") is True
    detail = bad.get("error", {}).get("message") or ((bad.get("result") or {}).get("content") or [{}])[0].get("text")
    checks.append(("unknown tool is reported, not ignored", reported, detail))

    proc.stdin.close()
    proc.wait(timeout=20)

    wide = max(len(c[0]) for c in checks)
    failed = 0
    for name, ok, detail in checks:
        print(f"{'PASS' if ok else 'FAIL'}  {name:<{wide}}  {detail}")
        failed += not ok
    print(f"\n{len(checks) - failed}/{len(checks)} checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
