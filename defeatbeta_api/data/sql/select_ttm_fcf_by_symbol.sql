WITH flows AS (
    SELECT symbol, report_date, period_type, {metric_expression} AS item_value
    FROM '{ttm_fcf_url}'
    WHERE symbol = '{ticker}' AND period_type IN ('quarterly', 'TTM') AND finance_type = 'cash_flow'
    GROUP BY symbol, report_date, period_type
    HAVING item_value IS NOT NULL
),
quarterly_data AS (
    SELECT symbol, report_date, item_value,
           YEAR(report_date::DATE) * 4 + QUARTER(report_date::DATE) AS continuous_id
    FROM flows
    WHERE period_type = 'quarterly'
),
sliding_window AS (
    SELECT
    report_date,
    ttm_free_cash_flow,
    TO_JSON(MAP(window_report_dates, window_item_values)) AS report_date_2_fcf
    FROM (
        SELECT
            symbol,
            report_date,
            item_value,
            SUM(item_value) OVER (
                PARTITION BY symbol
                ORDER BY CAST(report_date AS DATE)
                ROWS BETWEEN 3 PRECEDING AND CURRENT ROW
            ) AS ttm_free_cash_flow,
            COUNT(DISTINCT continuous_id) OVER (
                PARTITION BY symbol
                ORDER BY CAST(report_date AS DATE)
                ROWS BETWEEN 3 PRECEDING AND CURRENT ROW
            ) AS quarter_count,
            -- Ensure the 4 quarters in the window are truly consecutive:
            -- max continuous_id - min continuous_id must equal 3
            MAX(continuous_id) OVER (
                PARTITION BY symbol
                ORDER BY CAST(report_date AS DATE)
                ROWS BETWEEN 3 PRECEDING AND CURRENT ROW
            ) - MIN(continuous_id) OVER (
                PARTITION BY symbol
                ORDER BY CAST(report_date AS DATE)
                ROWS BETWEEN 3 PRECEDING AND CURRENT ROW
            ) AS id_range,
            ARRAY_AGG(report_date) OVER (
                PARTITION BY symbol
                ORDER BY CAST(report_date AS DATE)
                ROWS BETWEEN 3 PRECEDING AND CURRENT ROW
            ) AS window_report_dates,
            ARRAY_AGG(item_value) OVER (
                PARTITION BY symbol
                ORDER BY CAST(report_date AS DATE)
                ROWS BETWEEN 3 PRECEDING AND CURRENT ROW
            ) AS window_item_values
        FROM quarterly_data
    ) t
    WHERE quarter_count = 4 AND id_range = 3
)
SELECT
    * from sliding_window

UNION ALL
-- Native TTM has no quarterly breakdown. Never mix components across periods.
SELECT report_date, item_value, NULL AS report_date_2_fcf
FROM flows ANTI JOIN sliding_window USING (report_date)
WHERE period_type = 'TTM'
ORDER BY report_date
