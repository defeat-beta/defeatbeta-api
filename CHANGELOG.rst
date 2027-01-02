Change Log
===========

0.0.64
-------
- Switch US statements and dependent metrics to ``stock_statement_v2.parquet`` with general, bank, insurance and investment company templates. Layouts and labels refresh from the dataset. The original file remains frozen for 0.0.63 and earlier. Item names, signs and history can differ [`#224 <https://github.com/defeat-beta/defeatbeta-api/issues/224>`_]
- feat: route revenue breakdowns by listing in ``Ticker``, ``Tickers`` and MCP ``get_revenue_breakdown``. Add annual and semiannual queries alongside quarterly and trailing periods [`#220 <https://github.com/defeat-beta/defeatbeta-api/issues/220>`_]
- feat: support historical Hong Kong shares outstanding in ``Ticker.shares()`` and mixed-market ``Tickers.shares()``. Add MCP ``get_stock_shares_outstanding`` for both markets. HK records use total common shares at fiscal period end [`#221 <https://github.com/defeat-beta/defeatbeta-api/issues/221>`_]
- feat: support Hong Kong diluted period and trailing EPS in ``Ticker.ttm_eps()``, mixed-market ``Tickers.ttm_eps()`` and MCP ``get_stock_eps_and_ttm_eps``. Preserve missing trailing values and reporting currency [`#221 <https://github.com/defeat-beta/defeatbeta-api/issues/221>`_]
- feat: support Hong Kong results announcements and scheduled results in ``Ticker.calendar()`` and mixed-market ``Tickers.calendar()``. Add MCP ``get_stock_earning_calendar`` for both markets [`#219 <https://github.com/defeat-beta/defeatbeta-api/issues/219>`_]
- feat: support Hong Kong earnings calls in ``Ticker.earning_call_transcripts()``, mixed-market ``Tickers.earning_call_transcripts()`` and MCP. Preserve the reported fiscal year and index H1 and H2 under quarters 2 and 4 [`#214 <https://github.com/defeat-beta/defeatbeta-api/issues/214>`_]
- feat: support Hong Kong officer rosters in ``Ticker.officers()``, mixed-market ``Tickers.officers()`` and MCP ``get_stock_officers``. Preserve distinct roles and distinguish missing compensation from zero [`#217 <https://github.com/defeat-beta/defeatbeta-api/issues/217>`_]
- feat: support Hong Kong company profiles in ``Ticker.info()``, mixed-market ``Tickers.info()`` and MCP ``get_stock_profile``. Keep the reported company country and nullable employee counts [`#216 <https://github.com/defeat-beta/defeatbeta-api/issues/216>`_]
- feat: support Hong Kong news in ``Ticker.news()``, mixed-market ``Tickers.news()`` and MCP ``get_stock_news``. Symbols ending in ``.HK`` read article lists and bodies from ``data/HK/stock_news.parquet`` [`#213 <https://github.com/defeat-beta/defeatbeta-api/issues/213>`_]
- feat: route daily price queries for Hong Kong equities and ETFs with a ``.HK`` suffix to ``data/HK/stock_prices.parquet``, preserving leading zeros and the existing US behavior; support mixed US/HK ``Tickers.price()`` queries and MCP ``get_stock_price`` with the existing DataFrame schema and date filters [`#198 <https://github.com/defeat-beta/defeatbeta-api/issues/198>`_]
- feat: support Hong Kong split events in ``Ticker.splits()``. Symbols ending in ``.HK`` query ``data/HK/stock_split_events.parquet`` with the existing ``symbol``, ``report_date`` and ``split_factor`` columns [`#200 <https://github.com/defeat-beta/defeatbeta-api/issues/200>`_]
- feat: support Hong Kong dividend events in ``Ticker.dividends()`` and mixed-market ``Tickers.dividends()``. Hong Kong events use the exchange date and retain amounts in the instrument's quote currency [`#199 <https://github.com/defeat-beta/defeatbeta-api/issues/199>`_]
- test: cover Hong Kong price routing, concurrent mixed-market queries, US/HK cache and footer isolation, and MCP date filtering; add an opt-in live price check for ``0700.HK``, ``9988.HK``, ``1299.HK`` and ``2800.HK`` [`#198 <https://github.com/defeat-beta/defeatbeta-api/issues/198>`_]

