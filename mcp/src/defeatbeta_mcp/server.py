import logging
import sys

from mcp.server import MCPServer
from mcp.types import Icon

from .tools.util import get_http_proxy
from .tools.officers import get_stock_officers
from .tools.calendar import get_stock_earning_calendar
from .tools.profile import get_stock_profile
from .tools.sec_filing import get_stock_sec_filings
from .tools.meta import get_latest_data_update_date
from .tools.price import get_stock_price
from .tools.transcripts import get_stock_earning_call_transcripts_list, get_stock_earning_call_transcript
from .tools.news import get_stock_news
from .tools.statement import get_stock_quarterly_income_statement, get_stock_annual_income_statement, \
    get_stock_quarterly_balance_sheet, get_stock_annual_balance_sheet, get_stock_quarterly_cash_flow, \
    get_stock_annual_cash_flow
from .tools.breakdown import get_revenue_breakdown
from .tools.margin import get_stock_quarterly_gross_margin, get_stock_annual_gross_margin, \
    get_stock_quarterly_operating_margin, get_stock_annual_operating_margin, \
    get_stock_quarterly_net_margin, get_stock_annual_net_margin, \
    get_stock_quarterly_ebitda_margin, get_stock_annual_ebitda_margin, \
    get_stock_quarterly_fcf_margin, get_stock_annual_fcf_margin, \
    get_industry_quarterly_gross_margin, get_industry_quarterly_net_margin, get_industry_quarterly_ebitda_margin
from .tools.eps import get_stock_eps_and_ttm_eps
from .tools.pe import get_stock_ttm_pe, get_industry_ttm_pe
from .tools.cap import get_stock_market_capitalization
from .tools.shares import get_stock_shares_outstanding
from .tools.ps import get_stock_ps_ratio, get_industry_ps_ratio
from .tools.pb import get_stock_pb_ratio, get_industry_pb_ratio
from .tools.peg import get_stock_peg_ratio
from .tools.roe import get_stock_quarterly_roe, get_industry_quarterly_roe
from .tools.roa import get_stock_quarterly_roa, get_industry_quarterly_roa
from .tools.roic import get_stock_quarterly_roic
from .tools.wacc import get_stock_wacc
from .tools.sp500 import get_sp500_historical_annual_returns, get_sp500_cagr_returns, get_sp500_cagr_returns_rolling
from .tools.treasure import get_daily_treasury_yield
from .tools.em import get_stock_quarterly_equity_multiplier, get_industry_quarterly_equity_multiplier
from .tools.asserts import get_stock_quarterly_asset_turnover, get_industry_quarterly_asset_turnover
from .tools.de import get_stock_quarterly_debt_to_equity
from .tools.ev import get_stock_enterprise_value, get_stock_enterprise_to_revenue, get_stock_enterprise_to_ebitda
from .tools.growth import get_stock_quarterly_revenue_yoy_growth, get_stock_annual_revenue_yoy_growth, \
    get_stock_quarterly_operating_income_yoy_growth, get_stock_annual_operating_income_yoy_growth, \
    get_stock_quarterly_ebitda_yoy_growth, get_stock_annual_ebitda_yoy_growth, \
    get_stock_quarterly_net_income_yoy_growth, get_stock_annual_net_income_yoy_growth, \
    get_stock_quarterly_fcf_yoy_growth, get_stock_annual_fcf_yoy_growth, \
    get_stock_quarterly_diluted_eps_yoy_growth, get_stock_quarterly_ttm_diluted_eps_yoy_growth
from .tools.dcf import get_stock_dcf_analysis

mcp = MCPServer(
    name="Defeat Beta API",
    instructions="""
                    An open-source alternative to Yahoo Finance's market data APIs with higher reliability.
                """,
    website_url="https://github.com/defeat-beta/defeatbeta-api",
    icons=[
        Icon(
            src="https://github.com/defeat-beta/defeatbeta-api/blob/main/doc/favicon.ico?raw=true",
            mime_type="image/x-icon"
        )
    ]
)

# defeatbeta-api fetches datasets with httpx, which logs every request at INFO.
logging.getLogger("httpx").setLevel(logging.WARNING)


# Meta / system tools
mcp.tool()(get_latest_data_update_date)

# Market / Economy
mcp.tool()(get_sp500_historical_annual_returns)
mcp.tool()(get_sp500_cagr_returns)
mcp.tool()(get_sp500_cagr_returns_rolling)
mcp.tool()(get_daily_treasury_yield)

