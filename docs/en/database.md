# Database guide

`data/arm_tax_major.duckdb` is built atomically from the local source snapshot. The working file is replaced only after all fatal quality checks pass. Table and column descriptions are also stored as DuckDB catalog comments and exported to [the complete data dictionary](../data_dictionary.md).

## Provenance and lossless data

- `meta_language`, `meta_page`, `meta_section` — languages, the three HTML snapshots and embedded SRC content blocks.
- `meta_file` — one row per workbook: canonical URL, original filename, family, period, current/archive and original/recalculated status, byte size, SHA-256 and local path.
- `meta_sheet` — every worksheet, detected type, target table, source/cell counts and parser status.
- `raw_cell` — every non-empty XLSX/XLS cell. `file_id`, `sheet_index`, `row_num`, `col_num` and `cell_ref` identify its origin; text, numeric and Boolean values occupy separate columns and `formula` retains formulas.
- `source_note` — titles, headers, methodology and explanatory notes in Armenian, English and Russian. Taxpayer proper names are excluded.

No source value is discarded because a parser does not understand it. Domain tables are a normalized layer over `raw_cell`, not a replacement for the originals.

## Taxpayer lists and major payments

`list_entry` stores one source row per taxpayer in a first-1000, annual threshold/compliance or serviced-taxpayer list. Important fields are:

- `family`, `reference_year`, `reference_month`, `rank_no`;
- `taxpayer_tin` — an eight-character identifier, left-padded when a legacy XLS stored it as a number;
- `taxpayer_name_hy` — the official name exactly as published;
- `location_id` — a link to `dim_location`, whose values range from regions/cities to full addresses;
- `tax_office_hy/en/ru` — previous registration office in the 2019–2020 serviced-taxpayer registers.

`major_payment` is long format: one row per numeric payment cell, linked to `list_entry` by `entry_id`. `dim_major_metric` defines the nine measures:

| code | meaning | source column |
|---|---|---:|
| `total` | total taxes and payments | E |
| `tax_authority` | budget revenue administered by the tax authority | F |
| `customs` | budget revenue administered by the customs authority | G |
| `profit_tax` | profit tax | H |
| `income_tax` | personal income tax | I |
| `vat` | value added tax | J |
| `excise_tax` | excise tax | K |
| `other_taxes` | other taxes and payments | L |
| `vat_excise_refund` | VAT/excise refunded from the unified account | M |

All these amounts use `thousand_amd`. Blank cells are absent from `major_payment`; published zeroes are present with value 0.

`v_major_taxpayer` pivots the nine measures into named `*_1000_amd` columns. `v_major_payment` keeps the long form with trilingual metric/unit names. `v_major_taxpayer_latest` selects one complete preferred workbook per year-to-date period, preferring recalculated files and then the current content block. Every period therefore contains exactly 1000 rows from one file; editions are never mixed. It does not aggregate across periods or convert cumulative values to monthly flows.

## Mining data

- `mining_export` — one product/taxpayer row with source-supplied product code, quantity, volume unit, customs value in thousand AMD and notes. Product, unit and note labels are trilingual.
- `mining_export_country` — destination countries split from the comma-separated cell. One source error lacking a comma between Netherlands and China is split explicitly; the original cell remains unchanged.
- `mining_report` — taxpayer identity per mining worksheet. `taxpayer_name_en` is the English name supplied by the source, never a generated company-name translation.
- `mining_tax_payment` — a non-placeholder row from the taxes/payments section: filled-down tax code/name, declared/assessed/paid/refunded amounts in AMD, declaration and inspection dates, inspection act and notes. Tax names are filled down only within the same source block.
- `mining_state_duty` — a non-placeholder row from the separate duties section: duty code/name, permit number, source duty rate, calculated/paid amounts in AMD and notes.

The two mining sections have different semantics and are intentionally not forced into one table. `X`/`x` placeholders are retained in `raw_cell` but do not become numeric amounts. Full Excel serial dates are converted to `DATE`; the original value is retained in `*_date_raw`. A year-only value remains raw with a null date.

## Inspections and summary statistics

`inspection_event` stores 6,316 taxpayer-level rows from the Q1/Q2 2018 legacy reports: event type (worksheet name), rank, TIN, official name, legal form, act/information date, result amount in AMD and tax regime. Categorical fields are trilingual.

`summary_observation` is a generic long table for the inspection summary sheets and the electronic-reporting note. Each numeric observation retains its source row/column and has trilingual `category`, `group` and `measure`, a `unit_code` and a numeric `value`. Inspection amounts use AMD; electronic-reporting values use count, million AMD or percent as labelled.

## Shared dimensions and translations

- `dim_family` — curated trilingual publication-family names and English descriptions.
- `dim_unit` — thousand AMD, AMD, million AMD, count and percent.
- `dim_location` — exact source location/address strings and translations. They are not geocoded or reduced to a region.
- `translation` — persistent translation memory keyed by Armenian text. `method` distinguishes manual overrides, Google, MyMemory, local NLLB-600M, structured document-title templates and address transliteration. `reviewed` is true only for curated overrides.

Analytical views (`v_sources`, `v_list_entry`, `v_mining_export`, `v_mining_tax_payment`, `v_mining_state_duty`, `v_inspection_event`, `v_summary_observation`) join provenance and shared labels. Use `SHOW TABLES` and the [data dictionary](../data_dictionary.md) for complete columns.

## Taxpayer and NACE enrichment

`dim_taxpayer` provides a canonical row for every TIN across all domains. The latest published Armenian name is retained, while source-backed English/Russian names and primary NACE are joined when available. `karg_company` preserves the enrichment evidence, `dim_nace` stores trilingual industry labels and `taxpayer_industry` retains primary and additional company–NACE links. Use `v_taxpayer` and `v_taxpayer_industry` for direct access.

Only the 3,169 major-taxpayer TINs are enriched in this release. All other rows are explicitly `deferred`; this is an incomplete coverage status, not an empty industry classification. See [Taxpayer names and NACE enrichment](enrichment.md) for source semantics, statuses, queries and refresh behavior.

## Units and nulls

Do not sum values from different families without checking `unit_code` or the wide column suffix. Null means that the source cell was blank, non-numeric or not applicable; zero means the source published a numeric zero. Annual threshold lists establish membership only and do not contain the underlying individual tax/debt/loss amounts.
