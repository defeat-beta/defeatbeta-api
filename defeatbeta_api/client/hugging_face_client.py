import hashlib
import json
import logging
from typing import Dict, Any
from urllib.parse import urljoin, urlsplit

import requests
import time
from copy import deepcopy

from defeatbeta_api.client.hf_session import MetadataSession
from defeatbeta_api.client.shared_resources import DATASET_SPECS, SharedCache, network_identity

from defeatbeta_api.utils.const import (
    stock_dividend_events, stock_earning_calendar, stock_earning_call_transcripts, stock_news, stock_officers,
    stock_prices, stock_profile, stock_revenue_breakdown, stock_shares_outstanding, stock_split_events, stock_tailing_eps, tables,
)

HK_TABLES = frozenset({
    stock_dividend_events, stock_earning_calendar, stock_earning_call_transcripts, stock_news, stock_officers,
    stock_prices, stock_profile, stock_revenue_breakdown, stock_shares_outstanding, stock_split_events, stock_tailing_eps,
})


def _validate_templates(bundle):
    if not isinstance(bundle, dict) or bundle.get("schema_version") != 1:
        raise ValueError("Unsupported statement template schema")
    layouts, labels = bundle["templates"], bundle["labels"]
    if (not isinstance(layouts, dict) or not set("NBIV") <= layouts.keys()
            or bundle["default"] not in layouts or not isinstance(labels, dict)):
        raise ValueError("Incomplete statement templates")

    def validate_rows(rows, depth=0):
        if not isinstance(rows, list) or depth > 32:
            raise ValueError("Invalid statement hierarchy")
        for row in rows:
            if (not isinstance(row, dict) or not isinstance(row.get("display", True), bool)
                    or not all(isinstance(row[k], str) and row[k] for k in ("key", "title"))):
                raise ValueError("Invalid statement row")
            label = labels[row.get("label_key", row["title"])]
            if not isinstance(label, str) or not label.strip():
                raise ValueError("Invalid statement label")
            if "children" in row:
                validate_rows(row["children"], depth + 1)

    for layout in layouts.values():
        for kind in ("balance_sheet", "income_statement", "cash_flow"):
            if not layout[kind]:
                raise ValueError("Empty statement template")
            validate_rows(layout[kind])