0.0.63
-------
- perf: reduce GIL-held Python work for cached queries: skip reparsing datetime columns that are already converted, load the exchange rates of one industry calculation in a single query and convert pairs per currency, and build statement frames and the company currency map without per-row pandas operations; with a fully cached dataset this cuts single-thread and multi-thread runtime by about a quarter. Document process-based parallelism for large cached workloads [`#209 <https://github.com/defeat-beta/defeatbeta-api/issues/209>`_]
- perf: run at most as many cached dataset queries at once as the process has CPUs, detected from CPU affinity and container CPU quotas; extra threads wait without holding the GIL while their downloads continue, so cached workloads no longer slow down as threads are added [`#209 <https://github.com/defeat-beta/defeatbeta-api/issues/209>`_]
- perf: share one process-wide HTTP/2 connection pool across Tickers, dataset files and metadata requests, with a global connection budget, atomic stream reservations and local idle shrinkage; add ``configure_connection_pool()`` and ``get_connection_pool_status()`` [`#208 <https://github.com/defeat-beta/defeatbeta-api/issues/208>`_]
- perf: share dataset version checks, CDN resolutions, file sizes, Parquet footers and parsed row-group indexes across clients in one process with single-flight preparation and bounded memory; raise the default ``cache_fetch_workers`` from 3 to 16 [`#208 <https://github.com/defeat-beta/defeatbeta-api/issues/208>`_]
- fix: identify cached files by dataset version, file size and footer digest, retry a whole query once when the dataset changes during it, and keep serving queries with the current version when the dataset version check fails; a read no longer fails because a prefetch of the same range failed, whether that prefetch had just finished or was still in flight [`#208 <https://github.com/defeat-beta/defeatbeta-api/issues/208>`_]
- fix: use the latest historical share count for each day in industry valuations (``ASOF JOIN``), so ``industry_pb_ratio``, ``industry_ps_ratio`` and ``industry_ttm_pe`` no longer vary between runs; align paired industry values in one monthly pass [`#208 <https://github.com/defeat-beta/defeatbeta-api/issues/208>`_]
- fix: raise the "Unknown industry" ``ValueError`` from industry methods for tickers without a company profile instead of ``IndexError`` [`#210 <https://github.com/defeat-beta/defeatbeta-api/issues/210>`_]
- fix: return an empty frame with the usual columns from paired industry methods when no company in the industry reports the metric, such as gross margin, EBITDA margin and ROIC for banks, instead of raising ``ValueError: Neither `start` nor `end` can be NaT`` [`#210 <https://github.com/defeat-beta/defeatbeta-api/issues/210>`_]
- fix: raise a "Cannot calculate DCF" ``ValueError`` from ``dcf_data()`` and ``dcf()`` when a ticker has WACC data but no annual revenue, instead of ``IndexError`` [`#210 <https://github.com/defeat-beta/defeatbeta-api/issues/210>`_]
- breaking: business requests require HTTP/2 over HTTPS with no HTTP/1.1 fallback; ``httpx`` and ``httpcore`` are pinned to 0.28.1 and 1.0.9; ``http_proxy=""`` now forces direct connections for dataset metadata as well [`#208 <https://github.com/defeat-beta/defeatbeta-api/issues/208>`_]
- breaking: retain downloaded extents per dataset version without size-based eviction; ``cache_data_disk_limit_bytes`` is deprecated and ignored, ``resolve_cdn_for_uncached_reads`` is ignored, startup connection prewarm is removed, and ``download_data_performance()`` no longer reports connection-warmup counters [`#208 <https://github.com/defeat-beta/defeatbeta-api/issues/208>`_]
- test: add a manually dispatched all-tickers functional test that calls every query method for every US ticker on parallel runners and rechecks errors on the previous release [`#210 <https://github.com/defeat-beta/defeatbeta-api/issues/210>`_]
- test: replace the benchmarks with an end-to-end concurrency comparison against the previous release on one GitHub runner [`#208 <https://github.com/defeat-beta/defeatbeta-api/issues/208>`_]

