"""Offline regressions and opt-in live checks for US/HK data routing."""

from concurrent.futures import ThreadPoolExecutor
from importlib import import_module
import logging
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import ModuleType
import sys
import unittest
from unittest.mock import Mock, patch

import duckdb
import pandas as pd
from pandas.testing import assert_frame_equal

from defeatbeta_api.client.duckdb_conf import Configuration
from defeatbeta_api.client.hugging_face_client import HuggingFaceClient
from defeatbeta_api.data.ticker import Ticker
from defeatbeta_api.data.tickers import Tickers
from defeatbeta_api.utils.const import (
    stock_dividend_events, stock_earning_calendar, stock_earning_call_transcripts, stock_news, stock_officers, stock_prices,
    stock_profile, stock_revenue_breakdown, stock_shares_outstanding, stock_split_events, stock_tailing_eps, tables,
)
from test.client_stub import bare_client


HK_SYMBOLS = ["0700.HK", "9988.HK", "1299.HK", "2800.HK"]
COLUMNS = ["symbol", "report_date", "open", "close", "high", "low", "volume"]


class TestPriceRouting(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.connection = duckdb.connect(config={"threads": 4})
        self.addCleanup(self.connection.close)
        self.client = bare_client(connection=self.connection)
        self.urls = HuggingFaceClient()
        self.sources = {}
        for market, symbols in (("US", ["AAPL", "1234.HK"]), ("HK", HK_SYMBOLS)):
            path = Path(directory.name) / market / "stock_prices.parquet"
            path.parent.mkdir()
            self.connection.execute(
                f"CREATE TABLE prices_{market} (symbol VARCHAR, report_date VARCHAR, "
                "open DECIMAL(16,4), close DECIMAL(16,4), high DECIMAL(16,4), "
                "low DECIMAL(16,4), volume BIGINT)")
            self.connection.executemany(
                f"INSERT INTO prices_{market} VALUES (?, ?, ?, ?, ?, ?, ?)",
                [(symbol, day, 10.125, 11.25, 12.5, 9.75, volume)
                 for symbol in symbols
                 for day, volume in (("2026-11-06", 0), ("2026-11-09", 123456))])
            self.connection.execute(
                f"COPY (SELECT * FROM prices_{market} ORDER BY symbol, report_date) "
                "TO ? (FORMAT PARQUET)", [str(path)])
            url = f"{self.urls.base_url}/resolve/main/data/{market}/stock_prices.parquet"
            self.sources[url] = path
            shares_path = path.with_name("stock_shares_outstanding.parquet")
            shares_rows = [
                ("0700.HK", "2026-09-30", 9011000000),
                ("9988.HK", "2026-03-31", 18580374280),
                ("1299.HK", "2026-06-30", 10303140172),
            ] if market == "HK" else [("AAPL", "2026-04-17", 14687356000), ("1234.HK", "2026-03-31", 100)]
            self.connection.execute(
                f"CREATE TABLE shares_{market} (symbol VARCHAR, report_date VARCHAR, shares_outstanding BIGINT)")
            self.connection.executemany(f"INSERT INTO shares_{market} VALUES (?, ?, ?)", shares_rows)
            self.connection.execute(f"COPY shares_{market} TO ? (FORMAT PARQUET)", [str(shares_path)])
            self.sources[f"{self.urls.base_url}/resolve/main/data/{market}/stock_shares_outstanding.parquet"] = shares_path
            eps_path = path.with_name("stock_tailing_eps.parquet")
            eps_rows = [
                ("1299.HK", "2025-12-31", 0.3529, None),
                ("1299.HK", "2026-06-30", 0.4113, 0.7642),
                ("0700.HK", "2026-09-30", 6.9465, 25.5816),
            ] if market == "HK" else [("AAPL", "2026-06-30", 1, 4), ("1234.HK", "2026-06-30", 2, 8)]
            self.connection.execute(
                f"CREATE TABLE eps_{market} (symbol VARCHAR, report_date VARCHAR, "
                "eps DECIMAL(16,4), tailing_eps DECIMAL(16,4), update_time VARCHAR)")
            self.connection.executemany(f"INSERT INTO eps_{market} VALUES (?, ?, ?, ?, '2026-12-29')", eps_rows)
            self.connection.execute(f"COPY eps_{market} TO ? (FORMAT PARQUET)", [str(eps_path)])
            self.sources[f"{self.urls.base_url}/resolve/main/data/{market}/stock_tailing_eps.parquet"] = eps_path
            calendar_path = path.with_name("stock_earning_calendar.parquet")
            calendar_rows = [
                ("0700.HK", "2026-11-18", "16:30", "TENCENT", "2026-09-30"),
                ("0700.HK", "2027-03-17", "time-not-supplied", "TENCENT", "2026-12-31"),
                ("1299.HK", "2026-08-20", "06:01", "AIA", None),
            ] if market == "HK" else [
                ("AAPL", "2026-01-29", "time-after-hours", "Apple Inc.", "2025-12-31"),
                ("1234.HK", "2026-01-01", "time-not-supplied", "US only", None),
            ]
            self.connection.execute(
                f'CREATE TABLE calendar_{market} (symbol VARCHAR, report_date VARCHAR, "time" VARCHAR, '
                'name VARCHAR, fiscal_quarter_ending VARCHAR)')
            self.connection.executemany(f"INSERT INTO calendar_{market} VALUES (?, ?, ?, ?, ?)", calendar_rows)
            self.connection.execute(f"COPY calendar_{market} TO ? (FORMAT PARQUET)", [str(calendar_path)])
            self.sources[f"{self.urls.base_url}/resolve/main/data/{market}/{calendar_path.name}"] = calendar_path
            splits_path = path.with_name("stock_split_events.parquet")
            split = ("0700.HK", "2014-05-15", "5:1") if market == "HK" else ("AAPL", "2020-08-31", "4:1")
            self.connection.execute(
                f"CREATE TABLE splits_{market} (symbol VARCHAR, report_date VARCHAR, split_factor VARCHAR)"
            )
            self.connection.execute(f"INSERT INTO splits_{market} VALUES (?, ?, ?)", split)
            self.connection.execute(
                f"COPY splits_{market} TO ? (FORMAT PARQUET)", [str(splits_path)]
            )
            splits_url = f"{self.urls.base_url}/resolve/main/data/{market}/stock_split_events.parquet"
            self.sources[splits_url] = splits_path
            dividends_path = path.with_name("stock_dividend_events.parquet")
            dividend = ("0700.HK", "2026-05-15", 5.3) if market == "HK" else ("AAPL", "2026-05-11", 0.27)
            self.connection.execute(
                f"CREATE TABLE dividends_{market} (symbol VARCHAR, report_date VARCHAR, amount DECIMAL(20,4))"
            )
            self.connection.execute(f"INSERT INTO dividends_{market} VALUES (?, ?, ?)", dividend)
            self.connection.execute(
                f"COPY dividends_{market} TO ? (FORMAT PARQUET)", [str(dividends_path)]
            )
            dividends_url = f"{self.urls.base_url}/resolve/main/data/{market}/stock_dividend_events.parquet"
            self.sources[dividends_url] = dividends_path
            news_path = path.with_name("stock_news.parquet")
            # Each story is associated with multiple symbols, including a US-only test row for 1234.HK.
            self.connection.execute(
                "COPY (SELECT 'story-' || report_date AS uuid, symbol, 'Headline' AS title, "
                f"'{market}' AS publisher, report_date, 'STORY' AS type, 'https://example.org' AS link, "
                "[{'paragraph_number': 1, 'highlight': '', 'paragraph': 'Article ' || report_date}] AS news "
                f"FROM prices_{market}) TO ? (FORMAT PARQUET)", [str(news_path)])
            self.sources[f"{self.urls.base_url}/resolve/main/data/{market}/stock_news.parquet"] = news_path
            profile_path = path.with_name("stock_profile.parquet")
            self.connection.execute(
                f"CREATE TABLE profiles_{market} (symbol VARCHAR, country VARCHAR, industry VARCHAR, "
                "full_time_employees BIGINT, web_site VARCHAR)")
            records = ([("0700.HK", "China", "Software", 123, "https://example.org"),
                        ("1299.HK", "Hong Kong", "Insurance-Life", None, None)]
                       if market == "HK" else [("AAPL", "United States", "Software", 100, None),
                                               ("1234.HK", "United States", "Software", 1, None)])
            self.connection.executemany(f"INSERT INTO profiles_{market} VALUES (?, ?, ?, ?, ?)", records)
            self.connection.execute(f"COPY profiles_{market} TO ? (FORMAT PARQUET)", [str(profile_path)])
            self.sources[f"{self.urls.base_url}/resolve/main/data/{market}/stock_profile.parquet"] = profile_path
            officers_path = path.with_name("stock_officers.parquet")
            self.connection.execute(
                f"CREATE TABLE officers_{market} (symbol VARCHAR, name VARCHAR, title VARCHAR, "
                "age BIGINT, born BIGINT, pay BIGINT, exercised BIGINT, unexercised BIGINT, report_date VARCHAR)")
            roles = [("0700.HK", "CEO", 0), ("0700.HK", "Director", None)] if market == "HK" else [
                ("AAPL", "CEO", 123), ("1234.HK", "Director", 10)]
            self.connection.executemany(
                f"INSERT INTO officers_{market} VALUES (?, 'Lee', ?, NULL, NULL, ?, 0, NULL, '2026-12-22')", roles)
            self.connection.execute(f"COPY officers_{market} TO ? (FORMAT PARQUET)", [str(officers_path)])
            self.sources[f"{self.urls.base_url}/resolve/main/data/{market}/stock_officers.parquet"] = officers_path
            calls_path = path.with_name("stock_earning_call_transcripts.parquet")
            self.connection.execute(
                f"CREATE TABLE calls_{market} (symbol VARCHAR, fiscal_year INTEGER, fiscal_quarter INTEGER, "
                "report_date VARCHAR, transcripts_id INTEGER, "
                "transcripts STRUCT(paragraph_number INTEGER, speaker VARCHAR, content VARCHAR)[])")
            call_symbols = ["0700.HK", "1299.HK"] if market == "HK" else ["AAPL", "1234.HK"]
            self.connection.executemany(
                f"INSERT INTO calls_{market} VALUES (?, 2027, 2, '2026-11-19', 77, "
                "[{'paragraph_number': 1, 'speaker': 'Analyst', 'content': 'Outlook?'}, "
                f"{{'paragraph_number': 2, 'speaker': 'CEO', 'content': '{market}'}}])",
                [(symbol,) for symbol in call_symbols])
            self.connection.execute(f"COPY calls_{market} TO ? (FORMAT PARQUET)", [str(calls_path)])
            self.sources[f"{self.urls.base_url}/resolve/main/data/{market}/{stock_earning_call_transcripts}.parquet"] = calls_path
        self.client.query = Mock(side_effect=self.local_query)
        for target in ("get_duckdb_client", "Treasure", "CompanyMeta"):
            replacement = patch(f"defeatbeta_api.data.ticker.{target}")
            mocked = replacement.start()
            self.addCleanup(replacement.stop)
            if target == "get_duckdb_client":
                mocked.return_value = self.client

    def local_query(self, sql):
        for url, path in self.sources.items():
            sql = sql.replace(url, str(path).replace("'", "''"))
        return self.client._execute_query(sql)

    def test_existing_table_urls_default_to_us(self):
        for table in tables:
            with self.subTest(table=table):
                expected = f"{self.urls.base_url}/resolve/main/data/US/{table}.parquet"
                self.assertEqual(self.urls.get_url_path(table), expected)
                self.assertEqual(self.urls.get_url_path(table, market="us"), expected)

    def test_hk_price_url_accepts_case_insensitive_market(self):
        for market in ("HK", "hk"):
            with self.subTest(market=market):
                self.assertEqual(
                    self.urls.get_url_path(stock_prices, market=market),
                    f"{self.urls.base_url}/resolve/main/data/HK/stock_prices.parquet")

    def test_unsupported_markets_are_rejected(self):
        for market in ("JP", "", None, 1):
            with self.subTest(market=market):
                with self.assertRaisesRegex(ValueError, "Unsupported market"):
                    self.urls.get_url_path(stock_prices, market=market)

    def test_hk_rejects_tables_that_are_not_published(self):
        for table in tables:
            if table not in {stock_dividend_events, stock_earning_calendar, stock_earning_call_transcripts,
                             stock_news, stock_officers, stock_prices, stock_profile, stock_revenue_breakdown,
                             stock_shares_outstanding, stock_split_events, stock_tailing_eps}:
                with self.subTest(table=table):
                    with self.assertRaisesRegex(ValueError, "Unsupported.*HK|HK.*supported"):
                        self.urls.get_url_path(table, market="HK")

    def test_unknown_table_is_rejected(self):
        for market in ("US", "HK"):
            with self.subTest(market=market):
                with self.assertRaisesRegex(ValueError, "Invalid table"):
                    self.urls.get_url_path("missing_table", market=market)

    def test_acceptance_symbols_read_hk_prices_with_existing_schema(self):
        for symbol in HK_SYMBOLS:
            with self.subTest(symbol=symbol):
                actual = Ticker(symbol).price()
                expected = self.connection.execute(
                    "SELECT * FROM prices_HK WHERE symbol = ? ORDER BY report_date",
                    [symbol]).fetchdf()
                assert_frame_equal(actual, expected, check_exact=True)
                self.assertEqual(list(actual.columns), COLUMNS)
                self.assertEqual(actual["symbol"].tolist(), [symbol, symbol])
                self.assertEqual(actual["volume"].tolist(), [0, 123456])

    def test_lowercase_symbol_preserves_leading_zero(self):
        ticker = Ticker("0700.hk")
        self.assertEqual(ticker.ticker, "0700.HK")
        self.assertEqual(ticker.price()["symbol"].tolist(), ["0700.HK", "0700.HK"])

    def test_us_prices_keep_the_same_values_and_types(self):
        expected = self.connection.execute(
            "SELECT * FROM prices_US WHERE symbol = 'AAPL' ORDER BY report_date").fetchdf()
        assert_frame_equal(Ticker("aapl").price(), expected, check_exact=True)

    def test_missing_hk_symbol_returns_empty_frame_without_us_fallback(self):
        result = Ticker("1234.HK").price()
        self.assertTrue(result.empty)
        self.assertEqual(list(result.columns), COLUMNS)
        self.assertIn("/data/HK/stock_prices.parquet", self.client.query.call_args.args[0])
        self.assertNotIn("/data/US/", self.client.query.call_args.args[0])

    def test_price_does_not_require_catalog_membership(self):
        ticker = Ticker("2800.HK")
        ticker.company_meta.get_company_info.side_effect = AssertionError("Unexpected catalog read")
        ticker.company_meta.get_all_tickers.side_effect = AssertionError("Unexpected catalog read")
        self.assertEqual(len(ticker.price()), 2)
        ticker.company_meta.get_company_info.assert_not_called()
        ticker.company_meta.get_all_tickers.assert_not_called()

    def test_other_table_queries_keep_their_existing_us_paths(self):
        ticker = Ticker("0700.HK")
        with patch.object(self.client, "query", return_value=pd.DataFrame()) as query:
            ticker.sec_filing()
        self.assertEqual(query.call_count, 1)
        for call in query.call_args_list:
            self.assertIn("/data/US/", call.args[0])
            self.assertNotIn("/data/HK/", call.args[0])

    def add_breakdown_files(self):
        for market, symbol, currency in (("US", "AAPL", "USD"), ("HK", "0700.HK", "CNY")):
            path = self.sources[self.urls.get_url_path(stock_prices, market)].with_name(
                "stock_revenue_breakdown.parquet")
            periods = ["quarterly", "trailing"]
            if market == "HK":
                periods += ["annual", "semiannual"]
            rows = [(symbol, period, 100 + i) for i, period in enumerate(periods)]
            if market == "US":
                rows.append(("1234.HK", "quarterly", 99))
            self.connection.execute(
                f"CREATE TABLE breakdown_{market} (symbol VARCHAR, period_type VARCHAR, value BIGINT)")
            self.connection.executemany(f"INSERT INTO breakdown_{market} VALUES (?, ?, ?)", rows)
            self.connection.execute(
                f"COPY (SELECT *, '2025-12-31' AS report_date, 'revenue-by-segment' AS breakdown, "
                f"'Revenue by Segment' AS breakdown_name, 'Games' AS series_name, 'CURRENCY' AS value_type, "
                f"'{currency}' AS currency FROM breakdown_{market}) TO ? (FORMAT PARQUET)", [str(path)])
            self.sources[self.urls.get_url_path(stock_revenue_breakdown, market)] = path

    def test_breakdowns_route_each_symbol_and_keep_periods_separate(self):
        self.add_breakdown_files()
        batch = Tickers(["0700.hk", "AAPL", "1234.HK"])
        for i, period in enumerate(("quarterly", "trailing", "annual", "semiannual")):
            with self.subTest(period=period):
                data = getattr(batch, f"{period}_revenue_by_breakdown")()
                expected = ["0700.HK", "AAPL"] if i < 2 else ["0700.HK"]
                self.assertEqual(data["symbol"].tolist(), expected)
                self.assertEqual(data["currency"].tolist(), ["CNY", "USD"][:len(expected)])
                self.assertEqual(set(data["value"]), {100 + i})
                self.assertEqual(set(data["period_type"]), {period})
        self.assertTrue(Ticker("1234.HK").quarterly_revenue_by_breakdown().empty)

    def test_breakdown_tool_uses_source_currency_and_empty_periods(self):
        self.add_breakdown_files()
        tool = self.load_mcp_tool("breakdown")
        for i, period in enumerate(("quarterly", "trailing", "annual", "semiannual")):
            response = tool.get_revenue_breakdown("0700.hk", period)
            self.assertEqual(response["symbol"], "0700.HK")
            self.assertEqual(response["breakdowns"][0]["currency"], "CNY")
            self.assertEqual(response["data"][0]["value"], 100 + i)
        self.assertEqual(tool.get_revenue_breakdown("1234.HK", "quarterly")["rows_returned"], 0)
        self.assertEqual(tool.get_revenue_breakdown("AAPL", "trailing")["breakdowns"][0]["currency"], "USD")

    def test_shares_use_local_listing_and_preserve_us_dates(self):
        rows = Tickers(["0700.hk", "AAPL", "1299.HK"]).shares()
        self.assertEqual(list(rows["symbol"]), ["0700.HK", "AAPL", "1299.HK"])
        self.assertEqual(list(rows["shares_outstanding"]), [9011000000, 14687356000, 10303140172])
        self.assertEqual(str(rows.iloc[1]["report_date"])[:10], "2026-04-17")
        self.assertTrue(Ticker("1234.HK").shares().empty)
        with self.assertRaisesRegex(ValueError, "HK market cap"):
            Ticker("0700.HK").market_capitalization()

    def test_shares_tool_returns_whole_shares(self):
        tool = self.load_mcp_tool("shares")
        output = tool.get_stock_shares_outstanding("9988.hk")
        self.assertEqual(output["symbol"], "9988.HK")
        self.assertEqual(output["data"], [{"report_date": "2026-03-31", "shares_outstanding": 18580374280}])
        self.assertIsInstance(output["data"][0]["shares_outstanding"], int)
        self.assertEqual(tool.get_stock_shares_outstanding("1234.HK")["rows_returned"], 0)
        self.assertEqual(tool.get_stock_shares_outstanding("AAPL")["data"][0]["shares_outstanding"], 14687356000)

    def test_eps_periods_and_market_isolation(self):
        rows = Tickers(["1299.hk", "AAPL"]).ttm_eps()
        self.assertEqual(list(rows["symbol"]), ["1299.HK", "1299.HK", "AAPL"])
        self.assertTrue(pd.isna(rows.iloc[0]["tailing_eps"]))
        self.assertEqual(list(rows["tailing_eps"].iloc[1:]), [0.7642, 4])
        self.assertTrue(Ticker("1234.HK").ttm_eps().empty)
        with self.assertRaisesRegex(ValueError, "HK P/E"):
            Ticker("0700.HK").ttm_pe()

    def test_eps_tool_uses_reporting_currency_and_null(self):
        tool = self.load_mcp_tool("eps")
        with patch.object(tool, "CompanyMeta") as meta:
            self.assertEqual(tool.get_stock_eps_and_ttm_eps("AAPL")["currency"], "USD")
            meta.assert_not_called()
            meta.return_value.get_company_info.return_value = {"financial_currency": "CNY"}
            result = tool.get_stock_eps_and_ttm_eps("0700.hk")
            self.assertEqual(meta.call_args.kwargs["market"], "HK")
            self.assertEqual(result["currency"], "CNY")
            self.assertEqual(result["data"][0]["ttm_diluted_eps"], 25.5816)
            meta.return_value.get_company_info.return_value = None
            result = tool.get_stock_eps_and_ttm_eps("1299.HK")
            self.assertIsNone(result["currency"])
            self.assertIsNone(result["data"][0]["ttm_diluted_eps"])

    def test_calendar_preserves_local_times_and_distinct_periods(self):
        rows = Tickers(["0700.hk", "AAPL"]).calendar()
        self.assertEqual(list(rows["symbol"]), ["0700.HK", "0700.HK", "AAPL"])
        self.assertEqual(list(rows["time"]), ["16:30", "time-not-supplied", "time-after-hours"])
        self.assertEqual(str(rows.iloc[1]["report_date"])[:10], "2027-03-17")
        self.assertEqual(str(rows.iloc[1]["fiscal_quarter_ending"])[:10], "2026-12-31")
        self.assertTrue(Ticker("1234.HK").calendar().empty)

    def test_calendar_tool_handles_missing_times_and_periods(self):
        tool = self.load_mcp_tool("calendar")
        output = tool.get_stock_earning_calendar("0700.hk")
        self.assertEqual(output["symbol"], "0700.HK")
        self.assertEqual(output["rows_returned"], 2)
        self.assertEqual(output["events"][1], {
            "name": "TENCENT", "report_date": "2027-03-17", "time": "time-not-supplied",
            "fiscal_quarter_ending": "2026-12-31",
        })
        self.assertIsNone(tool.get_stock_earning_calendar("1299.HK")["events"][0]["fiscal_quarter_ending"])
        self.assertEqual(tool.get_stock_earning_calendar("1234.HK")["events"], [])

    def test_transcript_metadata_and_body_use_the_same_market(self):
        feeds = Tickers(["0700.hk", "AAPL", "1234.HK"]).earning_call_transcripts()
        self.client.query.assert_not_called()
        for symbol, market in (("0700.HK", "HK"), ("AAPL", "US")):
            feed = feeds[symbol]
            listing = feed.get_transcripts_list()
            self.assertIs(listing, feed.get_transcripts_list())
            self.assertEqual(listing.to_dict("records"), [{
                "symbol": symbol, "fiscal_year": 2027, "fiscal_quarter": 2, "report_date": "2026-11-19",
            }])
            body = feed.get_transcript(2027, 2)
            self.assertEqual(list(body.itertuples(index=False, name=None)),
                             [(1, "Analyst", "Outlook?"), (2, "CEO", market)])
        self.assertTrue(feeds["1234.HK"].get_transcripts_list().empty)
        with self.assertRaisesRegex(ValueError, "No transcript found"):
            feeds["1234.HK"].get_transcript(2027, 2)

    def test_mcp_transcripts_preserve_qa_and_missing_calls(self):
        tool = self.load_mcp_tool("transcripts")
        listing = tool.get_stock_earning_call_transcripts_list("1299.hk")
        self.assertEqual(listing["symbol"], "1299.HK")
        self.assertEqual(listing["transcripts"], [
            {"fiscal_year": 2027, "fiscal_quarter": 2, "report_date": "2026-11-19"}])
        body = tool.get_stock_earning_call_transcript("1299.hk", 2027, 2)
        self.assertEqual(body["paragraphs"], [
            {"paragraph_number": 1, "speaker": "Analyst", "content": "Outlook?"},
            {"paragraph_number": 2, "speaker": "CEO", "content": "HK"},
        ])
        self.assertEqual(tool.get_stock_earning_call_transcripts_list("1234.HK")["rows_returned"], 0)
        self.assertEqual(tool.get_stock_earning_call_transcript("1299.HK", 2027, 1)["paragraphs"], [])
        with self.assertRaisesRegex(ValueError, "No transcript found"):
            tool.get_stock_earning_call_transcript("AAPL", 2027, 1)
        self.client.query.side_effect = ValueError("Invalid dataset")
        with self.assertRaisesRegex(ValueError, "Invalid dataset"):
            tool.get_stock_earning_call_transcript("1299.HK", 2027, 2)

    def test_officers_keep_distinct_titles_in_mixed_markets(self):
        rows = Tickers(["0700.hk", "AAPL", "1234.HK"]).officers()
        self.assertEqual(rows["symbol"].tolist(), ["0700.HK", "0700.HK", "AAPL"])
        self.assertEqual(set(rows.iloc[:2]["title"]), {"CEO", "Director"})
        self.assertEqual(rows.iloc[-1]["pay"], 123)
        self.assertTrue(Ticker("1234.HK").officers().empty)

    def test_mcp_officers_keep_zero_pay_and_nulls(self):
        tool = self.load_mcp_tool("officers")
        result = tool.get_stock_officers("0700.hk")
        self.assertEqual(result["symbol"], "0700.HK")
        self.assertEqual(result["rows_returned"], 2)
        roles = {row["title"]: row for row in result["officers"]}
        self.assertEqual(roles["CEO"]["pay"], 0)
        self.assertIsNone(roles["Director"]["pay"])
        self.assertEqual(roles["Director"]["exercised"], 0)
        self.assertIsNone(roles["Director"]["unexercised"])
        self.assertEqual(tool.get_stock_officers("1234.HK")["officers"], [])
        self.assertEqual(tool.get_stock_officers("AAPL")["officers"][0]["pay"], 123)

    def test_profiles_keep_country_null_headcount_and_mixed_market_order(self):
        profiles = Tickers(["0700.hk", "AAPL", "1299.HK", "1234.HK"]).info()
        self.assertEqual(profiles["symbol"].tolist(), ["0700.HK", "AAPL", "1299.HK"])
        self.assertEqual(profiles["country"].tolist(), ["China", "United States", "Hong Kong"])
        self.assertTrue(pd.isna(profiles.iloc[-1]["full_time_employees"]))
        self.assertTrue(Ticker("1234.HK").info().empty)

    def test_hk_profiles_do_not_select_us_industry_peers(self):
        with self.assertRaisesRegex(ValueError, "Industry metrics are unavailable"):
            Ticker("0700.HK").industry_ttm_pe()
        tickers = Tickers(["0700.HK", "AAPL", "1299.HK"])
        representatives = tickers._get_industry_representative_tickers()
        self.assertEqual({k: t.ticker for k, t in representatives.items()}, {"Software": "AAPL"})

    def test_mcp_profiles_return_json_null_for_missing_values(self):
        tool = self.load_mcp_tool("profile")
        self.assertEqual(tool.get_stock_profile("0700.hk")["country"], "China")
        sparse = tool.get_stock_profile("1299.HK")
        self.assertIsNone(sparse["full_time_employees"])
        self.assertIsNone(sparse["web_site"])
        self.assertEqual(tool.get_stock_profile("1234.HK"), {})
        self.assertEqual(tool.get_stock_profile("AAPL")["country"], "United States")

    def test_splits_read_market_data_and_keep_existing_schema(self):
        for symbol, expected in (("0700.hk", [("0700.HK", "2014-05-15", "5:1")]),
                                 ("AAPL", [("AAPL", "2020-08-31", "4:1")]),
                                 ("2800.HK", [])):
            with self.subTest(symbol=symbol):
                splits = Ticker(symbol).splits()
                self.assertEqual(list(splits.columns), ["symbol", "report_date", "split_factor"])
                self.assertEqual(list(splits.itertuples(index=False, name=None)), expected)

    def test_dividends_read_market_data_and_keep_existing_schema(self):
        for symbol, expected in (("0700.hk", [("0700.HK", "2026-05-15", 5.3)]),
                                 ("AAPL", [("AAPL", "2026-05-11", 0.27)]),
                                 ("2800.HK", [])):
            with self.subTest(symbol=symbol):
                dividends = Ticker(symbol).dividends()
                self.assertEqual(list(dividends.columns), ["symbol", "report_date", "amount"])
                self.assertEqual(list(dividends.itertuples(index=False, name=None)), expected)

    def test_mixed_batch_dividends_route_each_symbol(self):
        result = Tickers(["0700.hk", "AAPL", "2800.HK"], max_workers=3).dividends()
        self.assertEqual(list(result.itertuples(index=False, name=None)), [
            ("0700.HK", "2026-05-15", 5.3), ("AAPL", "2026-05-11", 0.27),
        ])

    def test_mixed_batch_routes_each_symbol_and_preserves_input_order(self):
        result = Tickers(["0700.hk", "AAPL", "2800.HK"], max_workers=3).price()
        self.assertEqual(result["symbol"].tolist(),
                         ["0700.HK", "0700.HK", "AAPL", "AAPL", "2800.HK", "2800.HK"])
        self.assertEqual(list(result.columns), COLUMNS)

    def test_mixed_news_routes_metadata_and_article_by_symbol(self):
        batch = Tickers(["0700.hk", "AAPL", "9988.HK"]).news()
        self.client.query.assert_not_called()
        for symbol, market in (("0700.HK", "HK"), ("AAPL", "US"), ("9988.HK", "HK")):
            with self.subTest(symbol=symbol):
                news = batch[symbol]
                listing = news.get_news_list()
                self.assertIs(news.get_news_list(), listing)
                self.assertNotIn("news", listing.columns)
                self.assertEqual(listing["symbol"].tolist(), [symbol, symbol])
                self.assertEqual(listing["publisher"].tolist(), [market, market])
                self.assertEqual(listing["uuid"].tolist(), ["story-2026-11-06", "story-2026-11-09"])
                article = news.get_news(listing.iloc[-1]["uuid"]).iloc[0]
                self.assertEqual(article["symbol"], symbol)
                self.assertEqual(article["publisher"], market)
                self.assertEqual(article["news"][0]["paragraph"], "Article 2026-11-09")
        self.assertEqual(self.client.query.call_count, 6)

    def test_missing_hk_news_does_not_fall_back_to_us(self):
        news = Ticker("1234.HK").news()
        self.assertTrue(news.get_news_list().empty)
        with self.assertRaisesRegex(ValueError, "No news found"):
            news.get_news("story-2026-11-09")

    def load_mcp_tool(self, name):
        # Load the standalone tool without starting the optional MCP server.
        package = ModuleType("defeatbeta_mcp")
        package.__path__ = [str(Path(__file__).resolve().parents[1] / "mcp" / "src" / "defeatbeta_mcp")]
        modules = patch.dict(sys.modules, {"defeatbeta_mcp": package})
        modules.start()
        self.addCleanup(modules.stop)
        return import_module(f"defeatbeta_mcp.tools.{name}")

    def test_mcp_news_filters_before_loading_article_bodies(self):
        tool = self.load_mcp_tool("news")
        result = tool.get_stock_news("0700.hk", max_rows=1)
        self.assertEqual(self.client.query.call_count, 2)
        self.assertTrue(result["truncated"])
        self.assertEqual(result["rows_returned"], 1)
        article = result["news"][0]
        self.assertEqual(article["related_symbols"], ["0700.HK"])
        self.assertEqual(article["paragraphs"][0]["paragraph"], "Article 2026-11-09")
        filtered = tool.get_stock_news("0700.hk", "2026-11-06", "2026-11-06")
        self.assertFalse(filtered["truncated"])
        self.assertEqual(filtered["news"][0]["report_date"], "2026-11-06")
        self.assertEqual(tool.get_stock_news("1234.HK")["news"], [])
        self.assertEqual(tool.get_stock_news("AAPL", max_rows=1)["news"][0]["publisher"], "US")

    def test_mcp_price_inherits_hk_routing_and_date_filters(self):
        tool = self.load_mcp_tool("price")
        result = tool.get_stock_price("0700.hk", "2026-11-09", "2026-11-09")
        self.assertEqual(result["symbol"], "0700.HK")
        self.assertEqual(result["rows_returned"], 1)
        self.assertFalse(result["truncated"])
        self.assertEqual(result["latest_close"], 11.25)
        self.assertEqual(result["data"], [{
            "report_date": "2026-11-09", "open": 10.125, "high": 12.5,
            "low": 9.75, "close": 11.25, "volume": 123456}])
        self.assertIn("No historical data", tool.get_stock_price("1234.HK")["message"])

    def test_concurrent_markets_do_not_change_each_others_routes(self):
        symbols = ["AAPL", "0700.HK", "2800.HK", "9988.HK"] * 4
        with ThreadPoolExecutor(max_workers=4) as executor:
            frames = list(executor.map(lambda symbol: Ticker(symbol).price(), symbols))
        for symbol, frame in zip(symbols, frames):
            self.assertEqual(frame["symbol"].tolist(), [symbol, symbol])


@unittest.skipUnless(os.environ.get("DEFEATBETA_RUN_NETWORK_TESTS") == "1",
                     "Set DEFEATBETA_RUN_NETWORK_TESTS=1 to query published prices")
class TestHKPriceNetwork(unittest.TestCase):
    def test_acceptance_symbols_and_mixed_market_batch(self):
        proxy = os.environ.get("DEFEATBETA_TEST_HTTP_PROXY")
        with TemporaryDirectory() as directory:
            config = Configuration(cache_directory=directory)
            tickers = Tickers(["AAPL", *HK_SYMBOLS], http_proxy=proxy,
                              config=config, log_level=logging.WARNING, max_workers=3)
            try:
                result = tickers.price()
                self.assertEqual(set(result["symbol"]), {"AAPL", *HK_SYMBOLS})
                self.assertEqual(list(result.columns), COLUMNS)
                for symbol in HK_SYMBOLS:
                    frame = result[result["symbol"] == symbol]
                    self.assertGreater(len(frame), 1000)
                    self.assertEqual(frame["symbol"].iloc[0], symbol)
                    self.assertTrue(frame["report_date"].notna().all())
                    self.assertTrue((frame["volume"] >= 0).all())
            finally:
                tickers._ticker_map["AAPL"].duckdb_client.close()


if __name__ == "__main__":
    unittest.main()
