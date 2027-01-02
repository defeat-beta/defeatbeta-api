SELECT symbol, report_date, {numerator_item}, total_revenue,
       ROUND({numerator_item} / NULLIF(total_revenue, 0), 4) AS {margin_column}
FROM (
    SELECT symbol, report_date,
           {metric_expression} AS {numerator_item},
           MAX(item_value) FILTER (item_name = 'total_revenue') AS total_revenue
    FROM '{url}'
    WHERE symbol = '{ticker}' AND period_type = '{period_type}'
    GROUP BY symbol, report_date
) t
ORDER BY report_date ASC
