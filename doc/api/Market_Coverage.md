<!-- START doctoc generated TOC please keep comment here to allow auto update -->
<!-- DON'T EDIT THIS SECTION, INSTEAD RE-RUN doctoc TO UPDATE -->
**Table of Contents**  *generated with [DocToc](https://github.com/thlorenz/doctoc)*

- [Market coverage](#market-coverage)
  - [Query multiple markets](#query-multiple-markets)
  - [United States (US)](#united-states-us)
  - [Hong Kong (HK)](#hong-kong-hk)

<!-- END doctoc generated TOC please keep comment here to allow auto update -->

# Market coverage

Use the same `Ticker` and `Tickers` methods across supported markets. The symbol
selects the listing. A check mark means the API supports the market for that
query. Individual listings can still have missing records or shorter histories.
A dash means the query is unsupported for that market.

| Data | Python interface | US | HK |
| --- | --- | :---: | :---: |
| Instrument catalog | `CompanyMeta(market=...)` | ✓ | ✓ |
| [Daily prices](Finance_Examples.md#0-stock-price) | `price()` | ✓ | ✓ |
| [Dividends](Finance_Examples.md#4-stock-dividends) | `dividends()` | ✓ | ✓ |
| [Stock splits](Finance_Examples.md#3-stock-splits) | `splits()` | ✓ | ✓ |
| [Company profile](Info_Examples.md#1-stock-info) | `info()` | ✓ | ✓ |
| [Officers](Info_Examples.md#3-stock-officers) | `officers()` | ✓ | ✓ |
| [News](Info_Examples.md#5-accessing-financial-news) | `news()` | ✓ | ✓ |
| [Earnings calls](Info_Examples.md#4-accessing-earnings-call-transcripts) | `earning_call_transcripts()` | ✓ | ✓ |
| [Earnings calendar](Finance_Examples.md#2-stock-calendar) | `calendar()` | ✓ | ✓ |
| [Financial statements](Finance_Examples.md#1-stock-statement) | e.g. `quarterly_income_statement()` | ✓ | — |
| [Revenue breakdown](Finance_Examples.md#6-accessing-revenue-breakdown) | e.g. `quarterly_revenue_by_breakdown()` | ✓ | — |
| [SEC filings](Info_Examples.md#2-sec-filing) | `sec_filing()` | ✓ | — |
| [Trailing EPS](Value_Examples.md#1-stock-ttm-eps) | `ttm_eps()` | ✓ | — |
| Shares outstanding | `shares()` | ✓ | — |
| [Industry comparisons](Value_Examples.md) | e.g. `industry_ttm_pe()` | ✓ | — |

## Query multiple markets

```python
from defeatbeta_api.data.company_meta import CompanyMeta
from defeatbeta_api.data.tickers import Tickers

print(CompanyMeta(market="HK").get_company_info("0700.HK"))

stocks = Tickers(["AAPL", "0700.HK"])
prices = stocks.price()
print(prices.groupby("symbol")["report_date"].max())
```

The latest trading date can differ by symbol. The dataset update time reflects
the latest change across all files. Use each symbol's own `report_date` to check
freshness. Price and corporate action files can retain listings that have left
the current catalog. A dual-listed issuer's symbols have separate histories.

## United States (US)

- Use the listed symbol, such as `AAPL`. `CompanyMeta()` defaults to the US
  catalog and returns `cik` where available.
- Prices are in USD. The company's financial reporting currency can differ.
- The earnings calendar uses Nasdaq time labels and converts the reported
  fiscal month to its last calendar day.

## Hong Kong (HK)

- **Symbols.** Keep the leading zeros and `.HK` suffix, as in `0700.HK`.
  `CompanyMeta(market="HK")` returns `isin`. The company's country in
  `info()` can differ from its listing market.
- **Prices and events.** Trading dates, dividends and splits use Hong Kong
  time. Dividend amounts use the listing's quote currency. Yahoo Finance may
  provide intraday quotes without daily history, especially for new listings.
  Gaps remain unfilled. Some opening or closing prices fall outside Yahoo's
  reported daily range. The API preserves those values at the published precision.
- **Officers.** For HKD listings, `pay`, `exercised` and `unexercised` are
  monetary amounts in whole Hong Kong dollars.
- **Earnings calendar.** `name` is the HKEX short name. Actual releases use
  the local announcement date and time (`HH:MM`). Upcoming results meetings
  use `time-not-supplied` and can be rescheduled or cancelled. The period end
  can refer to an interim or annual period.
- **Earnings calls.** The call date uses Hong Kong time. For half-year calls,
  fiscal quarters 2 and 4 represent the entire first and second half respectively.
  Coverage grows as Yahoo publishes full calls. Single-paragraph previews are omitted.
- **Analytics.** HK financial ratios and cross-market beta are unsupported.
  Industry comparisons use US peers. Batch comparisons skip HK symbols and
  single-symbol industry methods raise `ValueError` for HK listings.

See the [dataset guide](https://huggingface.co/datasets/defeatbeta/yahoo-finance-data)
for sources, file paths and schemas, and the [changelog](../../CHANGELOG.rst)
for availability by release.
