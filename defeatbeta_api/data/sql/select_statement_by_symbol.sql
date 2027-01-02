SELECT symbol, report_date, item_name, item_value, finance_type, period_type
FROM '{url}'
WHERE symbol = '{ticker}' AND finance_type = '{finance_type}'
  AND (period_type = '{period_type}'
       OR ('{period_type}' = 'quarterly' AND finance_type <> 'balance_sheet' AND period_type = 'TTM'))
QUALIFY period_type <> 'TTM'
    OR report_date = MAX(report_date) FILTER (WHERE period_type = 'TTM') OVER ()