0.0.62
-------
- perf: use a single variable-length extent cache, prepare each Parquet footer only when its file is queried, and reuse versioned footer bytes across symbols and process restarts; rebuild the in-memory row-group index from cached footer bytes after restart [`#205 <https://github.com/defeat-beta/defeatbeta-api/issues/205>`_]
- perf: use file-size and footer hints from the dataset spec, prefetch candidate column chunks for simple symbol scans, and avoid persistent size/index sidecar files [`#205 <https://github.com/defeat-beta/defeatbeta-api/issues/205>`_]
- perf: raise the default on-demand data-extent disk limit to 5 GiB, with least-recently-used eviction when the limit is exceeded [`#205 <https://github.com/defeat-beta/defeatbeta-api/issues/205>`_]
- fix: keep project DEBUG diagnostics visible without changing application-wide Python logging; restrict disk eviction to cache-owned data extents and preserve access order when clock ticks collide [`#205 <https://github.com/defeat-beta/defeatbeta-api/issues/205>`_]
- fix: redact signed CDN query parameters from HTTPX transport logs during dataset cache requests without changing unrelated application logging [`#205 <https://github.com/defeat-beta/defeatbeta-api/issues/205>`_]
- fix: store dataset blocks in a flat cache directory and remove stale cache-owned blocks and metadata when the remote dataset version changes; recheck versions in long-running clients [`#205 <https://github.com/defeat-beta/defeatbeta-api/issues/205>`_]
- perf: replace the community ``cache_httpfs`` dependency with DefeatBeta's demand-driven Parquet and JSON extent cache, keyed by pinned URL and dataset update time; retain uncached standard HTTP fallback and support direct or proxied connections [`#205 <https://github.com/defeat-beta/defeatbeta-api/issues/205>`_]
- breaking: replace ``cache_httpfs_*`` configuration keys with project-owned cache settings for directory, resource limits, version checks, footer preparation, column prefetch, and network fanout [`#205 <https://github.com/defeat-beta/defeatbeta-api/issues/205>`_]
- fix: defer network access until client initialization, respect explicit and environment proxies for dataset metadata, and replace runtime NLTK model downloads with an offline sentence splitter; include SQL and report resources in the wheel and install MCP dependencies through its own project [`#207 <https://github.com/defeat-beta/defeatbeta-api/issues/207>`_]
- feat: add market-aware ``CompanyMeta`` support for US and Hong Kong catalogs, returning ``cik`` for US companies and ``isin`` for HK companies while preserving missing financial currencies as ``None`` [`#197 <https://github.com/defeat-beta/defeatbeta-api/issues/197>`_]

0.0.61
-------
- breaking: load the US company catalog and parquet datasets from the market-specific ``data/US/`` directory; the legacy flat ``data/`` paths are no longer supported [`#202 <https://github.com/defeat-beta/defeatbeta-api/issues/202>`_]
- fix: bound the ``cache_httpfs`` file-handle cache to 64 entries by default so long-lived processes do not exhaust low per-process descriptor limits while retaining file-handle reuse [`#203 <https://github.com/defeat-beta/defeatbeta-api/issues/203>`_]

0.0.60
-------
- feat: support Windows platform — upgrade ``duckdb`` to 1.5.3 so the community ``cache_httpfs`` extension (v0.14.0, now with Windows support) is available as ``windows_amd64``; this also unpins duckdb from 1.4.3 since the O_DIRECT tail-block EINVAL regression is fixed upstream [`#130 <https://github.com/defeat-beta/defeatbeta-api/issues/130>`_]

