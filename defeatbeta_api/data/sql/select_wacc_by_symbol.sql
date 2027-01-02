WITH wacc_table AS (
    SELECT
        symbol,
        report_date,
        MAX(CASE WHEN item_name = 'total_debt' THEN item_value END) AS total_debt,
        -COALESCE(MAX(item_value) FILTER (item_name = 'interest_expense_net_of_capitalized_interest'),
                  MAX(item_value) FILTER (item_name = 'interest_expense_cost_of_revenue')) AS interest_expense,
        MAX(CASE WHEN item_name = 'pretax_income' THEN item_value END) AS pretax_income,
        -MAX(CASE WHEN item_name = 'provision_for_income_tax' THEN item_value END) AS tax_provision,
        MAX(CASE WHEN item_name = 'tax_rate_calculated' THEN item_value END) AS tax_rate_for_calcs
    FROM
        '{url}'
    WHERE
        symbol = '{ticker}'
        AND report_date != 'TTM'
        AND period_type = 'quarterly'
        AND finance_type in ('income_statement', 'balance_sheet')
    GROUP BY symbol, report_date
),

base_data AS (
    SELECT
        symbol,
        report_date,
        total_debt,
        interest_expense,
        pretax_income,
        tax_provision,
        tax_rate_for_calcs,
        YEAR(report_date::DATE) AS report_year,
        QUARTER(report_date::DATE) AS report_quarter,
        YEAR(report_date::DATE) * 4 + QUARTER(report_date::DATE) AS continuous_id
    FROM
        wacc_table
    WHERE
        total_debt IS NOT NULL AND interest_expense IS NOT NULL AND pretax_income IS NOT NULL AND tax_provision IS NOT NULL AND tax_rate_for_calcs IS NOT NULL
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
)

-- Keep the latest report even when all WACC inputs are absent. It marks
-- the boundary beyond which a historical quarter must not be carried.
SELECT *
FROM wacc_table
WHERE report_date IN (SELECT report_date FROM base_data_window)
   OR report_date = (SELECT MAX(report_date) FROM wacc_table)
ORDER BY report_date
