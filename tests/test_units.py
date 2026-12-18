"""Offline unit tests — no network. ``python -m unittest discover -s tests``."""

from __future__ import annotations

import datetime as dt
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))

from stock_catalyst_mcp import DISCLAIMER  # noqa: E402
from stock_catalyst_mcp.report import (_fmt_usd, build_report, classify,  # noqa: E402
                                       insider_sold_usd, normalize_tickers, render_markdown)
from stock_catalyst_mcp.sources import (Meter, clean_company_name, collect_filings,  # noqa: E402
                                        from_iso_z, parse_form4, strip_html_tokens, user_agent)


class FakeMeter(Meter):
    """Answers from the recorded fixtures instead of the network."""

    def __init__(self, routes):
        super().__init__()
        self.routes = routes

    def fetch(self, url, headers, timeout=30, max_retry=2, pace=0.1):  # type: ignore[override]
        for frag, payload in self.routes.items():
            if frag in url:
                self.calls.append({"host": "fixture", "url": url, "status": 200,
                                   "bytes": len(payload), "sec": 0.0})
                return payload
        raise AssertionError(f"unexpected URL in test: {url}")


def fixture(name: str) -> bytes:
    with open(os.path.join(HERE, "fixtures", name), "rb") as f:
        return f.read()


class TickerParsing(unittest.TestCase):
    def test_list_and_csv(self):
        self.assertEqual(normalize_tickers("mu, NKE ;$amd"), ["MU", "NKE", "AMD"])
        self.assertEqual(normalize_tickers(["MU", "MU", "mrVL"]), ["MU", "MRVL"])

    def test_rejects_empty(self):
        with self.assertRaises(ValueError):
            normalize_tickers([])

    def test_caps_tickers(self):
        with self.assertRaises(ValueError):
            normalize_tickers([f"T{i}" for i in range(21)])

    def test_company_names(self):
        self.assertEqual(clean_company_name("Micron Technology, Inc."), "Micron")
        self.assertEqual(clean_company_name("Marvell Technology, Inc."), "Marvell")
        self.assertEqual(clean_company_name("Nike, Inc"), "Nike")
        self.assertEqual(clean_company_name("Advanced Micro Devices, Inc."), "Advanced Micro Devices")
        self.assertEqual(clean_company_name(""), "")

    def test_user_agent_env(self):
        old = os.environ.pop("STOCK_CATALYST_USER_AGENT", None)
        old2 = os.environ.pop("SEC_USER_AGENT", None)
        try:
            self.assertIn("contact:", user_agent())
            os.environ["STOCK_CATALYST_USER_AGENT"] = "mine/1.0 (contact: me@example.com)"
            self.assertTrue(user_agent().startswith("mine/1.0"))
        finally:
            os.environ.pop("STOCK_CATALYST_USER_AGENT", None)
            for k, v in (("STOCK_CATALYST_USER_AGENT", old), ("SEC_USER_AGENT", old2)):
                if v:
                    os.environ[k] = v


class Parsing(unittest.TestCase):
    def test_from_iso_z(self):
        self.assertEqual(from_iso_z("2026-12-18T00:07:14.000Z").year, 2026)
        self.assertEqual(from_iso_z("2026-12-18T00:07:14Z").tzinfo, dt.timezone.utc)

    def test_strip_html(self):
        self.assertEqual(strip_html_tokens("<p>Revenue&nbsp;$1B</p><script>x</script>"), "Revenue $1B")

    def test_form4_breakdown(self):
        owners, txns, summary, role = parse_form4(fixture("form4_MU.xml").decode())
        self.assertEqual(owners[0]["name"], "Su Lisa T")
        self.assertEqual(role, "Chair, President & CEO")
        self.assertEqual(summary["open_market_sold_shares"], 1000)
        self.assertEqual(summary["open_market_sold_value_usd"], 410000.0)
        self.assertEqual(summary["tax_withholding_shares"], 40)
        self.assertEqual(len(txns), 2)


class FilingWindow(unittest.TestCase):
    def setUp(self):
        self.meter = FakeMeter({
            "company_tickers.json": json.dumps(
                {"0": {"cik_str": 723125, "ticker": "MU", "title": "MICRON TECHNOLOGY INC"}}).encode(),
            "CIK0000723125.json": fixture("submissions_MU.json"),
            "/000072312526000044/": b"<html>10-Q</html>",
        })

    def test_only_filings_inside_window(self):
        start = dt.datetime(2026, 12, 17, 12, 0, tzinfo=dt.timezone.utc)
        filings, meta = collect_filings(self.meter, "MU", start)
        forms = [f["form"] for f in filings]
        self.assertEqual(forms, ["S-3ASR", "10-Q", "8-K"])  # newest-first; the 10-K is older than the window
        self.assertEqual(meta["cik"], "0000723125")
        eightk = [f for f in filings if f["form"] == "8-K"][0]
        self.assertEqual([i["item"] for i in eightk["item_descriptions"]], ["2.02", "9.01"])
        self.assertTrue(eightk["index_url"].startswith("https://www.sec.gov/Archives/edgar/data/723125/"))

    def test_unknown_ticker(self):
        from stock_catalyst_mcp.sources import SourceError
        with self.assertRaises(SourceError):
            collect_filings(self.meter, "NOSUCH", dt.datetime(2026, 12, 17, tzinfo=dt.timezone.utc))


