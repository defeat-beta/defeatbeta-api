import pandas as pd

from .util import create_ticker


def get_stock_profile(symbol: str):
    """
        Retrieve the basic company profile information for a given stock symbol.

        Args:
            symbol (str): US or Hong Kong ticker, e.g., "TSLA" or "0700.HK". Keep leading zeros.

        Returns:
            dict: A dictionary containing the company's basic profile information. Common keys include:
                - symbol: Stock ticker symbol
                - address: Company headquarters address
                - city: City where the company is headquartered
                - country: Company country as reported by Yahoo, independent of listing exchange
                - phone: Company phone number
                - zip: Postal/ZIP code
                - industry: Industry classification
                - sector: Sector classification
                - long_business_summary: Detailed business description/summary
                - full_time_employees: Number of full-time employees, or null if unavailable
                - web_site: Official company website URL
                - report_date: Date of the data report or last update

        Example (for TSLA):
            {
                'symbol': 'TSLA',
                'address': '1 Tesla Road',
                'city': 'Austin',
                'country': 'United States',
                'phone': '512 516 8177',
                'zip': '78725',
                'industry': 'Auto Manufacturers',
                'sector': 'Consumer Cyclical',
                'long_business_summary': 'Tesla, Inc. designs, develops, manufactures, l...',
                'full_time_employees': 125665,
                'web_site': 'https://www.tesla.com',
                'report_date': '2025-04-12'
            }

        Notes:
            - The underlying data is returned as a single-row pandas DataFrame from the ticker details.
            - The function converts the first row to a dictionary for easier handling.
            - If no data is available (empty DataFrame), an empty dictionary is returned.
    """
    symbol = symbol.upper()
    ticker = create_ticker(symbol)
    df = ticker.info()
    if df.empty:
        return {}
    return {key: None if pd.isna(value) else value for key, value in df.iloc[0].to_dict().items()}
