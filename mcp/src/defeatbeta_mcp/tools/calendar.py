import pandas as pd

from .util import create_ticker


def get_stock_earning_calendar(symbol: str):
    """List earnings announcements for a US or Hong Kong ticker such as AAPL or 0700.HK.

    report_date is the announcement date. fiscal_quarter_ending is the end
    of the reported period, or null if unknown. HK time is the local release
    time (HH:MM) or time-not-supplied. Upcoming HK dates reflect announced
    results meetings and can change. US times retain Nasdaq's labels.
    """
    symbol = symbol.upper()
    frame = create_ticker(symbol).calendar()
    events = []
    for row in frame.itertuples(index=False):
        events.append({
            "report_date": str(row.report_date)[:10],
            "time": row.time,
            "name": row.name,
            "fiscal_quarter_ending": None if pd.isna(row.fiscal_quarter_ending)
            else str(row.fiscal_quarter_ending)[:10],
        })
    return {"symbol": symbol, "rows_returned": len(events), "events": events}