0.0.59
-------
- fix: ``beta()`` failed to parse data ``update_time`` after the upstream source switched to ISO 8601 (e.g. ``2026-05-29T05:42:24Z``) — parse via ``datetime.fromisoformat`` with backward compatibility for the old ``%Y-%m-%d %H:%M:%S`` format; also harden the DCF test ``_approx`` helper with a hybrid absolute + relative tolerance for huge values [`#192 <https://github.com/defeat-beta/defeatbeta-api/issues/192>`_]

0.0.58
-------
- breaking: rewrite ``revenue_by_breakdown`` for the new quarterly/trailing breakdown schema — add ``quarterly_revenue_by_breakdown()`` and ``trailing_revenue_by_breakdown()``, update MCP ``get_revenue_breakdown`` output, and refresh finance examples [`#191 <https://github.com/defeat-beta/defeatbeta-api/issues/191>`_]

0.0.57
-------
- feat: add ``form_type`` field to ``revenue_by_breakdown()`` and fix ``period_type`` filtering in MCP — filter now correctly maps ``annual`` → ``10-K/10-K/A`` and ``quarterly`` → ``10-Q/10-Q/A`` via ``form_type`` [`#190 <https://github.com/defeat-beta/defeatbeta-api/issues/190>`_]

0.0.56
-------
- update __version__.py


0.0.55
-------
- feat: expose hierarchy depth in revenue_by_breakdown — add ``depth`` / ``parent_name`` columns and DFS pre-order row sorting via recursive CTE on ``member_hierarchy`` [`#189 <https://github.com/defeat-beta/defeatbeta-api/issues/189>`_]

0.0.54
-------
- fix: adapt to upstream parquet schema changes — news `related_symbols` → `symbol`, treasury yield `bc10_year` → `bc_10year`, beta date format `%Y-%m-%d` → `%Y-%m-%d %H:%M:%S` [`#188 <https://github.com/defeat-beta/defeatbeta-api/issues/188>`_]
- breaking: replace `revenue_by_segment/geography/product()` with unified `revenue_by_breakdown()` returning long-format DataFrame from restructured XBRL-nested parquet [`#188 <https://github.com/defeat-beta/defeatbeta-api/issues/188>`_]

0.0.53
-------
- refactor: Transcripts loads metadata and per-quarter paragraphs lazily — column-pruned list query and server-side filtered + UNNESTed detail query; ~478× smaller list payload on AAPL with public API unchanged [`#182 <https://github.com/defeat-beta/defeatbeta-api/issues/182>`_]
- refactor: News loads metadata and per-article paragraphs lazily — column-pruned list query and server-side uuid+ticker filtered detail query; ~11.5× smaller list payload on AAPL with public API unchanged [`#183 <https://github.com/defeat-beta/defeatbeta-api/issues/183>`_]

0.0.52
-------
- fix: bump requires-python to >=3.11 in pyproject.toml to match actual dependency floor (pandas>=3.0.1, numpy>=2.2.5) and unblock uv sync [`#180 <https://github.com/defeat-beta/defeatbeta-api/issues/180>`_]

0.0.51
-------
- refactor: DCF model overhaul — 3-stage growth, EPS CAGR, Treasury yield, dcf_data() API [`#179 <https://github.com/defeat-beta/defeatbeta-api/issues/179>`_]

0.0.50
-------
- fix: peg_ratio() align with industry standard — remove revenue-based PEG, return NaN for negative EPS or non-positive growth, preserve time series continuity [`#176 <https://github.com/defeat-beta/defeatbeta-api/issues/176>`_]
- fix: ttm_pe() returns NaN for negative EPS per Bloomberg/FactSet convention [`#177 <https://github.com/defeat-beta/defeatbeta-api/issues/177>`_]

0.0.49
-------
- Support Average Net Debt TTM [`#48 <https://github.com/defeat-beta/defeatbeta-api/issues/48>`_]
- Support Industry ROIC [`#64 <https://github.com/defeat-beta/defeatbeta-api/issues/64>`_]
- fix: incompatible datetime precision in merge_asof for all industry methods [`#173 <https://github.com/defeat-beta/defeatbeta-api/issues/173>`_]
- Support get_all_tickers() in CompanyMeta [`#174 <https://github.com/defeat-beta/defeatbeta-api/issues/174>`_]
- fix: dcf() raises clear ValueError when WACC data is unavailable (e.g. ETFs) [`#175 <https://github.com/defeat-beta/defeatbeta-api/issues/175>`_]

