# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project aims to follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- `display_en` and `display_ru` in `reference_taxpayer_name` and `v_taxpayer`, `taxpayer_display_en` and `taxpayer_display_ru` at the end of `v_major_taxpayer` and `v_major_taxpayer_latest`: the English and Russian names in a form fit for a screen. Capitals of the State Register become ordinary case, repeated legal forms and stray marks are dropped. `name_en` and `name_ru` keep the wording of the source.
- `data/reference/name_case.csv` (381 abbreviations, brands and common words) and `data/reference/display_names.csv` (73 names written by hand: newer register names, transliterated descriptions, misprints), both read by the build.
- Quality check `reference_name_display`.
- 26 more sector labels backed by a web page (`web_source`), from a search of 7 December 2026: 21 `medium`, 5 `low`, none reviewed. All are companies outside the 2025 annual list, so its unclassified payment share stays at 3.0%. 2,512 taxpayers now have a NACE section and 625 are `unknown`.
- `data/reference/sector_categories.csv`, a dictionary of 17 categories and 111 subcategories of activity with unique codes, names and descriptions in English, Russian and Armenian, and the NACE Rev. 2 prefixes that map to them. Every NACE division belongs to exactly one category. The build does not load the file yet.
- `docs/ru/sector_analysis.ipynb`, a Russian notebook on how the payments of the top-1000 rankings split by year and NACE section since 2018: period totals and concentration, the state bodies of the 2020 rankings, sector shares and growth, NACE divisions, the largest payer of each sector, the tax mix by sector and the latest partial year against the same months a year earlier. Its tables, charts and conclusions are computed from the sector labels of this version.

### Fixed

- 18 rows took a legal form for an official name: `STATE BODY` for 16 state bodies, among them the Ministry of Defence and the Constitutional Court, and `ИКОТ` as the Russian name of two foreign branches. They are now translated from the Armenian spelling; `official` names fall from 1,702 to 1,684 and `translated` ones rise from 265 to 283.

## [0.2.0] - 2026-12-18

### Added

