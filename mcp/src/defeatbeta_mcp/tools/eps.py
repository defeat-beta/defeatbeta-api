import pandas as pd

from .util import CompanyMeta, create_ticker, get_http_proxy


def get_stock_eps_and_ttm_eps(symbol: str):
    """Return period and trailing diluted EPS for a US or Hong Kong listing.

    Each record contains report_date (period end), diluted_eps and
    ttm_diluted_eps. Hong Kong periods are quarters or half-years, in
    financial reporting currency. Incomplete trailing windows return null.

    Args:
        symbol: Listing symbol, e.g. "TSLA" or "0700.HK".
    """
    symbol = symbol.upper()
    ticker = create_ticker(symbol)
    df = ticker.ttm_eps()

    if df.empty:
        return {
            "symbol": symbol,
            "message": "No historical EPS or TTM EPS data available for this symbol."
        }

    df['report_date'] = pd.to_datetime(df['report_date'])
    data_records = (
        df[['report_date', 'eps', 'tailing_eps']]
        .rename(columns={'eps': 'diluted_eps', 'tailing_eps': 'ttm_diluted_eps'})
        .copy()
    )
    data_records['report_date'] = data_records['report_date'].dt.strftime('%Y-%m-%d')
    currency = "USD"
    if symbol.endswith(".HK"):
        meta = CompanyMeta(market="HK", http_proxy=get_http_proxy())
        info = meta.get_company_info(symbol) or {}
        currency = info.get("financial_currency")
        if pd.isna(currency):
            currency = None
    return {
        "symbol": symbol,
        "currency": currency,
        "rows_returned": len(data_records),
        "data": data_records.astype(object).where(data_records.notna(), None).to_dict(orient="records")
    }