0.0.48
-------
- Support Enterprise Value [`#159 <https://github.com/defeat-beta/defeatbeta-api/issues/159>`_]
- Support Enterprise to Revenue (EV/Revenue) [`#161 <https://github.com/defeat-beta/defeatbeta-api/issues/161>`_]
- Support Enterprise to EBITDA (EV/EBITDA) [`#160 <https://github.com/defeat-beta/defeatbeta-api/issues/160>`_]
- Support Debt to Equity (D/E) Ratio [`#163 <https://github.com/defeat-beta/defeatbeta-api/issues/163>`_]
- Support Return on Capital Employed (ROCE) [`#155 <https://github.com/defeat-beta/defeatbeta-api/issues/155>`_]
- Add industry metrics to Tickers class and refactor to TTM + monthly baseline methodology [`#158 <https://github.com/defeat-beta/defeatbeta-api/issues/158>`_]

0.0.47
-------
- Slim down core dependencies: remove unused seaborn, move mcp/xlwings to defeatbeta-mcp [`#162 <https://github.com/defeat-beta/defeatbeta-api/issues/162>`_]

0.0.46
-------
- fix: peg_ratio() fails with MergeError on pandas 3.x due to inconsistent datetime resolution in merge keys [`#157 <https://github.com/defeat-beta/defeatbeta-api/issues/157>`_]

0.0.45
-------
- Support batch operations for multiple tickers via Tickers class [`#154 <https://github.com/defeat-beta/defeatbeta-api/issues/154>`_]
- [MCP] Statement tools: expose row hierarchy metadata (indent, is_section) for structured rendering [`#156 <https://github.com/defeat-beta/defeatbeta-api/issues/156>`_]

0.0.44
-------
- fix: Pin duckdb to 1.4.3 to avoid cache_httpfs O_DIRECT tail-block EINVAL regression in 1.4.4 [`#153 <https://github.com/defeat-beta/defeatbeta-api/issues/153>`_]

0.0.43
-------
- DuckDBClient crashes unrecoverably on corrupted cache_httpfs cache files [`#151 <https://github.com/defeat-beta/defeatbeta-api/issues/151>`_]

0.0.42
-------
- Optimize _validate_httpfs_cache(): Add cache refresh verification mechanism [`#150 <https://github.com/defeat-beta/defeatbeta-api/issues/150>`_]
- DuckDBClient crashes unrecoverably on corrupted cache_httpfs cache files [`#151 <https://github.com/defeat-beta/defeatbeta-api/issues/151>`_]

0.0.41
-------
- Remove revenue_forecast and earnings_forecast methods [`#149 <https://github.com/defeat-beta/defeatbeta-api/issues/149>`_]

0.0.40
-------
- Remove earnings method and stock_historical_eps references [`#148 <https://github.com/defeat-beta/defeatbeta-api/issues/148>`_]

0.0.39
-------
- Fix: CAGR #NUM! error for negative starting values and implement dynamic weight reallocation [`#145 <https://github.com/defeat-beta/defeatbeta-api/issues/145>`_]
- Refactor: Unified temporary directory structure [`#146 <https://github.com/defeat-beta/defeatbeta-api/issues/146>`_]
- Implement custom beta calculation with flexible time periods [`#147 <https://github.com/defeat-beta/defeatbeta-api/issues/147>`_]

0.0.38
-------
- [MCP] Support DCF tool [`#144 <https://github.com/defeat-beta/defeatbeta-api/issues/144>`_]

0.0.37
-------
- Support DCF Template in Notebook [`#143 <https://github.com/defeat-beta/defeatbeta-api/issues/143>`_]

0.0.36
-------
- Fix missing openpyxl dependency in version 0.0.35 [`#142 <https://github.com/defeat-beta/defeatbeta-api/issues/142>`_]