class Priority(unittest.TestCase):
    def row(self, **kw):
        base = {"quote": {"last_close": {"change_pct": 1.0}, "premarket": {"change_pct": 0.5}},
                "new_sec_filings": [], "news": {}, "social": {}, "insider_open_market_sold_usd": 0}
        base.update(kw)
        return base

    def test_earnings_with_premarket_move_is_high(self):
        row = self.row(new_sec_filings=[{"form": "8-K", "items": "2.02,9.01"}],
                       quote={"last_close": {"change_pct": 0.2}, "premarket": {"change_pct": -5.7}})
        self.assertEqual(classify(row)["priority"], "high")

    def test_earnings_without_move_is_medium(self):
        row = self.row(new_sec_filings=[{"form": "8-K", "items": "2.02"}])
        self.assertEqual(classify(row)["priority"], "medium")

    def test_large_insider_sale_is_high(self):
        row = self.row(new_sec_filings=[{"form": "4", "transaction_summary": {"open_market_sold_value_usd": 20_600_347}}],
                       insider_open_market_sold_usd=20_600_347)
        out = classify(row)
        self.assertEqual(out["priority"], "high")
        self.assertIn("Form 4 open-market sale $20.6M", out["catalyst_types"])

    def test_small_insider_sale_is_medium(self):
        row = self.row(new_sec_filings=[{"form": "4", "transaction_summary": {"open_market_sold_value_usd": 1_140_750}}],
                       insider_open_market_sold_usd=1_140_750)
        self.assertEqual(classify(row)["priority"], "medium")

    def test_nothing_material_is_low(self):
        self.assertEqual(classify(self.row())["priority"], "low")

    def test_insider_sum_only_counts_form4(self):
        filings = [{"form": "4", "transaction_summary": {"open_market_sold_value_usd": 100}},
                   {"form": "10-Q"}]
        self.assertEqual(insider_sold_usd(filings), 100)

    def test_usd_format(self):
        self.assertEqual(_fmt_usd(0), "$0")
        self.assertEqual(_fmt_usd(20_600_000), "$20.6M")
        self.assertEqual(_fmt_usd(1_140_750), "$1.1M")
        self.assertEqual(_fmt_usd(410_000), "$410K")


class Rendering(unittest.TestCase):
    def report(self, filings, news=None, social=None, quote=None):
        row = {"ticker": "MU", "quote": quote or {"name": "Micron Technology, Inc",
                                                  "last_close": {"price": 806.37, "change_pct": -6.2},
                                                  "premarket": {"change_pct": -0.4}},
               "new_sec_filings": filings, "news": news or {"articles_window": 100, "capped": True,
                                                            "articles_previous": 100, "spike_x": None,
                                                            "tone": {"net_tone_pct": -22.0,
                                                                     "positive_headlines": 15,
                                                                     "negative_headlines": 37},
                                                            "top_headlines": []},
               "social": social or {"mentions_24h": 82, "lower_bound": True, "cashtag_mentions_24h": 10,
                                    "mentions_6h": 82, "sample_texts": []},
               "earnings_calendar_upcoming": [], "insider_open_market_sold_usd": 0}
        row["signal"] = classify(row)
        return {"schema_version": "0.1", "generated_at_kst": "2026-12-19 08:50 KST",
                "window_hours": 24, "window": {"from_kst": "2026-12-18 08:50 KST",
                                               "to_kst": "2026-12-19 08:50 KST"},
                "watchlist": ["MU"], "tickers": [row], "cost_metrics": {"http_requests": 9,
                                                                       "elapsed_seconds": 3.3},
                "warnings": [], "disclaimer": DISCLAIMER}

    def test_disclaimer_and_links(self):
        md = render_markdown(self.report([{
            "form": "10-Q", "accepted_kst": "2026-12-18 09:07 KST", "url": "https://www.sec.gov/x",
            "index_url": "https://www.sec.gov/x"}]))
        self.assertIn("Not investment advice", md)
        self.assertIn(DISCLAIMER, md)
        self.assertIn("https://www.sec.gov/x", md)
        self.assertIn("82 (≥)", md)

    def test_form4_line_shows_sale(self):
        md = render_markdown(self.report([{
            "form": "4", "accepted_kst": "2026-12-18 06:21 KST", "index_url": "https://www.sec.gov/f4",
            "owners": [{"name": "Su Lisa T"}], "role": "Chair, President & CEO",
            "transaction_summary": {"open_market_sold_shares": 40000,
                                    "open_market_sold_value_usd": 16_435_042,
                                    "tax_withholding_shares": 0}}]))
        self.assertIn("Su Lisa T (Chair, President & CEO)", md)
        self.assertIn("open-market sold 40,000 sh = $16.4M", md)

    def test_no_filings_is_stated(self):
        md = render_markdown(self.report([]))
        self.assertIn("none in window", md)


class Validation(unittest.TestCase):
    def test_build_report_rejects_bad_window_and_empty(self):
        with self.assertRaises(ValueError):
            build_report([])


if __name__ == "__main__":
    unittest.main(verbosity=2)
