-- Morningstar invested capital: equity plus borrowings, excluding minority
-- interests, preferred shares and the current portion of lease obligations.
SELECT symbol, report_date,
       MAX(item_value) FILTER (item_name = 'ebit') AS ebit,
       MAX(item_value) FILTER (item_name = 'tax_rate_calculated') AS tax_rate_for_calcs,
       MAX(item_value) FILTER (item_name = 'total_equity')
       + COALESCE(MAX(item_value) FILTER (item_name = 'current_debt_and_capital_lease_obligation'), 0)
       + COALESCE(MAX(item_value) FILTER (item_name = 'long_term_debt'), 0)
       + COALESCE(MAX(item_value) FILTER (item_name = 'debt'), 0)
       - COALESCE(MAX(item_value) FILTER (item_name = 'non_controlling_minority_interests_balance_sheet'), 0)
       - COALESCE(MAX(item_value) FILTER (item_name = 'preferred_stock'), 0)
       - COALESCE(MAX(item_value) FILTER (item_name = 'capital_lease_obligations_current'), 0)
       AS invested_capital
FROM '{url}'
WHERE symbol IN ({symbols}) AND period_type = 'quarterly'
  AND item_name IN ('ebit', 'tax_rate_calculated', 'total_equity',
                    'current_debt_and_capital_lease_obligation', 'long_term_debt', 'debt',
                    'non_controlling_minority_interests_balance_sheet', 'preferred_stock',
                    'capital_lease_obligations_current')
GROUP BY symbol, report_date