0.0.35
-------
- Httpfs cache not revalidated when remote spec.json updates during long-running process[`#139 <https://github.com/defeat-beta/defeatbeta-api/issues/139>`_]
- Support Discounted cash flow(DCF) [`#32 <https://github.com/defeat-beta/defeatbeta-api/issues/32>`_]

0.0.34
-------
- Optimize the perf of fetching stock news by symbol[`#138 <https://github.com/defeat-beta/defeatbeta-api/issues/138>`_]

0.0.33
-------
- Switch datasets to defeatbeta/yahoo-finance-data[`#136 <https://github.com/defeat-beta/defeatbeta-api/issues/136>`_]

0.0.32
-------
- Add CompanyMeta for centralized company metadata access[`#134 <https://github.com/defeat-beta/defeatbeta-api/issues/134>`_]

0.0.31
-------
- Support sec filings (10k, 10Q) feed data[`#34 <https://github.com/defeat-beta/defeatbeta-api/issues/34>`_]

0.0.30
-------
- Fix uninformative Transcripts object representation in interactive use[`#125 <https://github.com/defeat-beta/defeatbeta-api/issues/125>`_]
- Load financial_currency from HuggingFace remote with DuckDB caching[`#131 <https://github.com/defeat-beta/defeatbeta-api/issues/131>`_]
- Improve httpfs cache validation with post-clear verification[`#132 <https://github.com/defeat-beta/defeatbeta-api/issues/132>`_]

0.0.29
-------
- Update stock symbol & currency[`#122 <https://github.com/defeat-beta/defeatbeta-api/issues/122>`_]

0.0.28
-------
- Generate Quarterly Net Income YoY Growth Report[`#103 <https://github.com/defeat-beta/defeatbeta-api/issues/103>`_]
- Support Stock Quarterly / Annual EBITDA Growth[`#104 <https://github.com/defeat-beta/defeatbeta-api/issues/104>`_]
- Generate Quarterly EBITDA YoY Growth Report[`#105 <https://github.com/defeat-beta/defeatbeta-api/issues/105>`_]
- Initialize the MCP server architecture[`#112 <https://github.com/defeat-beta/defeatbeta-api/issues/112>`_]

0.0.27
-------
- Generate Reports in Jupyter Notebook[`#101 <https://github.com/defeat-beta/defeatbeta-api/issues/101>`_]

0.0.26
-------
- Improve the calculation method of industry PE to enhance accuracy[`#92 <https://github.com/defeat-beta/defeatbeta-api/issues/92>`_]
- Generate Profile & P/E report[`#93 <https://github.com/defeat-beta/defeatbeta-api/issues/93>`_]
- Support Industry Gross Margin[`#95 <https://github.com/defeat-beta/defeatbeta-api/issues/95>`_]
- Generate Profitability Report(Gross Margin\Net Margin)[`#94 <https://github.com/defeat-beta/defeatbeta-api/issues/94>`_]
- Generate Revenue Growth Report[`#97 <https://github.com/defeat-beta/defeatbeta-api/issues/97>`_]
- Generate Quarterly Diluted EPS YoY Growth Report[`#98 <https://github.com/defeat-beta/defeatbeta-api/issues/98>`_]
- Support Industry EBITDA Margin[`#99 <https://github.com/defeat-beta/defeatbeta-api/issues/99>`_]
- Generate Profitability Report(EBITDA Margin)[`#100 <https://github.com/defeat-beta/defeatbeta-api/issues/100>`_]

0.0.25
-------
- Support Industry P/S Ratio[`#60 <https://github.com/defeat-beta/defeatbeta-api/issues/60>`_]
- Support Industry P/B Ratio[`#61 <https://github.com/defeat-beta/defeatbeta-api/issues/61>`_]
- Support Industry ROE Ratio[`#62 <https://github.com/defeat-beta/defeatbeta-api/issues/62>`_]
- Support Industry ROA Ratio[`#63 <https://github.com/defeat-beta/defeatbeta-api/issues/63>`_]
- Support Industry Equity Multiplier[`#66 <https://github.com/defeat-beta/defeatbeta-api/issues/66>`_]
- Support Industry Net Income Margin[`#90 <https://github.com/defeat-beta/defeatbeta-api/issues/90>`_]
- Support Industry Assert Turnover Ratio[`#65 <https://github.com/defeat-beta/defeatbeta-api/issues/65>`_]