class HuggingFaceClient:
    def __init__(self, max_retries: int = 3, timeout: int = 30, http_proxy: str = None):
        self.base_url = "https://huggingface.co/datasets/defeatbeta/yahoo-finance-data"
        self.timeout = timeout
        self.http_proxy = http_proxy
        self.session = MetadataSession(max_retries)
        self.dataset_spec: Dict[str, Any] = {}

        self._template_cache = SharedCache(max_entries=2)
        self._last_templates = {}

    def _make_request(self, url: str, *, raw=False):
        try:
            proxy_options = (
                {"proxies": {"http": self.http_proxy, "https": self.http_proxy}}
                if self.http_proxy is not None else {}
            )
            response = self.session.get(
                url,
                timeout=self.timeout,
                headers={"User-Agent": "HuggingFaceClient/1.0"},
                verify=True,
                **proxy_options,
            )
            response.raise_for_status()
            return response.content if raw else response.json()
        except requests.exceptions.JSONDecodeError as e:
            raise RuntimeError(f"Invalid JSON response from {url}: {e}")
        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"Request to {url} failed: {e}")

    def statement_templates(self, market):
        """Use the manifest already fetched for the statement query."""
        if market not in {"US", "HK"}:
            raise ValueError(f"Unsupported statement market: {market!r}")
        name = f"{market}/stock_statement_templates_v2.json"
        hashes = self.dataset_spec.get("hashes")
        digest = hashes.get(name) if isinstance(hashes, dict) else None
        if not isinstance(digest, str) or len(digest) != 64:
            return self._last_templates.get(market)

        def download():
            raw = self._make_request(f"{self.base_url}/resolve/main/data/{name}", raw=True)
            if hashlib.sha256(raw).hexdigest() != digest:
                raise ValueError("Statement template hash mismatch")
            bundle = json.loads(raw)
            _validate_templates(bundle)
            return bundle

        try:
            bundle = self._template_cache.get_or_build((market, digest), download)
        except (RuntimeError, ValueError, KeyError, TypeError, RecursionError) as exc:
            logging.getLogger(__name__).warning("Using fallback statement templates: %s", exc)
            return self._last_templates.get(market)
        self._last_templates[market] = bundle
        return bundle

    def get_data_update_time(self) -> str:
        url = f"{self.base_url}/resolve/main/spec.json"
        data = self._make_request(url)
        if "update_time" not in data:
            raise ValueError("Missing 'update_time' field in spec.json")
        self.dataset_spec = data
        return data["update_time"]

    def get_shared_data_update_time(self, max_age=300):
        """Coalesce version checks without changing the public fresh-read method."""
        url = f"{self.base_url}/resolve/main/spec.json"
        key = (url, network_identity(url, self.http_proxy))

        def build():
            version = self.get_data_update_time()
            data = dict(self.dataset_spec)
            data["update_time"] = version
            return data, time.monotonic()

        data, _ = DATASET_SPECS.get_or_build(
            key, build, valid=lambda item: time.monotonic() - item[1] < max_age,
            weight=lambda item: len(repr(item[0]).encode()))
        self.dataset_spec = deepcopy(data)
        return data["update_time"]

    def resolve_cdn_url(self, resolve_url: str, proxies=None, timeout: int = 20) -> str:
        """Resolve a pinned HF URL to its signed CDN URL with one HEAD."""
        return self.resolve_cdn_info(resolve_url, proxies, timeout)[0]

    def resolve_cdn_info(self, resolve_url: str, proxies=None, timeout: int = 20):
        """Resolve dataset objects, including Hugging Face's relative JSON redirects."""
        current_url = resolve_url
        for _ in range(5):
            try:
                response = self.session.head(
                    current_url, timeout=timeout, allow_redirects=False,
                    headers={"User-Agent": "HuggingFaceClient/1.0"},
                    **({"proxies": proxies} if proxies is not None else {}),
                )
            except Exception as e:
                raise RuntimeError(f"Resolve HEAD to {resolve_url} failed: {e}") from e
            if response.status_code == 200:
                size_header = response.headers.get("Content-Length")
                try:
                    size = int(size_header) if size_header is not None else None
                except ValueError:
                    size = None
                return current_url, size if size is not None and size > 0 else None
            if response.status_code not in (301, 302, 303, 307, 308):
                raise RuntimeError(
                    f"Resolve HEAD to {resolve_url} returned unexpected status "
                    f"{response.status_code}"
                )
            location = response.headers.get("Location")
            if not location:
                raise RuntimeError(f"Redirect without Location header for {resolve_url}")
            target = urljoin(current_url, location)
            parts = urlsplit(target)
            if parts.scheme != "https" or not parts.hostname or parts.username or parts.password:
                raise RuntimeError(f"Unsafe redirect Location for {resolve_url}")
            if parts.hostname == "huggingface.co":
                current_url = target
                continue
            linked_size = response.headers.get("X-Linked-Size")
            try:
                size = int(linked_size) if linked_size is not None else None
            except ValueError:
                size = None
            return target, size if size is not None and size > 0 else None
        raise RuntimeError(f"Too many redirects for {resolve_url}")

    def get_url_path(self, table: str, market: str = "US") -> str:
        """Return a published table URL, defaulting to the existing US dataset."""
        if table not in tables:
            raise ValueError(
                f"Invalid table '{table}'. Valid options are: {', '.join(tables)}"
            )
        normalized_market = market.upper() if isinstance(market, str) else ""
        if normalized_market not in {"US", "HK"}:
            raise ValueError(
                f"Unsupported market: {market!r}. Supported markets: HK, US"
            )
        if normalized_market == "HK" and table not in HK_TABLES:
            raise ValueError(
                f"Unsupported HK table: {table!r}. Supported tables: {', '.join(sorted(HK_TABLES))}."
            )
        return f"{self.base_url}/resolve/main/data/{normalized_market}/{table}.parquet"


def get_symbol_url_path(client: HuggingFaceClient, table: str, symbol: str) -> str:
    """Route symbol queries to HK only for tables published in that market."""
    if table in HK_TABLES and symbol.upper().endswith(".HK"):
        return client.get_url_path(table, market="HK")
    return client.get_url_path(table)
