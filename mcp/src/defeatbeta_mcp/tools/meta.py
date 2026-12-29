from defeatbeta_api import HuggingFaceClient
from .util import get_http_proxy


def get_latest_data_update_date():
    """
        Get the latest content update across all files in the Defeat Beta dataset.

        Use this timestamp as a reference for relative date queries. Individual
        markets and symbols can have different coverage. To find the last
        available trading day for a symbol, check get_stock_price without an end date.

        Returns:
            A dictionary with latest_data_date from spec.json and a coverage note.
    """
    client = HuggingFaceClient(http_proxy=get_http_proxy())
    data_update_time = client.get_data_update_time()
    return {
        "latest_data_date": data_update_time,
        "note": "This update covers the dataset as a whole. For a symbol's latest "
                "available trading day, check date_range from get_stock_price "
                "without an end date."
    }
