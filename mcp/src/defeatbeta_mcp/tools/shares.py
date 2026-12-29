import pandas as pd

from .util import create_ticker


def get_stock_shares_outstanding(symbol: str):
    """Return historical shares outstanding in whole shares for a US or HK symbol.

    Keep leading zeros in HK symbols such as 0700.HK. HK report_date is
    the fiscal period end. Counts include all common share classes of the
    issuer. US observations retain the dates supplied by YCharts.
    """
    symbol = symbol.upper()
    frame = create_ticker(symbol).shares()
    data = [
        {"report_date": str(row.report_date)[:10],
         "shares_outstanding": None if pd.isna(row.shares_outstanding) else int(row.shares_outstanding)}
        for row in frame.itertuples(index=False)
    ]
    return {"symbol": symbol, "rows_returned": len(data), "data": data}
