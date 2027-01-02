WITH roce_table AS (
    SELECT
        symbol,
        report_date,
        MAX(CASE WHEN item_name = 'ebit' THEN item_value END) AS ebit,
        MAX(CASE WHEN item_name = 'total_assets' THEN item_value END) AS total_assets,
        MAX(CASE WHEN item_name = 'total_current_liabilities' THEN item_value END) AS current_liabilities
    FROM
        '{url}'
    WHERE
        symbol = '{ticker}'
        AND item_name IN ('ebit', 'total_assets', 'total_current_liabilities')
        AND report_date != 'TTM'
        AND period_type = 'quarterly'
        AND finance_type IN ('income_statement', 'balance_sheet')
    GROUP BY symbol, report_date
),

base_data AS (
    SELECT
        symbol,
        report_date,
        ebit,
        total_assets - current_liabilities AS capital_employed,
        YEAR(report_date::DATE) * 4 + QUARTER(report_date::DATE) AS continuous_id
    FROM
        roce_table
    WHERE
        ebit IS NOT NULL AND total_assets IS NOT NULL AND current_liabilities IS NOT NULL
),

-- Keep only the most recent continuous run. A duplicate quarter and a
-- missing quarter must not cancel each other out in a row-number offset.
quarter_steps AS (
    SELECT *, LEAD(continuous_id) OVER (ORDER BY report_date) - continuous_id AS step
    FROM base_data
),
base_data_window AS (
    SELECT *
    FROM quarter_steps
    QUALIFY COUNT(*) FILTER (WHERE step <> 1) OVER (
        ORDER BY report_date DESC ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) = 0
),

capital_employed_with_lag AS (
    SELECT
        symbol,
        report_date,
        ebit,
        capital_employed AS ending_capital_employed,
        LAG(capital_employed, 1) OVER (PARTITION BY symbol ORDER BY report_date) AS beginning_capital_employed
    FROM base_data_window
),

capital_employed_avg AS (
    SELECT
        symbol,
        report_date,
        ebit,
        ending_capital_employed,
        beginning_capital_employed,
        (beginning_capital_employed + ending_capital_employed) / 2.0 AS avg_capital_employed
    FROM capital_employed_with_lag
    WHERE beginning_capital_employed IS NOT NULL
)

SELECT
    symbol,
    report_date,
    ebit,
    beginning_capital_employed,
    ending_capital_employed,
    avg_capital_employed,
    ROUND(
        CASE
            WHEN ebit < 0 OR avg_capital_employed < 0 THEN
                -ABS(ebit / NULLIF(avg_capital_employed, 0))
            ELSE
                ebit / NULLIF(avg_capital_employed, 0)
        END
    , 4) AS roce
FROM capital_employed_avg
ORDER BY report_date;
