<!-- START doctoc generated TOC please keep comment here to allow auto update -->
<!-- DON'T EDIT THIS SECTION, INSTEAD RE-RUN doctoc TO UPDATE -->
**Table of Contents**  *generated with [DocToc](https://github.com/thlorenz/doctoc)*

- [Market coverage](#market-coverage)
  - [Files and sources](#files-and-sources)
  - [Market notes](#market-notes)

<!-- END doctoc generated TOC please keep comment here to allow auto update -->

# Market coverage

## Files and sources

Each row is a file in the [published dataset][dataset]. A link opens the source
page for that market. **—** means no file is published in that market directory.
Stock-specific links use Apple (`AAPL`) and Tencent (`0700.HK`) as examples.

| File | [United States · US][us] | [Hong Kong · HK][hk] |
| --- | --- | --- |
| `company_tickers.json` | [SEC EDGAR][sec-tickers] + [Yahoo Finance][us-financials] | [HKEX securities lists][hk-list] + [Yahoo Finance][hk-financials] |
| `stock_prices.parquet` | [Yahoo Finance][us-history] | [Yahoo Finance][hk-history] |
| `stock_dividend_events.parquet` | [Yahoo Finance][us-history] | [Yahoo Finance][hk-history] |
| `stock_split_events.parquet` | [Yahoo Finance][us-history] | [Yahoo Finance][hk-history] |
| `stock_profile.parquet` | [Yahoo Finance][us-profile] | [Yahoo Finance][hk-profile] |
| `stock_officers.parquet` | [Yahoo Finance][us-profile] | [Yahoo Finance][hk-profile] |
| `stock_news.parquet` | [Yahoo Finance][us-news] | [Yahoo Finance][hk-news] + [Yahoo Finance HK][hk-local-news] |
| `stock_earning_calendar.parquet` | [Nasdaq earnings calendar][nasdaq] | [HKEXnews announcements][hkexnews] |
| `stock_earning_call_transcripts.parquet` | [Yahoo Finance][us-calls] | [Yahoo Finance][hk-calls] |
| `stock_statement.parquet` | [Yahoo Finance][us-financials] · Frozen for clients ≤ 0.0.63 | — |
| `stock_statement_templates_v2.json` | [Yahoo Finance][us-financials] · Layouts and English labels | — |
| `stock_statement_v2.parquet` | Yahoo Finance · [Income][us-financials] · [Balance sheet][us-balance] · [Cash flow][us-cash] | — |
| `stock_revenue_breakdown.parquet` | [Stock Analysis][breakdown] | [Stock Analysis][hk-breakdown] |
| `stock_tailing_eps.parquet` | YCharts · [Quarterly EPS][eps] · [TTM EPS][ttm] | [Stock Analysis][hk-eps] |
| `stock_shares_outstanding.parquet` | [YCharts][shares] | [Stock Analysis][hk-shares] |
| `stock_sec_filing.parquet` | [SEC EDGAR filings][filings] | — |
| `exchange_rate.parquet` | [Yahoo Finance USD pairs][fx] | — |
| `daily_treasury_yield.parquet` | [U.S. Treasury yield curve][treasury] | — |

Check [spec.json][spec] for each file's last update, keyed by market and filename
(e.g. `HK/stock_prices.parquet`). Coverage and history vary by listing. Check
`report_date` for the latest observation for a specific symbol.

## Market notes

- **US statements.** Version 0.0.64 reads V2 for statements and related metrics.
  The US catalog includes Yahoo's [financial statement][us-financials]
  template code when available. The two statement files share a schema. Field definitions, signs, values and available
  periods can differ. Keep their histories separate. See the
  [statement examples](Finance_Examples.md#1-stock-statement).

- **Catalogs.** The US catalog uses SEC tickers and CIKs, plus selected ETFs.
  HK uses HKEX codes and ISINs. Keep leading zeros and the `.HK` suffix.
  Yahoo Finance supplies the reporting currency (`financial_currency`) for both.
- **Prices and currencies.** Prices and dividends use the listing's quote
  currency, which can differ from its reporting currency. HK trading dates use
  Hong Kong time. Yahoo's daily history can have gaps. The US exchange rate file
  includes non-US currencies such as HKD.
- **Earnings calendar.** US records use Nasdaq time labels and the last day
  of the reported fiscal month. HK results announcements give the local release
  time (`HH:MM`). Board meeting notices give provisional dates marked
  `time-not-supplied`. Meetings can be rescheduled or cancelled.
- **Earnings calls.** HK half-year calls use fiscal quarters 2 and 4 for H1
  and H2 respectively. Only full transcripts are included.
- **Revenue breakdowns.** HK includes annual, half-year, quarterly and trailing
  revenue where available. Amounts use the source table's currency, which may
  differ from the catalog. Segment and geographic totals can differ. Keep
  child tables separate from their parent when summing components.
- **EPS.** HK diluted EPS uses the issuer's reporting currency and retains
  the source's split adjustments. Trailing EPS sums four consecutive quarters
  or two consecutive half-years. Incomplete windows remain null.
- **Shares outstanding.** HK counts cover all common share classes at fiscal
  period end. US records can also include observations between period ends.

[dataset]: https://huggingface.co/datasets/defeatbeta/yahoo-finance-data
[us]: https://huggingface.co/datasets/defeatbeta/yahoo-finance-data/tree/main/data/US
[hk]: https://huggingface.co/datasets/defeatbeta/yahoo-finance-data/tree/main/data/HK
[spec]: https://huggingface.co/datasets/defeatbeta/yahoo-finance-data/blob/main/spec.json
[sec-tickers]: https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data
[hk-list]: https://www.hkex.com.hk/Services/Trading/Securities/Securities-Lists?sc_lang=en
[us-financials]: https://finance.yahoo.com/quote/AAPL/financials/
[hk-financials]: https://finance.yahoo.com/quote/0700.HK/financials/
[us-history]: https://finance.yahoo.com/quote/AAPL/history/
[hk-history]: https://finance.yahoo.com/quote/0700.HK/history/
[us-profile]: https://finance.yahoo.com/quote/AAPL/profile/
[hk-profile]: https://finance.yahoo.com/quote/0700.HK/profile/
[us-news]: https://finance.yahoo.com/quote/AAPL/news/
[hk-news]: https://finance.yahoo.com/quote/0700.HK/news/
[hk-local-news]: https://hk.finance.yahoo.com/quote/0700.HK/news/
[nasdaq]: https://www.nasdaq.com/market-activity/earnings
[hkexnews]: https://www1.hkexnews.hk/search/titlesearch.xhtml?lang=en
[us-calls]: https://finance.yahoo.com/quote/AAPL/earnings-calls/
[hk-calls]: https://finance.yahoo.com/quote/0700.HK/earnings-calls/
[us-balance]: https://finance.yahoo.com/quote/AAPL/balance-sheet/
[us-cash]: https://finance.yahoo.com/quote/AAPL/cash-flow/
[breakdown]: https://stockanalysis.com/stocks/aapl/financials/metrics/
[hk-breakdown]: https://stockanalysis.com/quote/hkg/0700/financials/metrics/
[eps]: https://ycharts.com/companies/AAPL/eps
[ttm]: https://ycharts.com/companies/AAPL/eps_ttm
[shares]: https://ycharts.com/companies/AAPL/shares_outstanding
[hk-eps]: https://stockanalysis.com/quote/hkg/0700/financials/income-statement/?p=quarterly
[hk-shares]: https://stockanalysis.com/quote/hkg/0700/financials/balance-sheet/?p=quarterly
[filings]: https://www.sec.gov/edgar/browse/?CIK=320193&owner=exclude
[fx]: https://finance.yahoo.com/quote/HKD%3DX/history/
[treasury]: https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?type=daily_treasury_yield_curve
