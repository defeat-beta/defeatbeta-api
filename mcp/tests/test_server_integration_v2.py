import asyncio
import json
import unittest

from mcp import Client
from mcp.types import CallToolResult, TextContent

from defeatbeta_mcp.server import mcp


class ServerV2IntegrationTests(unittest.IsolatedAsyncioTestCase):
    def parse_json_result(self, result: CallToolResult) -> dict:
        self.assertFalse(result.is_error)
        self.assertEqual(1, len(result.content))
        self.assertIsInstance(result.content[0], TextContent)
        return json.loads(result.content[0].text)

    async def test_representative_data_tools_return_results(self):
        async with Client(mcp) as client:
            metadata, price, news = await asyncio.gather(
                client.call_tool("get_latest_data_update_date"),
                client.call_tool(
                    "get_stock_price",
                    {
                        "symbol": "AAPL",
                        "start_date": "2026-07-01",
                        "end_date": "2026-07-10",
                    },
                ),
                client.call_tool(
                    "get_stock_news",
                    {
                        "symbol": "AAPL",
                        "start_date": "2026-07-01",
                        "end_date": "2026-07-29",
                        "max_rows": 1,
                    },
                ),
            )

        metadata_payload = self.parse_json_result(metadata)
        price_payload = self.parse_json_result(price)
        news_payload = self.parse_json_result(news)

        self.assertIn("latest_data_date", metadata_payload)
        self.assertEqual("AAPL", price_payload["symbol"])
        self.assertGreater(price_payload["rows_returned"], 0)
        self.assertEqual("AAPL", news_payload["symbol"])
        self.assertLessEqual(news_payload["rows_returned"], 1)

    async def test_hong_kong_earning_calendar(self):
        async with Client(mcp) as client:
            result = await client.call_tool("get_stock_earning_calendar", {"symbol": "0700.hk"})
        calendar = self.parse_json_result(result)
        self.assertEqual("0700.HK", calendar["symbol"])
        self.assertEqual(len(calendar["events"]), calendar["rows_returned"])
        self.assertIn({
            "name": "TENCENT", "report_date": "2026-11-18", "time": "16:30",
            "fiscal_quarter_ending": "2026-09-30",
        }, calendar["events"])

    async def test_hong_kong_transcript_list_and_body(self):
        async with Client(mcp) as client:
            result = await client.call_tool("get_stock_earning_call_transcripts_list", {"symbol": "0700.hk"})
            listing = self.parse_json_result(result)
            self.assertEqual("0700.HK", listing["symbol"])
            self.assertGreater(listing["rows_returned"], 0)
            period = listing["transcripts"][-1]
            result = await client.call_tool("get_stock_earning_call_transcript", {
                "symbol": listing["symbol"],
                "fiscal_year": period["fiscal_year"],
                "fiscal_quarter": period["fiscal_quarter"],
            })
        body = self.parse_json_result(result)
        self.assertEqual(listing["symbol"], body["symbol"])
        paragraphs = body["paragraphs"]
        self.assertGreater(len(paragraphs), 1)
        self.assertEqual(list(range(1, len(paragraphs) + 1)), [p["paragraph_number"] for p in paragraphs])
        self.assertTrue(all("speaker" in p and p["content"].strip() for p in paragraphs))

    async def test_hong_kong_officer_roster(self):
        async with Client(mcp) as client:
            result = await client.call_tool("get_stock_officers", {"symbol": "0700.hk"})
        payload = self.parse_json_result(result)
        self.assertEqual("0700.HK", payload["symbol"])
        self.assertGreater(payload["rows_returned"], 0)
        self.assertEqual(payload["rows_returned"], len(payload["officers"]))
        self.assertIn("pay", payload["officers"][0])

    async def test_hong_kong_profile_uses_reported_country(self):
        async with Client(mcp) as client:
            result = await client.call_tool("get_stock_profile", {"symbol": "0700.hk"})
        profile = self.parse_json_result(result)
        self.assertEqual("0700.HK", profile["symbol"])
        self.assertEqual("China", profile["country"])
        self.assertIn("full_time_employees", profile)
        self.assertTrue(profile["long_business_summary"])

    async def test_hong_kong_news_includes_article_body(self):
        async with Client(mcp) as client:
            result = await client.call_tool("get_stock_news", {"symbol": "0700.hk", "max_rows": 1})

        payload = self.parse_json_result(result)
        self.assertEqual("0700.HK", payload["symbol"])
        self.assertEqual(1, payload["rows_returned"])
        self.assertTrue(payload["truncated"])
        article = payload["news"][0]
        self.assertIn("0700.HK", article["related_symbols"])
        self.assertTrue(article["paragraphs"])

    async def test_parallel_price_calls_share_duckdb_safely(self):
        async with Client(mcp) as client:
            aapl, msft = await asyncio.gather(
                client.call_tool(
                    "get_stock_price",
                    {
                        "symbol": "AAPL",
                        "start_date": "2026-07-01",
                        "end_date": "2026-07-10",
                    },
                ),
                client.call_tool(
                    "get_stock_price",
                    {
                        "symbol": "MSFT",
                        "start_date": "2026-07-01",
                        "end_date": "2026-07-10",
                    },
                ),
            )

        aapl_payload = self.parse_json_result(aapl)
        msft_payload = self.parse_json_result(msft)

        self.assertEqual("AAPL", aapl_payload["symbol"])
        self.assertEqual("MSFT", msft_payload["symbol"])
        self.assertGreater(aapl_payload["rows_returned"], 0)
        self.assertGreater(msft_payload["rows_returned"], 0)

    async def test_invalid_date_is_a_tool_result_not_a_protocol_error(self):
        async with Client(mcp) as client:
            result = await client.call_tool(
                "get_stock_price",
                {"symbol": "AAPL", "start_date": "not-a-date"},
            )

        payload = self.parse_json_result(result)
        self.assertIn("Invalid start_date format", payload["error"])


if __name__ == "__main__":
    unittest.main()
