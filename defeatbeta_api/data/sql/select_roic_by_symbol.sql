WITH roic_table AS (
{roic_inputs}
),

base_data AS (
  SELECT
      symbol,
      report_date,
      ebit,
      tax_rate_for_calcs,
      ebit * (1 - tax_rate_for_calcs) as nopat,
      invested_capital,
      YEAR(report_date::DATE) AS report_year,
      QUARTER(report_date::DATE) AS report_quarter,
      YEAR(report_date::DATE) * 4 + QUARTER(report_date::DATE) AS continuous_id
  FROM
      roic_table
  WHERE
      ebit IS NOT NULL AND tax_rate_for_calcs IS NOT NULL AND invested_capital IS NOT NULL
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

invested_capital_with_lag AS (
  SELECT
      symbol,
      report_date,
      ebit,
      tax_rate_for_calcs,
      nopat,
      invested_capital as ending_invested_capital,
      LAG(invested_capital, 1) OVER (PARTITION BY symbol ORDER BY report_date) AS beginning_invested_capital
  FROM base_data_window
),

invested_capital_avg AS (
  SELECT
      symbol,
      report_date,
      ebit,
      tax_rate_for_calcs,
      nopat,
      ending_invested_capital,
      beginning_invested_capital,
      (beginning_invested_capital + ending_invested_capital) / 2.0 AS avg_invested_capital
  FROM invested_capital_with_lag
  WHERE beginning_invested_capital IS NOT NULL
)


SELECT
    symbol,
    report_date,
    ebit,
    tax_rate_for_calcs,
    nopat,
    beginning_invested_capital,
    ending_invested_capital,
    avg_invested_capital,
    ROUND(
        CASE
            WHEN nopat < 0 OR avg_invested_capital < 0 THEN
                -ABS(nopat / NULLIF(avg_invested_capital, 0))
            ELSE
                nopat / NULLIF(avg_invested_capital, 0)
        END
    , 4) AS roic
FROM invested_capital_avg
ORDER BY report_date;