- Collection of the structured `files[]` attachment blocks of the SRC page: 59 more files (8 XLSX workbooks and 51 PDF documents) in five new families — `microenterprise`, `deregistration`, `cash_register_deregistration`, `liquidated_taxpayers` and `diplomatic_missions`. The snapshot now holds 160 files, 266 worksheets and 2,210,694 source cells.
- Provenance columns in `meta_file`: `source_kind` (description link or attachment), `page_heading` and `listed_year` (the period heading SRC prints above a link) and `uploaded_at` (decoded from the upload suffix of the stored file name).
- `v_file_edition`, `v_mining_report`, `v_mining_tax_payment_latest` and `v_mining_state_duty_latest`; `is_preferred_edition` in `v_sources`, `v_mining_tax_payment` and `v_mining_state_duty`.
- `catalog --offline`, which rebuilds the manifests from the saved page snapshots.
- Download validation for PDF, DOCX and ZIP files.
- `raw_cell.number_format` and the `raw_merged_range` table: Excel number-format codes for 714,802 cells and 7,108 merged ranges in 109 workbooks.
- `list_entry.taxpayer_status_hy/en/ru` and `legal_form_hy/en/ru` for the January–September 2018 ranking, the only workbook that prints these two columns (999 rows).
- `sheet_state` in `v_mining_report`, `v_mining_tax_payment` and `v_mining_state_duty`, so that rows of a hidden worksheet can be told apart.
- `registry_entry` and `v_registry_entry`: 217,675 rows of the four lists published as attachments — microenterprise declarations for 2023–2025 (149,061), taxpayers subject to deregistration (5,411), cash registers subject to deregistration (25,195) and taxpayers liquidated in 2017 (38,008). The parser locates columns by header text, and the eight worksheets that were `raw_only` are now parsed.
- `meta_file.is_listed` and `delisted_at`: a file that SRC stops linking keeps its catalogue record for as long as its downloaded copy exists, instead of dropping out of the next build.
- `fetch --refresh`, which requests every listed file again and replaces a file whose content changed under the same URL.
- Quality checks `source_documents`, `unparsed_sheets`, `annual_period_editions`, `listed_year_mismatch`, `mining_latest_editions`, `translation_source_script`, `raw_cell_types`, `hidden_sheets`, `registry_entries`, `registry_sequences`, `registry_periods`, `registry_repeated_tin`, `registry_address_script` and `delisted_files`.
- A `tests/` suite on the standard library and a `make test` target.
- A GitHub Actions workflow that runs the lint, an offline rebuild of the database, the tests and the quality checks.
- An MIT license for repository code; source-data rights remain with the original publisher.
- `make register-live`, which refreshes every selected TIN online even when a cache or snapshot answer exists; live official-name notes record the check date. The 2026-12-16 run checked all 3,137 TINs: 3,034 found, 62 ambiguous and 41 not found; 1,675 official names carry that live check date, and the official total rose from 1,661 to 1,702.
- Payment-priority rank, annual payment, evidence URL and review status in the disagreement and uncertainty review files.
- `reference_name_evidence`, `reference_sector_evidence` and `reference_unknown_payment_share` quality metrics, separating coverage from evidence strength.
- `dim_taxpayer` and `dim_taxpayer_name`: a taxpayer dimension keyed by TIN — 42,055 TINs with the canonical Armenian name (the spelling of the latest period) and every published spelling; 4,957 TINs have more than one. `v_taxpayer` joins it with the reference data below.
- Generated reference data for every taxpayer of the major-taxpayer rankings (3,137 TINs; ranks 1–300 of the 2025 annual ranking, 77.6% of that list's payments, were a pilot examined most closely): `data/reference/taxpayer_names.csv` with English and Russian names and their `method` (`official`, `known_brand`, `translated`, `transliterated`) and `data/reference/taxpayer_sectors.csv` with the NACE Rev. 2 section, a division where the evidence is firm, `basis` and `confidence`. They are loaded into `reference_taxpayer_name` and `reference_taxpayer_sector`; `dim_sector` holds the 21 NACE sections in three languages. These are not SRC data, and every row has `reviewed=false`.
- `taxpayer_name_en`, `taxpayer_name_ru`, `taxpayer_name_method`, `nace_section`, `nace_division`, `sector_hy/en/ru` and `sector_basis` at the end of `v_major_taxpayer` and `v_major_taxpayer_latest`; the existing columns are unchanged.
- `make register`, `make snapshot` and `make reference`: official names from the State Register of Legal Entities, licence lists of the Central Bank, an extract of an offline register snapshot (names and declared activity codes), and the refresh of the two reference files from these caches. They select every ranked taxpayer by default (`--top 0`): the 2025 annual ranking first, then every other ranked TIN by its latest period. The register site is asked for the first 300 and, further down, only for a TIN that the snapshot cannot answer.
- `second_pass.csv` (an independent second draft), `review_queue.csv` (2,535 disagreements between the two drafts), `review_sample.csv` (ranks 1–100 plus 100 random rows for a hand check) and `uncertain_rows.csv` (1,227 rows marked as doubtful).
- Targeted web review of the highest-priority unknown companies yielded 432 sourced classifications across twenty-one passes. Overall unknown labels fell from 1,083 to 651, and their payment share in the 2025 annual list fell from 9.7% to 3.0%.
- Official names from the State Register: both languages must be present, any snapshot Armenian name must be a spelling SRC published for the TIN and the English name has no Cyrillic letters; the legal form comes from the register's own field. Of the 1,702 `official` names 1,675 were checked live on 16 December 2026, 11 retain the 2023 snapshot and 16 come from the Central Bank.
- Sector labels beyond the pilot follow one rule over the registers, the declared activity code, a name keyword, two independent model drafts and a web page: 2,486 taxpayers have a NACE section and 651 are `unknown`. A declared code or a model label is `high` only when a second source agrees with it.
- `v_sector_tax_mix_check`, which lists sector labels that look odd against the tax mix; the tax mix is never the basis of a label.
- Quality checks `taxpayer_dimension`, `reference_unknown_tin`, `reference_name_script`, `reference_name_spelling`, `reference_sector_codes`, `reference_name_coverage`, `reference_sector_coverage`, `reference_reviewed` and `reference_sector_tax_mix`.

### Changed

- `http.Client` takes a `user_agent`; the collectors of third-party registers send one that names neither the project nor its maintainers.
- `reference_name_coverage` and `reference_sector_coverage` warn when a ranked taxpayer has no row in the reference files, so a ranking published later reports the gap without stopping the build.
- `raw_cell.cell_type` uses one vocabulary for XLSX and XLS — `text`, `number`, `date`, `boolean`, `error`, `empty` — instead of the XLSX type attribute for one format and xlrd type numbers for the other. A date is recognized by the number format of the cell (310,274 date cells); stored values are unchanged.
- `*_date_raw` columns hold `43215` and `2022` instead of `43215.0` and `2022.0`.
- Rule-based translations of document titles and mining notes take years, quarters, dates, order numbers and amounts from the Armenian text instead of constants that fitted the current snapshot, and return nothing for wording they do not recognize.
- `translation.reviewed` is no longer true for every row of `overrides.csv`. The file has a `reviewed` column, which is the only source of the flag; all 216 current rows are `false` because no person has checked them, and the guides no longer describe the overrides as reviewed.
- The address transliterator keeps the conventional spelling of a known settlement in front of a street (`Երևան Վրացական 4-26` becomes `Yerevan Vratsakan 4-26`, not `Erevan`) and replaces Armenian punctuation marks. No existing address translation changed.
- The guides no longer call the raw layer lossless: they list what is stored (values, formulas, value types, number formats, merged ranges, sheet visibility) and what is not (fonts, colours, borders, column widths, cell comments, legacy XLS formulas).
- Worksheets of a family without a domain parser are loaded into `raw_cell` with `meta_sheet.parse_status = 'raw_only'` instead of being passed to the taxpayer-list parser.
- The preferred edition of a period is ranked by recalculation status, then by the year heading the file is listed under, then by upload time.
- `make translate-local` applies the rule-based steps without the NLLB model and loads it only when free-text phrases remain.
- `make install` selects `.venv/Scripts/python.exe` on Windows and `.venv/bin/python` on other platforms.

### Fixed

- `review_sample.csv` and `uncertain_rows.csv` had been overwritten by a test before the pilot was committed: the first held two test rows and the second only a header. The test now writes to temporary files, a database test compares both files with the reference files, and both are regenerated.
- Mining payments for 2022 were counted twice: SRC publishes two workbooks for that year (the one linked under the 2023 heading is the first 2022 upload), and `v_mining_tax_payment` summed both. No 2023 workbook exists at the source.
- Address transliteration left Armenian letters in English and Russian values when the source used the ligature `և`, because `str.casefold()` expands it to two letters (`Երևան` became `Ereւan`). The spellings `և`, `եւ` and `ԵՒ` now give the same result; 228 address translations were regenerated.
- Address abbreviations glued to a number (`ԲՆ.12`) and settlement prefixes (`Ք.ԱԲՈՎՅԱՆ`) are now translated.
- The source guide claimed that structured file fields were collected when they were not.
- Any mining note that mentioned an annulled right received one fixed translation with the court date and order numbers of a single case, and other notes carried a hard-coded bankruptcy date, year or quarter. A title without a year stopped the translation step.
- Quarter worksheet names were machine-translated as `2025_4Wed`; they are now `2025 Q4`. Three overpayment notes kept the Armenian year mark `թ` in English and Russian.
- The status and legal-form columns of the January–September 2018 ranking were stored as 1,998 `source_note` rows instead of taxpayer attributes.
- A hidden worksheet of the 2025 mining-payments workbook was loaded with no indication; the `hidden_sheets` check now reports it.
- The machine translation `penny` for `(դրամ)` stayed in `labels.csv` behind its override; a text with an override no longer keeps a competing translation.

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
