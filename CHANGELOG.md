# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project aims to follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.2.0] - 2026-12-04

### Added

- Backward-compatible taxpayer and NACE dimensions with canonical latest Armenian names, explicit enrichment status and a normalized many-to-many taxpayer–industry relationship.
- Resumable Karg enrichment for all 3,169 distinct TINs ever present in the first-1000 rankings: English and Russian company names, primary and additional NACE codes where published, trilingual NACE labels, source URLs, page hashes and per-language fetch errors.
- `dim_taxpayer`, `dim_nace`, `karg_company`, `taxpayer_industry`, `v_taxpayer` and `v_taxpayer_industry`, plus additive EN/RU company-name and NACE fields in existing analytical views.
- Coverage checks for taxpayer completeness, Karg fetch failures, EN/RU names, NACE labels and referential integrity. The remaining 42,377 non-major taxpayers are explicitly marked `deferred` for a later full-registry run.
- `make enrich-karg` and `make enrich-karg-pilot` commands, integrated into `make all`, with request throttling, adaptive HTTP 429 backoff and atomic progress checkpoints.

## [0.1.0] - 2026-12-04

### Added

- Reproducible collector for the Armenia State Revenue Committee taxpayer-information section, including Armenian, English and Russian website snapshots, embedded `window.menus` discovery, versioned source manifests, download validation and SHA-256 provenance.
- Collection of all 101 linked workbooks: 48 current and 53 archived files, covering 2018–2026 in 98 XLSX and 3 legacy XLS documents.
- Streaming XLSX and legacy XLS readers plus family-specific parsers for major-taxpayer rankings, annual membership lists, serviced-taxpayer registers, mining exports, mining payments and duties, inspections and electronic-reporting statistics.
- DuckDB database with 258 worksheets and a lossless copy of all 1,074,670 source cells, alongside 151,931 taxpayer list rows, 43,000 major-taxpayer rows, 363,336 major payment observations and normalized mining, inspection and summary tables.
- Analytical views for long and wide major-taxpayer payments, complete preferred workbook editions, trilingual taxpayer lists, mining data, inspections, summary observations and source inventories.
- Armenian–English–Russian translation memory with explicit method and review metadata, curated terminology overrides, structured document titles and notes, deterministic address translation, online translation fallback and an optional local NLLB-600M translator.
- SQL quality checks for file/sheet completeness, source-cell accounting, rank sequences, TIN formats, preferred-edition isolation, payment lineage, unmapped numeric cells, translation fields and export-country normalization.
- Atomic DuckDB builds and reproducible `make install`, `make all`, `make build`, `make translate`, `make translate-local`, `make docs`, `make qc` and `make lint` workflows.
- English, Armenian and Russian guides, generated trilingual inventories of all source files and a complete DuckDB data dictionary.
- Versioned raw source documents and the DuckDB database (using Git LFS), plus a GitHub release with the ZStandard-compressed database, a ZIP of all raw sources and verified SHA-256 checksums.
