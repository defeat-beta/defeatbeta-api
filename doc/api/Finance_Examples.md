<!-- START doctoc generated TOC please keep comment here to allow auto update -->
<!-- DON'T EDIT THIS SECTION, INSTEAD RE-RUN doctoc TO UPDATE -->
**Table of Contents**  *generated with [DocToc](https://github.com/thlorenz/doctoc)*

- [0. Stock Price](#0-stock-price)
- [1. Stock Statement](#1-stock-statement)
- [2. Stock Calendar](#2-stock-calendar)
- [3. Stock Splits](#3-stock-splits)
- [4. Stock Dividends](#4-stock-dividends)
- [5. Stock Beta](#5-stock-beta)
  - [5.1 Basic Usage - 5 Year Beta (Default)](#51-basic-usage---5-year-beta-default)
  - [5.2 Different Time Periods](#52-different-time-periods)
  - [5.3 Different Benchmark Index](#53-different-benchmark-index)
  - [5.4 Understanding Beta Values](#54-understanding-beta-values)
- [6. Accessing Revenue breakdown](#6-accessing-revenue-breakdown)
- [7. Stock TTM Revenue](#7-stock-ttm-revenue)
- [8. Stock TTM Net Income](#8-stock-ttm-net-income)

<!-- END doctoc generated TOC please keep comment here to allow auto update -->



## 0. Stock Price

```python
import defeatbeta_api
from defeatbeta_api.data.ticker import Ticker
ticker = Ticker("TSLA")
ticker.price()
```
```text
>>> ticker.price()
     symbol report_date    open   close    high     low     volume
0      TSLA  2010-06-29    1.27    1.59    1.67    1.17  281494500
1      TSLA  2010-06-30    1.72    1.59    2.03    1.55  257806500
2      TSLA  2010-07-01    1.67    1.46    1.73    1.35  123282000
3      TSLA  2010-07-02    1.53    1.28    1.54    1.25   77097000
4      TSLA  2010-07-06    1.33    1.07    1.33    1.06  103003500
...     ...         ...     ...     ...     ...     ...        ...
3716   TSLA  2025-04-07  223.78  233.29  252.00  214.25  183453800
3717   TSLA  2025-04-08  245.00  221.86  250.44  217.80  171603500
3718   TSLA  2025-04-09  224.69  272.20  274.69  223.88  219433400
3719   TSLA  2025-04-10  260.00  252.40  262.49  239.33  181722600
3720   TSLA  2025-04-11  251.84  252.31  257.74  241.36  128656900

[3721 rows x 7 columns]
```

Check the latest `report_date` for each symbol. The current session's daily bar
is skipped before the close. See [market coverage](Market_Coverage.md) for
symbol formats, trading dates and data limitations.

## 1. Stock Statement

Starting with 0.0.64, US statements use Yahoo Finance V2. The issuer's
Yahoo template code selects a general, bank, insurance or investment company
layout. Missing or unsupported codes use the general layout. The API checks
the hash of `data/US/stock_statement_templates_v2.json` when the dataset manifest
refreshes. It loads changed layouts on the next statement query. If the
download or validation fails, it uses the last verified bundle in memory
or the packaged snapshot. Rows follow
Yahoo's English labels, ordering and hierarchy. The API expands the tree
and omits hidden rows and branches with no values for the requested periods.
The Parquet file retains reported fields outside the selected layout.
Section headings may have no value of their own. An asterisk means that
the value is unavailable for that period.

```python
from defeatbeta_api.data.ticker import Ticker

ticker = Ticker("AAPL")
statement = ticker.quarterly_income_statement()
statement.print_pretty_table()
frame = statement.df()
print(frame.iloc[:5, :4])
```

The DataFrame starts with `Breakdown`, followed by the latest available
`TTM` for quarterly income and cash flow statements, then reporting dates
in descending order. Values in the DataFrame use source units. The
initial collection targets five annual and seven quarterly periods.
Actual dates depend on the issuer and the fields Yahoo supplies.

| Statement | Quarterly | Annual |
| --- | --- | --- |
| Income | `ticker.quarterly_income_statement()` | `ticker.annual_income_statement()` |
| Balance sheet | `ticker.quarterly_balance_sheet()` | `ticker.annual_balance_sheet()` |
| Cash flow | `ticker.quarterly_cash_flow()` | `ticker.annual_cash_flow()` |

Profitability and growth methods retain their result column names. Free
cash flow uses operating cash flow less capital expenditure. TTM metrics
computed from quarterly data require four consecutive quarters. When a
quarter is missing, `ttm_fcf()` can use Yahoo's TTM operating cash flow and
capital expenditure for the same date. In that case, `report_date_2_fcf`
is null. DCF uses the latest quarter's combined cash and short-term
investments or, when absent, the sum of both components for that quarter.

If the latest quarterly income statement or balance sheet lacks required
inputs such as interest expense, `wacc()` stops at the last complete quarter.
`dcf_data()` and `dcf()` require current WACC inputs.

Clients through 0.0.63 read the frozen original file. V2 starts its own
history. Check definitions and signs before comparing periods across files.
See [market coverage](Market_Coverage.md) for sources.

## 2. Stock Calendar

`report_date` is the announcement date. `fiscal_quarter_ending` is the end
of the period covered by the announcement and can be null. A company can
announce multiple periods on the same day. See [market coverage](Market_Coverage.md)
for the meaning of `time` and how scheduled releases are handled.

```python
ticker.calendar().sort_values("report_date").head(3)
```
```text
  symbol report_date               time          name fiscal_quarter_ending
0   TSLA  2023-01-25  time-not-supplied  Tesla, Inc.             2022-12-31
1   TSLA  2023-04-19  time-not-supplied  Tesla, Inc.             2023-03-31
2   TSLA  2023-07-19  time-not-supplied  Tesla, Inc.             2023-06-30
```

The corresponding MCP tool is `get_stock_earning_calendar`.

## 3. Stock Splits
```python
ticker.splits()
```
```text
>>> ticker.splits()
  symbol report_date split_factor
0   TSLA  2020-08-31          5:1
1   TSLA  2022-08-25          3:1
```

## 4. Stock Dividends
```python
ticker.dividends()
```
```text
>>> ticker.dividends()
Empty DataFrame
Columns: [symbol, report_date, amount]
Index: []
```

## 5. Stock Beta

Calculate beta (β) to measure a stock's volatility relative to the market. Beta uses monthly returns for periods ≥ 1 year (industry standard) and daily returns for shorter periods.

### 5.1 Basic Usage - 5 Year Beta (Default)
```python
ticker.beta()
```
```text
>>> ticker.beta()
  symbol report_date    beta period benchmark
0   TSLA  2025-04-11  2.8103     5y       SPY
```

### 5.2 Different Time Periods
```python
# 1 year beta (12 monthly returns)
ticker.beta("1y")

# 3 year beta (36 monthly returns)
ticker.beta("3y")

# 5 year beta (60 monthly returns)
ticker.beta("5y")

# Short-term: 3 months (daily returns)
ticker.beta("3m")

# Short-term: 30 days (daily returns)
ticker.beta("30d")
```
```text
>>> ticker.beta("1y")
  symbol report_date    beta period benchmark
0   TSLA  2025-04-11  3.1245     1y       SPY

>>> ticker.beta("3y")
  symbol report_date    beta period benchmark
0   TSLA  2025-04-11  2.9567     3y       SPY

>>> ticker.beta("5y")
  symbol report_date    beta period benchmark
0   TSLA  2025-04-11  2.8103     5y       SPY

>>> ticker.beta("3m")
  symbol report_date    beta period benchmark
0   TSLA  2025-04-11  2.6891     3m       SPY

>>> ticker.beta("30d")
  symbol report_date    beta period benchmark
0   TSLA  2025-04-11  2.4567    30d       SPY
```

### 5.3 Different Benchmark Index
```python
# Compare to S&P 500 (default)
ticker.beta("5y", benchmark="SPY")

# Compare to NASDAQ-100
ticker.beta("5y", benchmark="QQQ")

# Compare to Russell 2000
ticker.beta("5y", benchmark="IWM")
```
```text
>>> ticker.beta("5y", benchmark="SPY")
  symbol report_date    beta period benchmark
0   TSLA  2025-04-11  2.8103     5y       SPY

>>> ticker.beta("5y", benchmark="QQQ")
  symbol report_date    beta period benchmark
0   TSLA  2025-04-11  2.6542     5y       QQQ

>>> ticker.beta("5y", benchmark="IWM")
  symbol report_date    beta period benchmark
0   TSLA  2025-04-11  2.4321     5y       IWM
```

### 5.4 Understanding Beta Values
- **β = 1.0**: Stock moves with the market
- **β > 1.0**: Stock is more volatile than the market (higher risk/reward)
- **β < 1.0**: Stock is less volatile than the market (lower risk/reward)
- **β < 0.0**: Stock moves inversely to the market

**Calculation Method:**
- For periods ≥ 1 year: Uses monthly returns (e.g., 60 months for 5 years)
- For periods < 1 year: Uses daily returns
- Formula: `β = Covariance(Stock Returns, Market Returns) / Variance(Market Returns)`

## 6. Accessing Revenue breakdown

Returns revenue / KPI breakdown tables in unified long format.
Each row is one `(symbol, breakdown, period_type, report_date, series_name)` observation.
The same methods work on `Ticker` and `Tickers`. Availability varies by listing.
Half-year values stay separate from single quarters. Missing periods return no rows.

**Column descriptions:**

| Column | Description |
|--------|-------------|
| `symbol` | Stock ticker |
| `breakdown` | Stable slug identifying the breakdown table, such as `revenue-by-segment` |
| `breakdown_name` | Human-readable breakdown name |
| `period_type` | `annual`, `semiannual`, `quarterly` or `trailing` (TTM) |
| `report_date` | Period end date |
| `series_name` | Line item within the breakdown; pivot this field to columns |
| `value` | Raw numeric value |
| `value_type` | Value category, such as `CURRENCY` or `NUMBER` |
| `currency` | ISO currency code when `value_type` is `CURRENCY`; otherwise usually missing |

```python
ticker.annual_revenue_by_breakdown()
ticker.semiannual_revenue_by_breakdown()
ticker.quarterly_revenue_by_breakdown()
ticker.trailing_revenue_by_breakdown()
```
```text
>>> ticker.quarterly_revenue_by_breakdown()

  symbol           breakdown       breakdown_name period_type report_date  series_name       value value_type currency
0    AMD  revenue-by-segment  Revenue by Segment   quarterly  2021-06-30  Client and Gaming  2983000000   CURRENCY      USD
1    AMD  revenue-by-segment  Revenue by Segment   quarterly  2021-06-30        Data Center   813000000   CURRENCY      USD
2    AMD  revenue-by-segment  Revenue by Segment   quarterly  2021-06-30           Embedded    54000000   CURRENCY      USD
3    AMD  revenue-by-segment  Revenue by Segment   quarterly  2021-09-30  Client and Gaming  3126000000   CURRENCY      USD
...
```

**Data organization rules:**

The long-format DataFrame maps to a set of tables structured as:
**`period_type` -> `breakdown` -> `series_name`**

1. **Choose a period** using one of the four methods above. The source can report different totals by segment and geography. Keep child tables such as `Revenue / Total VAS Revenue` separate from the parent and exclude total rows when summing components.
2. **Split by `breakdown`**: each unique slug is a distinct breakdown table, such as revenue by segment, geography, product, or customer type
3. **Pivot `series_name`**: within one breakdown, pivot `series_name` into columns and use `report_date` as the time index
4. **Check `value_type` and `currency`**: currency values and count values may appear in the same company dataset, so do not assume every breakdown is USD revenue

**Code to split and display wide tables:**

```python
df = ticker.quarterly_revenue_by_breakdown()

for breakdown, bdf in df.groupby('breakdown'):
    breakdown_name = bdf['breakdown_name'].dropna().iloc[0]
    value_type = bdf['value_type'].dropna().iloc[0]
    currencies = sorted(bdf['currency'].dropna().unique())
    currency_label = f" ({', '.join(currencies)})" if currencies else ""

    table = bdf.pivot_table(
        index='report_date',
        columns='series_name',
        values='value',
        aggfunc='first',
    ).sort_index()

    print(f"\n[{breakdown}] {breakdown_name} - {value_type}{currency_label}")
    print(table.to_string())
```

**Example - Quarterly segment revenue:**

```text
[revenue-by-segment] Revenue by Segment - CURRENCY (USD)

series_name  Client and Gaming  Data Center  Embedded
report_date
2021-06-30         2983000000    813000000  54000000
2021-09-30         3126000000   1108000000  79000000
```

**Example - Trailing-twelve-month segment revenue:**

```text
>>> ticker.trailing_revenue_by_breakdown()

  symbol           breakdown       breakdown_name period_type report_date  series_name        value value_type currency
0    AMD  revenue-by-segment  Revenue by Segment    trailing  2021-06-30  Client and Gaming                     5776000000   CURRENCY      USD
1    AMD  revenue-by-segment  Revenue by Segment    trailing  2021-06-30  Computing and Graphics               3627000000   CURRENCY      USD
2    AMD  revenue-by-segment  Revenue by Segment    trailing  2021-06-30  Data Center                          1423000000   CURRENCY      USD
3    AMD  revenue-by-segment  Revenue by Segment    trailing  2021-06-30  Embedded                               96000000   CURRENCY      USD
```

To filter by a specific breakdown or value type:

```python
quarterly_df = ticker.quarterly_revenue_by_breakdown()
trailing_df = ticker.trailing_revenue_by_breakdown()

segment_df = quarterly_df[quarterly_df['breakdown'] == 'revenue-by-segment']
currency_df = quarterly_df[quarterly_df['value_type'] == 'CURRENCY']
number_df = quarterly_df[quarterly_df['value_type'] == 'NUMBER']

# List all available breakdown tables for a ticker
quarterly_df[['breakdown', 'breakdown_name', 'value_type', 'currency']].drop_duplicates()
```
## 7. Stock TTM Revenue
```python
ticker.ttm_revenue()
```
```text
>>> ticker.ttm_revenue()
  symbol report_date  ttm_total_revenue                                                                                              report_date_2_revenue exchange_report_date  exchange_to_usd_rate  ttm_total_revenue_usd
0   TSLA  2024-03-31       9.474500e+10  {"2023-06-30":24927000000.00,"2023-09-30":23350000000.00,"2023-12-31":25167000000.00,"2024-03-31":21301000000.00}           2024-03-31                   1.0           9.474500e+10
1   TSLA  2024-06-30       9.531800e+10  {"2023-09-30":23350000000.00,"2023-12-31":25167000000.00,"2024-03-31":21301000000.00,"2024-06-30":25500000000.00}           2024-06-30                   1.0           9.531800e+10
2   TSLA  2024-09-30       9.715000e+10  {"2023-12-31":25167000000.00,"2024-03-31":21301000000.00,"2024-06-30":25500000000.00,"2024-09-30":25182000000.00}           2024-09-30                   1.0           9.715000e+10
3   TSLA  2024-12-31       9.769000e+10  {"2024-03-31":21301000000.00,"2024-06-30":25500000000.00,"2024-09-30":25182000000.00,"2024-12-31":25707000000.00}           2024-12-31                   1.0           9.769000e+10
4   TSLA  2025-03-31       9.572400e+10  {"2024-06-30":25500000000.00,"2024-09-30":25182000000.00,"2024-12-31":25707000000.00,"2025-03-31":19335000000.00}           2025-03-31                   1.0           9.572400e+10
5   TSLA  2025-06-30       9.272000e+10  {"2024-09-30":25182000000.00,"2024-12-31":25707000000.00,"2025-03-31":19335000000.00,"2025-06-30":22496000000.00}           2025-06-30                   1.0           9.272000e+10
```

## 8. Stock TTM Net Income
```python
ticker.ttm_net_income_common_stockholders()
```
```text
>>> ticker.ttm_net_income_common_stockholders()
  symbol report_date  ttm_net_income                                                                                       report_date_2_net_income exchange_report_date  exchange_to_usd_rate  ttm_net_income_usd
0   TSLA  2024-03-31    1.391300e+10  {"2023-06-30":2703000000.00,"2023-09-30":1851000000.00,"2023-12-31":7927000000.00,"2024-03-31":1432000000.00}           2024-03-31                   1.0        1.391300e+10
1   TSLA  2024-06-30    1.261000e+10  {"2023-09-30":1851000000.00,"2023-12-31":7927000000.00,"2024-03-31":1432000000.00,"2024-06-30":1400000000.00}           2024-06-30                   1.0        1.261000e+10
2   TSLA  2024-09-30    1.292600e+10  {"2023-12-31":7927000000.00,"2024-03-31":1432000000.00,"2024-06-30":1400000000.00,"2024-09-30":2167000000.00}           2024-09-30                   1.0        1.292600e+10
3   TSLA  2024-12-31    7.313000e+09  {"2024-03-31":1432000000.00,"2024-06-30":1400000000.00,"2024-09-30":2167000000.00,"2024-12-31":2314000000.00}           2024-12-31                   1.0        7.313000e+09
4   TSLA  2025-03-31    6.290000e+09   {"2024-06-30":1400000000.00,"2024-09-30":2167000000.00,"2024-12-31":2314000000.00,"2025-03-31":409000000.00}           2025-03-31                   1.0        6.290000e+09
5   TSLA  2025-06-30    6.062000e+09   {"2024-09-30":2167000000.00,"2024-12-31":2314000000.00,"2025-03-31":409000000.00,"2025-06-30":1172000000.00}           2025-06-30                   1.0        6.062000e+09
```
