SELECT report_date,
       COALESCE(
           MAX(item_value) FILTER (item_name = 'cash_cash_equivalents_and_short_term_investments'),
           MAX(item_value) FILTER (item_name = 'cash_and_cash_equivalents')
           + MAX(item_value) FILTER (item_name = 'short_term_investments')
       ) AS cash
FROM '{url}'
WHERE symbol = '{ticker}' AND finance_type = 'balance_sheet' AND period_type = 'quarterly'
GROUP BY report_date
ORDER BY report_date DESC
LIMIT 1