# Stock core data
mcp.tool()(get_stock_profile)
mcp.tool()(get_stock_price)
mcp.tool()(get_stock_shares_outstanding)
mcp.tool()(get_stock_officers)
mcp.tool()(get_stock_earning_calendar)
mcp.tool()(get_stock_sec_filings)

# Earnings
mcp.tool()(get_stock_earning_call_transcripts_list)
mcp.tool()(get_stock_earning_call_transcript)

# News
mcp.tool()(get_stock_news)

# Financial Statement
mcp.tool()(get_stock_quarterly_income_statement)
mcp.tool()(get_stock_annual_income_statement)
mcp.tool()(get_stock_quarterly_balance_sheet)
mcp.tool()(get_stock_annual_balance_sheet)
mcp.tool()(get_stock_quarterly_cash_flow)
mcp.tool()(get_stock_annual_cash_flow)

# Revenue Breakdown
mcp.tool()(get_revenue_breakdown)

# Margin
mcp.tool()(get_stock_quarterly_gross_margin)
mcp.tool()(get_stock_annual_gross_margin)
mcp.tool()(get_stock_quarterly_operating_margin)
mcp.tool()(get_stock_annual_operating_margin)
mcp.tool()(get_stock_quarterly_net_margin)
mcp.tool()(get_stock_annual_net_margin)
mcp.tool()(get_stock_quarterly_ebitda_margin)
mcp.tool()(get_stock_annual_ebitda_margin)
mcp.tool()(get_stock_quarterly_fcf_margin)
mcp.tool()(get_stock_annual_fcf_margin)
mcp.tool()(get_industry_quarterly_gross_margin)
mcp.tool()(get_industry_quarterly_net_margin)
mcp.tool()(get_industry_quarterly_ebitda_margin)

# Value
mcp.tool()(get_stock_eps_and_ttm_eps)
mcp.tool()(get_stock_ttm_pe)
mcp.tool()(get_stock_market_capitalization)
mcp.tool()(get_stock_ps_ratio)
mcp.tool()(get_stock_pb_ratio)
mcp.tool()(get_stock_peg_ratio)
mcp.tool()(get_stock_wacc)
mcp.tool()(get_stock_dcf_analysis)
mcp.tool()(get_stock_quarterly_roe)
mcp.tool()(get_stock_quarterly_roa)
mcp.tool()(get_stock_quarterly_roic)
mcp.tool()(get_stock_quarterly_equity_multiplier)
mcp.tool()(get_stock_quarterly_asset_turnover)
mcp.tool()(get_stock_quarterly_debt_to_equity)
mcp.tool()(get_stock_enterprise_value)
mcp.tool()(get_stock_enterprise_to_revenue)
mcp.tool()(get_stock_enterprise_to_ebitda)
mcp.tool()(get_industry_ttm_pe)
mcp.tool()(get_industry_ps_ratio)
mcp.tool()(get_industry_pb_ratio)
mcp.tool()(get_industry_quarterly_roe)
mcp.tool()(get_industry_quarterly_roa)
mcp.tool()(get_industry_quarterly_equity_multiplier)
mcp.tool()(get_industry_quarterly_asset_turnover)

# Growth
mcp.tool()(get_stock_quarterly_revenue_yoy_growth)
mcp.tool()(get_stock_annual_revenue_yoy_growth)
mcp.tool()(get_stock_quarterly_operating_income_yoy_growth)
mcp.tool()(get_stock_annual_operating_income_yoy_growth)
mcp.tool()(get_stock_quarterly_ebitda_yoy_growth)
mcp.tool()(get_stock_annual_ebitda_yoy_growth)
mcp.tool()(get_stock_quarterly_net_income_yoy_growth)
mcp.tool()(get_stock_annual_net_income_yoy_growth)
mcp.tool()(get_stock_quarterly_fcf_yoy_growth)
mcp.tool()(get_stock_annual_fcf_yoy_growth)
mcp.tool()(get_stock_quarterly_diluted_eps_yoy_growth)
mcp.tool()(get_stock_quarterly_ttm_diluted_eps_yoy_growth)

def main():
    proxy = get_http_proxy()
    print(
        f"[MCP] Resolved outbound proxy = {proxy or '<none>'}",
        file=sys.stderr
    )
    mcp.run()

if __name__ == "__main__":
    main()
