"""Exercise the published V2 schema with local DuckDB, without network access."""

import hashlib
import json
import tempfile
import unittest
from unittest.mock import Mock
from pathlib import Path
from types import SimpleNamespace

import duckdb
import pandas as pd

from defeatbeta_api.client.hugging_face_client import HuggingFaceClient
from defeatbeta_api.data.ticker import Ticker
from defeatbeta_api.utils.const import stock_statement
from defeatbeta_api.utils.util import (load_finance_template, load_item_dictionary,
                                        statement_template_type)


class TestStatementV2(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "stock_statement_v2.parquet"
        self.db = duckdb.connect()
        self.addCleanup(self.db.close)
        self.db.execute("""CREATE TABLE facts (
            symbol VARCHAR, report_date VARCHAR, item_name VARCHAR, item_value DECIMAL(38,2),
            finance_type VARCHAR, period_type VARCHAR)""")
        self.ticker = Ticker.__new__(Ticker)
        self.ticker.ticker = "TEST"
        self.ticker.company_meta = SimpleNamespace(statement_template_code=lambda symbol: "N")
        self.ticker.duckdb_client = SimpleNamespace(statement_templates=lambda market: None, query=lambda sql: self.db.sql(sql).df())
        self.ticker.huggingface_client = SimpleNamespace(get_url_path=self.url)

    def url(self, table, market="US"):
        self.assertEqual(market, "US")
        self.assertEqual(table, "stock_statement_v2")
        return self.path.as_posix()

    def write(self, rows):
        self.db.executemany("INSERT INTO facts VALUES ('TEST', ?, ?, ?, ?, ?)", rows)
        self.db.execute("COPY facts TO ? (FORMAT PARQUET)", [str(self.path)])

    def test_schema_route_and_templates(self):
        self.assertTrue(HuggingFaceClient().get_url_path(stock_statement).endswith(
            "/data/US/stock_statement_v2.parquet"))
        labels = load_item_dictionary()
        registry = set()

        def check(items):
            for item in items:
                self.assertIn(item.label_key or item.title, labels)
                if item.key.startswith("EQ"):
                    registry.add(item.key)
                check(item.children)

        for industry in ("default", "bank", "insurance", "investment"):
            for statement in ("income_statement", "balance_sheet", "cash_flow"):
                check(load_finance_template(statement, industry).values())
        self.assertNotIn("EQYSH", registry)
        self.assertEqual(len(registry), 1359)
        for code, expected in [("B", "bank"), ("I", "insurance"), ("V", "investment")]:
            self.assertEqual(statement_template_type(code), expected)
        for code in ("M", "T", "U", "N", "unknown", None):
            self.assertEqual(statement_template_type(code), "default")

    def test_official_labels_hidden_rows_and_template_selection(self):
        self.write([
            ("2025-12-31", "total_revenue", 45, "income_statement", "annual"),
            ("2025-12-31", "unadjusted_revenue", 44, "income_statement", "annual"),
            ("2025-12-31", "selling_general_and_administrative_expenses", -3, "income_statement", "annual"),
            ("2025-12-31", "fee_waivers", 10, "income_statement", "annual"),
        ])
        labels = self.ticker.annual_income_statement().df().Breakdown.tolist()
        self.assertEqual(labels, ["Total Revenue", "Selling, General and Administrative Expenses"])
        self.ticker.company_meta.statement_template_code = lambda symbol: "V"
        self.assertIn("Fee Waivers", self.ticker.annual_income_statement().df().Breakdown.tolist())

    def test_live_template_refresh_and_fallback(self):
        self.write([("2025-12-31", "total_revenue", 45, "income_statement", "annual")])
        client = HuggingFaceClient()
        self.ticker.duckdb_client.statement_templates = client.statement_templates
        self.ticker.company_meta.statement_template_code = lambda symbol: "X"
        client.session.get = Mock()
        name = "US/stock_statement_templates_v2.json"
        rows = [{"key": "EQT07", "title": "TOTAL_REVENUE"}]
        layout = dict.fromkeys(("balance_sheet", "income_statement", "cash_flow"), rows)
        bundle = {"schema_version": 1, "default": "N", "templates": {
            **dict.fromkeys("NBIV", layout),
            "X": {**layout, "income_statement": [{**rows[0], "label_key": "CUSTOM"}]},
        }, "labels": {"TOTAL_REVENUE": "General", "CUSTOM": "First"}}

        def publish():
            raw = json.dumps(bundle).encode()
            client.dataset_spec = {"hashes": {name: hashlib.sha256(raw).hexdigest()}}
            client.session.get.return_value.content = raw

        def title():
            return self.ticker.annual_income_statement().df().Breakdown.tolist()

        self.assertEqual(title(), ["Total Revenue"])
        client.session.get.assert_not_called()
        publish()
        self.assertEqual(title(), ["First"])
        self.assertTrue(client.session.get.call_args[0][0].endswith("/data/" + name))
        self.assertIsNone(client.statement_templates("HK"))
        client.dataset_spec["update_time"] = "later"
        self.assertEqual(title(), ["First"])
        self.assertEqual(client.session.get.call_count, 1)
        bundle["labels"]["CUSTOM"] = "Updated"
        publish()
        raw = client.session.get.return_value.content
        client.session.get.return_value.content = b"{}"
        with self.assertLogs(level="WARNING"):
            self.assertEqual(title(), ["First"])
        client.session.get.return_value.content = raw
        self.assertEqual(title(), ["Updated"])
        del bundle["labels"]["CUSTOM"]
        publish()
        with self.assertLogs(level="WARNING"):
            self.assertEqual(title(), ["Updated"])
        client.session.get.side_effect = RuntimeError("offline")
        with self.assertLogs(level="WARNING"):
            self.assertEqual(title(), ["Updated"])

    def test_dated_ttm_and_supplemental_sections(self):
        self.write([
            ("2025-12-31", "total_revenue", 10, "income_statement", "annual"),
            ("2025-12-31", "total_revenue", 9, "income_statement", "TTM"),
            ("2025-12-31", "gross_profit", 3, "income_statement", "TTM"),
            ("2026-03-31", "total_revenue", 12, "income_statement", "TTM"),
            ("2026-03-31", "total_revenue", 4, "income_statement", "quarterly"),
            ("2026-03-31", "ebitda", 2, "income_statement", "quarterly"),
            ("2026-03-31", "policy_loans", 1, "balance_sheet", "annual"),
            ("2026-03-31", "gross_profit", 2, "income_statement", "quarterly"),
        ])
        quarterly = self.ticker.quarterly_income_statement().df().set_index("Breakdown")
        self.assertEqual(quarterly.columns.tolist(), ["TTM", "2026-03-31"])
        self.assertEqual(quarterly.loc["Total Revenue"].tolist(), [12, 4])
        self.assertEqual(quarterly.loc["Gross Profit", "TTM"], "*")
        self.assertEqual(quarterly.loc["EBITDA", "2026-03-31"], 2)
        self.assertEqual(self.ticker.annual_income_statement().df().columns.tolist(),
                         ["Breakdown", "2025-12-31"])
        self.ticker.company_meta.statement_template_code = lambda symbol: "I"
        self.assertIn("Policy Loans", self.ticker.annual_balance_sheet().df().Breakdown.tolist())
        self.assertTrue(self.ticker.annual_cash_flow().df().empty)

    def test_missing_and_repeated_quarters_do_not_cancel_out(self):
        rows = []
        for day in ("2025-06-30", "2025-09-30", "2026-01-31", "2026-03-31",
                    "2026-06-30", "2026-09-30", "2026-12-31"):
            rows.extend([
                (day, "total_revenue", 50, "income_statement", "quarterly"),
                (day, "net_income_available_to_common_stockholders", 2, "income_statement", "quarterly"),
                (day, "total_assets", 100, "balance_sheet", "quarterly"),
            ])
        self.write(rows)
        self.ticker.company_meta.get_company_info = lambda symbol: {"financial_currency": "USD"}
        revenue = self.ticker.ttm_revenue()
        self.assertEqual(revenue.ttm_total_revenue.tolist(), [200])
        self.assertEqual(str(revenue.report_date.iloc[0])[:10], "2026-12-31")
        self.assertEqual(self.ticker.roa().report_date.tolist(),
                         ["2026-06-30", "2026-09-30", "2026-12-31"])

    def test_zero_average_capital_does_not_produce_infinity(self):
        rows = []
        for day in ("2026-03-31", "2026-06-30"):
            for name, value in (("net_income_available_to_common_stockholders", -1),
                                ("ebit", 2), ("tax_rate_calculated", 0.2)):
                rows.append((day, name, value, "income_statement", "quarterly"))
            for name in ("total_assets", "equity_attributable_to_parent_stockholders",
                         "total_equity", "total_current_liabilities"):
                rows.append((day, name, 0, "balance_sheet", "quarterly"))
        self.write(rows)
        for metric in ("roa", "roe", "roic", "roce"):
            result = getattr(self.ticker, metric)()
            self.assertEqual(len(result), 1)
            self.assertTrue(result[metric].isna().all())

    def wacc_quarter(self, day, interest=None, field="interest_expense_net_of_capitalized_interest"):
        rows = [
            (day, "total_debt", 100, "balance_sheet", "quarterly"),
            (day, "pretax_income", 50, "income_statement", "quarterly"),
            (day, "provision_for_income_tax", -10, "income_statement", "quarterly"),
            (day, "tax_rate_calculated", 0.2, "income_statement", "quarterly"),
        ]
        if interest is not None:
            rows.append((day, field, interest, "income_statement", "quarterly"))
        return rows

    def mock_wacc_market(self):
        self.ticker.company_meta.get_company_info = lambda symbol: {"financial_currency": "USD"}
        self.ticker.market_capitalization = lambda: pd.DataFrame({
            "symbol": "TEST", "report_date": ["2026-03-31", "2026-06-30", "2026-07-01"],
            "market_capitalization": [500, 600, 700],
        })
        self.ticker.treasure = SimpleNamespace(daily_treasure_yield=lambda: pd.DataFrame({
            "report_date": ["2026-03-31"], "bc_10year": [0.04],
        }))
        self.ticker.beta = lambda period: pd.DataFrame({"beta": [1.1]})

    def test_missing_interest_stops_wacc_and_blocks_current_dcf(self):
        self.mock_wacc_market()
        self.write(self.wacc_quarter("2026-03-31", -2) + self.wacc_quarter("2026-06-30") + [
            ("2026-06-30", "interest_expense_net_of_capitalized_interest", -9, "income_statement", "TTM"),
        ])
        result = self.ticker.wacc()
        self.assertEqual(result.report_date.dt.strftime("%Y-%m-%d").tolist(), ["2026-03-31"])
        self.assertEqual(result.interest_expense.tolist(), [2])
        with self.assertRaisesRegex(ValueError, "2026-06-30 is missing interest expense"):
            self.ticker.dcf_data()

    def test_no_complete_quarter_returns_empty_wacc(self):
        self.write(self.wacc_quarter("2026-06-30"))
        result = self.ticker.wacc()
        self.assertTrue(result.empty)
        self.assertIn("wacc", result)
        with self.assertRaisesRegex(ValueError, "2026-06-30 is missing interest expense"):
            self.ticker.dcf_data()

    def test_partial_new_statement_stops_wacc_even_without_any_wacc_keys(self):
        self.mock_wacc_market()
        self.write(self.wacc_quarter("2026-03-31", -2) + [
            ("2026-06-30", "total_assets", 900, "balance_sheet", "quarterly"),
        ])
        self.assertEqual(self.ticker.wacc().report_date.max(), pd.Timestamp("2026-03-31"))

    def test_explicit_zero_bank_interest_allows_daily_wacc(self):
        self.mock_wacc_market()
        self.write(self.wacc_quarter("2026-06-30", 0, "interest_expense_cost_of_revenue"))
        result = self.ticker.wacc()
        self.assertEqual(result.report_date.max(), pd.Timestamp("2026-07-01"))
        self.assertEqual(result.cost_of_debt.tolist(), [0, 0])

    def test_dcf_cash_uses_field_key_even_if_hidden(self):
        key = "cash_cash_equivalents_and_short_term_investments"
        self.write([("2026-03-31", key, 10, "balance_sheet", "quarterly"),
                    ("2026-06-30", key, 42, "balance_sheet", "quarterly"),
                    ("2026-06-30", "cash_and_cash_equivalents", 12, "balance_sheet", "quarterly"),
                    ("2026-06-30", "short_term_investments", 5, "balance_sheet", "quarterly"),
                    ("2026-09-30", key, 500, "balance_sheet", "annual")])
        self.ticker.quarterly_balance_sheet = Mock(side_effect=AssertionError("display lookup"))
        self.assertEqual(self.ticker._dcf_cash_usd("USD"), 42)

    def test_dcf_cash_sums_same_quarter_components(self):
        self.write([("2026-06-30", "cash_and_cash_equivalents", 12, "balance_sheet", "quarterly"),
                    ("2026-06-30", "short_term_investments", 5, "balance_sheet", "quarterly")])
        self.assertEqual(self.ticker._dcf_cash_usd("USD"), 17)

    def test_dcf_missing_cash_does_not_use_an_older_quarter(self):
        self.write([("2026-03-31", "cash_cash_equivalents_and_short_term_investments", 10, "balance_sheet", "quarterly"),
                    ("2026-03-31", "short_term_investments", 5, "balance_sheet", "quarterly"),
                    ("2026-06-30", "cash_and_cash_equivalents", 60, "balance_sheet", "quarterly")])
        with self.assertRaisesRegex(ValueError, "quarterly cash"):
            self.ticker._dcf_cash_usd("USD")

    def test_native_ttm_requires_both_components_for_the_same_date(self):
        self.ticker.company_meta.get_company_info = lambda symbol: {"financial_currency": "USD"}
        self.write([
            ("2025-12-31", "cash_flow_from_operating_activities_indirect", 120, "cash_flow", "TTM"),
            ("2026-03-31", "capital_expenditure_calculated", 15, "cash_flow", "TTM"),
            ("2026-03-31", "cash_flow_from_operating_activities_indirect", 10, "cash_flow", "quarterly"),
            ("2026-06-30", "cash_flow_from_used_in_operating_activities_direct", 150, "cash_flow", "TTM"),
            ("2026-06-30", "capital_expenditure_reported", -20, "cash_flow", "TTM"),
        ])
        result = self.ticker.ttm_fcf()
        self.assertEqual(result.ttm_free_cash_flow_usd.tolist(), [130])
        self.assertTrue(result.report_date_2_fcf.isna().all())

    def test_derived_metrics_keep_public_names_and_signs(self):
        rows = []
        for date in ("2025-03-31", "2025-06-30", "2025-09-30", "2025-12-31"):
            for field, value in [("total_revenue", 100), ("net_income_available_to_common_stockholders", 8),
                                 ("total_operating_profit_loss", 20), ("ebit", 15), ("tax_rate_calculated", .2)]:
                rows.append((date, field, value, "income_statement", "quarterly"))
            for field, value in [("total_equity", 50), ("long_term_debt", 20), ("preferred_stock", 5)]:
                rows.append((date, field, value, "balance_sheet", "quarterly"))
            for field, value in [("cash_flow_from_operating_activities_indirect", 30),
                                 ("capital_expenditure_calculated", 7), ("free_cash_flow_to_firm", 999)]:
                rows.append((date, field, value, "cash_flow", "quarterly"))
        rows.extend([("2025-12-31", "cash_flow_from_operating_activities_indirect", 101, "cash_flow", "TTM"),
                     ("2025-12-31", "capital_expenditure_calculated", 5, "cash_flow", "TTM")])
        self.write(rows)
        self.ticker.company_meta = SimpleNamespace(get_company_info=lambda symbol: {"financial_currency": "USD"})
        self.assertEqual(self.ticker.quarterly_net_margin().net_margin.tolist(), [.08] * 4)
        self.assertEqual(self.ticker.quarterly_operating_margin().operating_income.tolist(), [20] * 4)
        self.assertEqual(self.ticker.quarterly_fcf_margin().free_cash_flow.tolist(), [23] * 4)
        self.assertEqual(self.ticker.ttm_fcf().ttm_free_cash_flow.tolist(), [92])
        self.assertEqual(self.ticker.roic().nopat.tolist(), [12] * 3)
