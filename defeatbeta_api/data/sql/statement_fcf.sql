-- Calculated capex is a positive use of cash. Reported capex is a signed flow.
COALESCE(
    MAX(item_value) FILTER (item_name = 'cash_flow_from_operating_activities_indirect'),
    MAX(item_value) FILTER (item_name = 'cash_flow_from_used_in_operating_activities_direct')
) - COALESCE(
    MAX(item_value) FILTER (item_name = 'capital_expenditure_calculated'),
    -MAX(item_value) FILTER (item_name = 'capital_expenditure_reported')
)