0.0.24
-------
- Refactor ticker.py: Decouple SQL logic from code[`#82 <https://github.com/defeat-beta/defeatbeta-api/issues/82>`_]
- Refine the return of LLM[`#83 <https://github.com/defeat-beta/defeatbeta-api/issues/83>`_]
- Support Industry PE[`#67 <https://github.com/defeat-beta/defeatbeta-api/issues/67>`_]
- IO Error: SSL connection failed error for HTTP HEAD to xxxx[`#87 <https://github.com/defeat-beta/defeatbeta-api/issues/87>`_]
- Optimize the perf of Industry PE[`#88 <https://github.com/defeat-beta/defeatbeta-api/issues/88>`_]

0.0.23
-------
- Opt forecast prompt to improve LLMs' response reliability[`#81 <https://github.com/defeat-beta/defeatbeta-api/issues/81>`_]

0.0.22
-------
- Fix missing nltk package[`#80 <https://github.com/defeat-beta/defeatbeta-api/issues/80>`_]

0.0.21
-------
- Improve LLMs' response stability[`#77 <https://github.com/defeat-beta/defeatbeta-api/issues/77>`_]

0.0.20
-------
- Refactor function call tools template[`#73 <https://github.com/defeat-beta/defeatbeta-api/issues/73>`_]
- Analyze earnings call transcripts for key metric changes and their drivers[`#74 <https://github.com/defeat-beta/defeatbeta-api/issues/74>`_]
- Analyze earnings call transcripts for key metric mentioned as a projection[`#76 <https://github.com/defeat-beta/defeatbeta-api/issues/76>`_]

0.0.19
-------
- Support S&P 500 Historical Annual Returns[`#68 <https://github.com/defeat-beta/defeatbeta-api/issues/68>`_]
- Support S&P 500 Year CAGR Returns[`#69 <https://github.com/defeat-beta/defeatbeta-api/issues/69>`_]
- Support S&P 500 Year CAGR Returns Rolling[`#70 <https://github.com/defeat-beta/defeatbeta-api/issues/70>`_]
- Support Daily Treasury Yield[`#71 <https://github.com/defeat-beta/defeatbeta-api/issues/71>`_]
- Support WACC[`#35 <https://github.com/defeat-beta/defeatbeta-api/issues/35>`_]

0.0.18
-------
- Support ROE %[`#8 <https://github.com/defeat-beta/defeatbeta-api/issues/8>`_]
- Support ROA %[`#51 <https://github.com/defeat-beta/defeatbeta-api/issues/51>`_]
- Support ROIC %[`#9 <https://github.com/defeat-beta/defeatbeta-api/issues/9>`_]
- Support Equity Multiplier[`#55 <https://github.com/defeat-beta/defeatbeta-api/issues/55>`_]
- Support Asset Turnover[`#57 <https://github.com/defeat-beta/defeatbeta-api/issues/57>`_]

0.0.17
-------
- AI-Powered Earnings Call Transcripts - Optimize summarize_key_financial_data_with_ai func's prompt for improvement in accuracy[`#50 <https://github.com/defeat-beta/defeatbeta-api/issues/50>`_]

0.0.16
-------
- AI-Powered Earnings Call Transcripts - Optimize default llm's temperature[`#49 <https://github.com/defeat-beta/defeatbeta-api/issues/49>`_]

0.0.15
-------
- AI-Powered Earnings Call Transcripts - Optimize summarize_key_financial_data_with_ai func[`#47 <https://github.com/defeat-beta/defeatbeta-api/issues/47>`_]

0.0.14
-------
- Support TTM Revenue and TTM Net Income[`#46 <https://github.com/defeat-beta/defeatbeta-api/issues/46>`_]
- AI-Powered Earnings Call Transcripts - Report Summarization[`#45 <https://github.com/defeat-beta/defeatbeta-api/issues/45>`_]

0.0.13
-------
- Support Historical PEG Ratio(PE / Growth)[`#7 <https://github.com/defeat-beta/defeatbeta-api/issues/7>`_]
- Fix YoY calculation for discontinuous quarters[`#40 <https://github.com/defeat-beta/defeatbeta-api/issues/40>`_]

0.0.12
-------
- Daily TTM PE Ratio (vs. Quarterly Report Date)[`#37 <https://github.com/defeat-beta/defeatbeta-api/issues/37>`_]
- Support Historical Market Cap[`#38 <https://github.com/defeat-beta/defeatbeta-api/issues/38>`_]
- Support Historical P/S % (Market Cap / TTM Revenue)[`#10 <https://github.com/defeat-beta/defeatbeta-api/issues/10>`_]
- Support Historical P/B % (Mark Cap / Book Value of Equity)[`#11 <https://github.com/defeat-beta/defeatbeta-api/issues/11>`_]

0.0.11
-------
- Support Quarterly/Annual Revenue YoY Growth[`#14 <https://github.com/defeat-beta/defeatbeta-api/issues/14>`_]
- Support Quarterly/Annual Operating Income YoY Growth[`#15 <https://github.com/defeat-beta/defeatbeta-api/issues/15>`_]
- Support Quarterly/Annual Net Income YoY Growth[`#16 <https://github.com/defeat-beta/defeatbeta-api/issues/16>`_]
- Support Quarterly/Annual FCF YoY Growth[`#29 <https://github.com/defeat-beta/defeatbeta-api/issues/29>`_]
- Support Quarterly EPS YoY Growth[`#12 <https://github.com/defeat-beta/defeatbeta-api/issues/12>`_]
- Support TTM EPS YoY Growth[`#13 <https://github.com/defeat-beta/defeatbeta-api/issues/13>`_]

0.0.10
-------
- Support Annual Gross Margin %[`#27 <https://github.com/defeat-beta/defeatbeta-api/issues/27>`_]
- Support Revenue by product[`#28 <https://github.com/defeat-beta/defeatbeta-api/issues/28>`_]
- Support Quarterly/Annual Operating Margin %[`#18 <https://github.com/defeat-beta/defeatbeta-api/issues/18>`_]
- Support Quarterly/Annual Net Margin %[`#20 <https://github.com/defeat-beta/defeatbeta-api/issues/20>`_]
- Support Quarterly/Annual EBITDA Margin %[`#19 <https://github.com/defeat-beta/defeatbeta-api/issues/19>`_]
- Support Quarterly/Annual FCF Margin %[`#21 <https://github.com/defeat-beta/defeatbeta-api/issues/21>`_]

0.0.9
-------
- Support Revenue by segment[`#26 <https://github.com/defeat-beta/defeatbeta-api/issues/26>`_]

0.0.8
-------
- Support Yahoo News Data for Stock[`#24 <https://github.com/defeat-beta/defeatbeta-api/issues/24>`_]

0.0.7
-------
- Support Quarterly Gross Margin %[`#17 <https://github.com/defeat-beta/defeatbeta-api/issues/17>`_]
- Refactor the display templates of income statement, balance sheet, and cash flow statement to accommodate presentation formats for different industries (general industries, banking, insurance).[`#22 <https://github.com/defeat-beta/defeatbeta-api/issues/22>`_, `#23 <https://github.com/defeat-beta/defeatbeta-api/issues/23>`_]
- Support Earnings Call Transcripts Data[`#25 <https://github.com/defeat-beta/defeatbeta-api/issues/25>`_]

0.0.6
-------
- Support Multi-Thread Mode

0.0.5
-------
- Support Historical TTM PE
- Fix Bugs

0.0.4
-------
- Initial release (alpha)
