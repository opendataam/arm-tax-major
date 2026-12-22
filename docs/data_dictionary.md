# Data dictionary

Generated from DuckDB catalog comments by `make docs`; do not edit manually. Localized schema overviews are in [English](en/database.md), [Armenian](hy/database.md) and [Russian](ru/database.md).

## Metadata and provenance

### `meta_file` (table, 160 rows)

Every downloadable workbook or document with provenance, reporting period, edition, size and SHA-256.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `content_id` | INTEGER |  |
| `source_kind` | VARCHAR | description_link: an anchor in the section HTML; attachment: an entry of the section's structured files[] block. |
| `source_order` | INTEGER | Position among the anchors or attachments of the section, in page order. |
| `page_heading` | VARCHAR | Armenian period heading printed above a description link, exactly as published; NULL for attachments. |
| `listed_year` | INTEGER | Year named in page_heading. It differs from reference_year when SRC lists a file under another period. |
| `source_langs` | VARCHAR | Comma-separated website languages that linked the file. All current source workbooks are Armenian. |
| `url` | VARCHAR |  |
| `source_path` | VARCHAR |  |
| `original_filename` | VARCHAR |  |
| `ext` | VARCHAR | File extension. xlsx/xlsm/xls workbooks are parsed; other documents such as pdf are only catalogued and checksummed. |
| `family` | VARCHAR |  |
| `reference_year` | INTEGER | Reporting year taken from the link title or the file name, not from the page heading. |
| `reference_month` | INTEGER | Last month covered by a year-to-date publication; December for annual lists, NULL where not applicable. |
| `is_archive` | BOOLEAN |  |
| `is_recalculated` | BOOLEAN |  |
| `title_hy` | VARCHAR |  |
| `title_en` | VARCHAR |  |
| `title_ru` | VARCHAR |  |
| `size_bytes` | BIGINT |  |
| `sha256` | VARCHAR |  |
| `uploaded_at` | TIMESTAMP WITH TIME ZONE | Upload time decoded from the uniqid suffix SRC appends to stored file names; a hint, not an official publication date. |
| `downloaded_at` | TIMESTAMP WITH TIME ZONE |  |
| `local_path` | VARCHAR |  |
| `is_listed` | BOOLEAN | FALSE when SRC no longer links the file: the record and the downloaded copy are kept from an earlier snapshot. |
| `delisted_at` | TIMESTAMP WITH TIME ZONE | Time of the catalogue run that first found the link missing; NULL while the file is listed. |

### `meta_language` (table, 3 rows)

Languages of the SRC website and the consolidated database.

| column | type | description |
|---|---|---|
| `lang` | VARCHAR |  |
| `site_code` | VARCHAR |  |
| `name_en` | VARCHAR |  |
| `name_native` | VARCHAR |  |

### `meta_page` (table, 3 rows)

Armenian, English and Russian HTML snapshots of SRC menu 120.

| column | type | description |
|---|---|---|
| `lang` | VARCHAR |  |
| `menu_id` | INTEGER |  |
| `url` | VARCHAR |  |
| `title_hy` | VARCHAR |  |
| `title_en` | VARCHAR |  |
| `title_ru` | VARCHAR |  |
| `fetched_at` | TIMESTAMP WITH TIME ZONE |  |
| `sha256` | VARCHAR |  |

### `meta_section` (table, 7 rows)

Content blocks embedded in window.menus on the SRC taxpayer information page.

| column | type | description |
|---|---|---|
| `content_id` | INTEGER |  |
| `menu_id` | INTEGER |  |
| `parent_menu_id` | INTEGER |  |
| `title_hy` | VARCHAR |  |
| `title_en` | VARCHAR |  |
| `title_ru` | VARCHAR |  |
| `is_archive` | BOOLEAN |  |
| `created_at` | TIMESTAMP WITH TIME ZONE |  |
| `updated_at` | TIMESTAMP WITH TIME ZONE |  |

### `meta_sheet` (table, 266 rows)

Every XLSX/XLS worksheet, its detected structure, cell counts and parsing result.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `sheet_name` | VARCHAR |  |
| `sheet_state` | VARCHAR |  |
| `sheet_type` | VARCHAR |  |
| `title_hy` | VARCHAR |  |
| `title_en` | VARCHAR |  |
| `title_ru` | VARCHAR |  |
| `source_rows` | INTEGER |  |
| `n_cells` | INTEGER |  |
| `numeric_cells` | INTEGER |  |
| `parsed_rows` | INTEGER |  |
| `target_table` | VARCHAR |  |
| `parse_status` | VARCHAR | parsed: normalized by a domain parser; raw_only: no parser for the family yet, cells are available in raw_cell only. |

## Dimensions

### `dim_family` (table, 17 rows)

Logical publication families with curated trilingual names.

| column | type | description |
|---|---|---|
| `family` | VARCHAR |  |
| `name_hy` | VARCHAR |  |
| `name_en` | VARCHAR |  |
| `name_ru` | VARCHAR |  |
| `description_en` | VARCHAR |  |

### `dim_location` (table, 1,468 rows)

Locations exactly as printed in taxpayer lists, with English and Russian translations.

| column | type | description |
|---|---|---|
| `location_id` | VARCHAR |  |
| `name_hy` | VARCHAR |  |
| `name_en` | VARCHAR |  |
| `name_ru` | VARCHAR |  |

### `dim_major_metric` (table, 9 rows)

Tax payment measures in the first-1000-major-taxpayer workbooks.

| column | type | description |
|---|---|---|
| `metric_code` | VARCHAR |  |
| `source_col` | INTEGER |  |
| `name_hy` | VARCHAR |  |
| `name_en` | VARCHAR |  |
| `name_ru` | VARCHAR |  |
| `unit_code` | VARCHAR |  |

### `dim_sector` (table, 21 rows)

Sections of NACE Rev. 2, the classification of economic activities used by Armstat, with trilingual titles. Curated in the code, not published by SRC.

| column | type | description |
|---|---|---|
| `nace_section` | VARCHAR |  |
| `name_hy` | VARCHAR |  |
| `name_en` | VARCHAR |  |
| `name_ru` | VARCHAR |  |
| `first_division` | INTEGER | First two-digit NACE division of the section. |
| `last_division` | INTEGER | Last two-digit NACE division of the section. |

### `dim_taxpayer` (table, 42,055 rows)

One row per TIN of list_entry. SRC prints the same taxpayer under several spellings (quotation marks, legal form, renames), so a taxpayer is identified by TIN and never by its name.

| column | type | description |
|---|---|---|
| `taxpayer_tin` | VARCHAR |  |
| `name_hy` | VARCHAR | Canonical Armenian name: the spelling of the latest period; within a period a major-taxpayer ranking and its preferred edition win. |
| `n_spellings` | INTEGER | Number of distinct spellings published for the TIN; they are listed in dim_taxpayer_name. |
| `n_entries` | INTEGER |  |
| `first_year` | INTEGER |  |
| `last_year` | INTEGER |  |
| `in_major_ranking` | BOOLEAN | TRUE when the TIN appears in a preferred edition of a first-1000 major-taxpayer ranking (v_major_taxpayer_latest). |

### `dim_taxpayer_name` (table, 47,566 rows)

Every spelling of a taxpayer name published in list_entry, with the years it was used; is_canonical marks the one copied to dim_taxpayer.

| column | type | description |
|---|---|---|
| `taxpayer_tin` | VARCHAR |  |
| `name_hy` | VARCHAR |  |
| `n_entries` | INTEGER |  |
| `first_year` | INTEGER |  |
| `last_year` | INTEGER |  |
| `is_canonical` | BOOLEAN |  |

### `dim_unit` (table, 5 rows)

Published units of measure. Numeric values are stored without scaling.

| column | type | description |
|---|---|---|
| `unit_code` | VARCHAR |  |
| `name_hy` | VARCHAR |  |
| `name_en` | VARCHAR |  |
| `name_ru` | VARCHAR |  |

## Source cells and layout

### `raw_cell` (table, 2,210,694 rows)

Every non-empty XLSX/XLS cell: cached value, formula, value type, number format and source coordinates. Fonts, colours, borders, column widths and comments are not stored.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `row_num` | INTEGER |  |
| `col_num` | INTEGER |  |
| `cell_ref` | VARCHAR |  |
| `cell_type` | VARCHAR | Value type in one vocabulary for XLSX and XLS: text, number, date, boolean, error or empty (a formula without a cached value). A date is a serial number in value_number whose number format displays it as a date or time. |
| `value_text` | VARCHAR |  |
| `value_number` | DOUBLE | Numeric value; for cell_type date the Excel serial number (days since 1899-12-30). |
| `value_bool` | BOOLEAN |  |
| `formula` | VARCHAR | Formula text of an XLSX cell; legacy XLS formulas are not available, only their cached values. |
| `number_format` | VARCHAR | Excel number-format code of the cell, for example #,##0.0 or dd/mm/yyyy; null for the General format. |

### `raw_merged_range` (table, 7,108 rows)

Merged cell ranges of every worksheet; the value of a merged range is stored in raw_cell at its top-left cell.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `range_ref` | VARCHAR | Range in A1 notation, for example A1:M1. |
| `first_row` | INTEGER |  |
| `first_col` | INTEGER |  |
| `last_row` | INTEGER |  |
| `last_col` | INTEGER |  |

## Taxpayer lists

### `list_entry` (table, 151,931 rows)

One taxpayer membership row from a major-taxpayer, annual threshold, compliance or serviced-taxpayer list.

| column | type | description |
|---|---|---|
| `entry_id` | VARCHAR |  |
| `file_id` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `row_num` | INTEGER |  |
| `family` | VARCHAR |  |
| `reference_year` | INTEGER |  |
| `reference_month` | INTEGER |  |
| `rank_no` | INTEGER |  |
| `taxpayer_tin` | VARCHAR | Armenian taxpayer identification number stored as text; numeric XLS identifiers are left-padded to eight digits. |
| `taxpayer_name_hy` | VARCHAR | Official taxpayer name as published. Proper names are deliberately not machine-translated. |
| `location_id` | VARCHAR |  |
| `tax_office_hy` | VARCHAR |  |
| `tax_office_en` | VARCHAR |  |
| `tax_office_ru` | VARCHAR |  |
| `taxpayer_status_hy` | VARCHAR | Registration status column printed by a few workbooks (so far only the January-September 2018 ranking); null elsewhere. |
| `taxpayer_status_en` | VARCHAR |  |
| `taxpayer_status_ru` | VARCHAR |  |
| `legal_form_hy` | VARCHAR | Organizational-legal form column printed by a few workbooks (so far only the January-September 2018 ranking); null elsewhere. |
| `legal_form_en` | VARCHAR |  |
| `legal_form_ru` | VARCHAR |  |

## Registry lists

### `registry_entry` (table, 217,675 rows)

One source row of a registry list published as an attachment: microenterprise declarations, taxpayers and cash registers subject to deregistration, taxpayers liquidated in 2017. A column is filled only for the families whose workbooks print it.

| column | type | description |
|---|---|---|
| `entry_id` | VARCHAR |  |
| `file_id` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `row_num` | INTEGER |  |
| `family` | VARCHAR |  |
| `reference_year` | INTEGER |  |
| `sequence_no` | INTEGER | Row number printed by the source; null when the workbook has no numbering column. |
| `taxpayer_tin` | VARCHAR | Armenian taxpayer identification number stored as text. A cash-register list repeats it once per device. |
| `taxpayer_name_hy` | VARCHAR | Taxpayer name as published, including names of individual entrepreneurs. Proper names are deliberately not machine-translated. |
| `legal_form_hy` | VARCHAR | Organizational-legal form as printed; absent from the 2025 microenterprise list and the 2017 liquidation list. |
| `legal_form_en` | VARCHAR |  |
| `legal_form_ru` | VARCHAR |  |
| `registration_date` | DATE | State registration date parsed from registration_date_raw; printed only by the list of taxpayers with a non-conforming legal form. |
| `registration_date_raw` | VARCHAR |  |
| `registration_number` | VARCHAR | State registration number as printed. Where Excel stored it as a number, trailing zeros were already lost in the source. |
| `address_hy` | VARCHAR | Location or place of residence as printed by the 2017 liquidation list. |
| `address_en` | VARCHAR | Rule-based transliteration of address_hy computed at build time; it is not kept in the translation table. |
| `address_ru` | VARCHAR | Rule-based transliteration of address_hy computed at build time; it is not kept in the translation table. |
| `cash_register_registration_no` | VARCHAR | Registration number of the cash register (cash-register list only). |
| `cash_register_serial_no` | VARCHAR | Factory number of the cash register; blank in some source rows. |
| `cash_register_model` | VARCHAR | Cash register model as printed; a product name, not translated. |
| `period_start` | DATE | First day of microenterprise status (microenterprise lists only). |
| `period_end` | DATE | Last day of microenterprise status (microenterprise lists only). |

## Major taxpayer payments

### `major_payment` (table, 363,336 rows)

Long-format tax payments for each major-taxpayer list entry. One row represents one published numeric cell.

| column | type | description |
|---|---|---|
| `entry_id` | VARCHAR |  |
| `metric_code` | VARCHAR |  |
| `col_num` | INTEGER |  |
| `value` | DOUBLE |  |
| `unit_code` | VARCHAR | All current major-taxpayer amounts use thousand_amd. |

## Mining reports

### `mining_export` (table, 99 rows)

One exported product row for a mining taxpayer; volume retains its published unit and customs value uses thousand AMD.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `row_num` | INTEGER |  |
| `reference_year` | INTEGER |  |
| `product_hy` | VARCHAR |  |
| `product_en` | VARCHAR |  |
| `product_ru` | VARCHAR |  |
| `product_code` | VARCHAR |  |
| `taxpayer_tin` | VARCHAR |  |
| `taxpayer_name_hy` | VARCHAR |  |
| `unit_hy` | VARCHAR |  |
| `unit_en` | VARCHAR |  |
| `unit_ru` | VARCHAR |  |
| `volume` | DOUBLE |  |
| `customs_value` | DOUBLE |  |
| `unit_code` | VARCHAR | Unit for customs_value: thousand_amd. Volume units are described by unit_hy/en/ru. |
| `countries_raw_hy` | VARCHAR |  |
| `notes_hy` | VARCHAR |  |
| `notes_en` | VARCHAR |  |
| `notes_ru` | VARCHAR |  |

### `mining_export_country` (table, 236 rows)

Destination countries split from the published comma-separated export list.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `row_num` | INTEGER |  |
| `country_seq` | INTEGER |  |
| `country_hy` | VARCHAR |  |
| `country_en` | VARCHAR |  |
| `country_ru` | VARCHAR |  |

### `mining_report` (table, 145 rows)

Taxpayer identity from one worksheet of an annual mining payments workbook. English names are source-supplied, not generated.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `reference_year` | INTEGER |  |
| `taxpayer_tin` | VARCHAR |  |
| `taxpayer_name_hy` | VARCHAR |  |
| `taxpayer_name_en` | VARCHAR |  |

### `mining_state_duty` (table, 265 rows)

One non-placeholder source row from the state duties section of a mining report; monetary fields are AMD.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `row_num` | INTEGER |  |
| `duty_code` | VARCHAR |  |
| `duty_name_hy` | VARCHAR |  |
| `duty_name_en` | VARCHAR |  |
| `duty_name_ru` | VARCHAR |  |
| `permit_number` | VARCHAR |  |
| `duty_rate` | DOUBLE |  |
| `calculated_amount` | DOUBLE |  |
| `paid_amount` | DOUBLE |  |
| `notes_hy` | VARCHAR |  |
| `notes_en` | VARCHAR |  |
| `notes_ru` | VARCHAR |  |

### `mining_tax_payment` (table, 6,479 rows)

One non-placeholder source row from the taxes and payments section of a mining report; monetary fields are AMD.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `row_num` | INTEGER |  |
| `tax_code` | VARCHAR |  |
| `tax_name_hy` | VARCHAR | Tax name filled down onto continuation rows within the same source tax block. |
| `tax_name_en` | VARCHAR |  |
| `tax_name_ru` | VARCHAR |  |
| `declared_amount` | DOUBLE |  |
| `declaration_date` | DATE |  |
| `declaration_date_raw` | VARCHAR | Original date/number/text retained because some cells contain only a year or non-standard date text. |
| `assessed_amount` | DOUBLE |  |
| `inspection_date` | DATE |  |
| `inspection_date_raw` | VARCHAR |  |
| `inspection_act` | VARCHAR |  |
| `paid_amount` | DOUBLE |  |
| `refunded_amount` | DOUBLE |  |
| `notes_hy` | VARCHAR |  |
| `notes_en` | VARCHAR |  |
| `notes_ru` | VARCHAR |  |

## Inspection data

### `inspection_event` (table, 6,316 rows)

One taxpayer-level completed inspection/study row from the two legacy quarterly workbooks; result_amount is AMD.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `row_num` | INTEGER |  |
| `reference_year` | INTEGER |  |
| `event_type_hy` | VARCHAR |  |
| `event_type_en` | VARCHAR |  |
| `event_type_ru` | VARCHAR |  |
| `rank_no` | INTEGER |  |
| `taxpayer_tin` | VARCHAR |  |
| `taxpayer_name_hy` | VARCHAR |  |
| `legal_form_hy` | VARCHAR |  |
| `legal_form_en` | VARCHAR |  |
| `legal_form_ru` | VARCHAR |  |
| `event_date` | DATE |  |
| `event_date_raw` | VARCHAR |  |
| `result_amount` | DOUBLE |  |
| `tax_regime_hy` | VARCHAR |  |
| `tax_regime_en` | VARCHAR |  |
| `tax_regime_ru` | VARCHAR |  |

## Summary statistics

### `summary_observation` (table, 188 rows)

Long-format numeric cells from inspection summary sheets and the electronic-reporting statistical note.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `row_num` | INTEGER |  |
| `col_num` | INTEGER |  |
| `family` | VARCHAR |  |
| `category_hy` | VARCHAR |  |
| `category_en` | VARCHAR |  |
| `category_ru` | VARCHAR |  |
| `group_hy` | VARCHAR |  |
| `group_en` | VARCHAR |  |
| `group_ru` | VARCHAR |  |
| `measure_hy` | VARCHAR |  |
| `measure_en` | VARCHAR |  |
| `measure_ru` | VARCHAR |  |
| `unit_code` | VARCHAR |  |
| `value` | DOUBLE |  |

## Source notes

### `source_note` (table, 5,873 rows)

Trilingual titles, table headers, methodology and explanatory notes. Taxpayer proper names are excluded.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `row_num` | INTEGER |  |
| `col_num` | INTEGER |  |
| `note_type` | VARCHAR |  |
| `note_hy` | VARCHAR |  |
| `note_en` | VARCHAR |  |
| `note_ru` | VARCHAR |  |

## Generated reference data

### `reference_taxpayer_name` (table, 3,137 rows)

English and Russian taxpayer names loaded from data/reference/taxpayer_names.csv. Generated reference data, not published by SRC; a row is not human-reviewed unless reviewed is true.

| column | type | description |
|---|---|---|
| `taxpayer_tin` | VARCHAR |  |
| `name_hy` | VARCHAR | Armenian spelling the row was written for; dim_taxpayer.name_hy is the current canonical spelling. |
| `name_en` | VARCHAR |  |
| `name_ru` | VARCHAR |  |
| `method` | VARCHAR | official: printed by the State Register of Legal Entities, the Central Bank licence lists or another authoritative source named in source_url; known_brand: a Latin brand restored from its phonetic Armenian spelling; translated: a meaningful Armenian phrase; transliterated: a personal or coined name. When the two languages differ, the weaker method is recorded and note explains. |
| `source_url` | VARCHAR | Page that prints the name; always filled for method official. |
| `reviewed` | BOOLEAN | True only when a person has checked the row and set the flag in the CSV file. No generator sets it. |
| `note` | VARCHAR |  |
| `display_en` | VARCHAR | name_en as a screen shows it: capitals of the register turned into ordinary case, a repeated legal form dropped, misprints and transliterated descriptions corrected by data/reference/display_names.csv. Derived at build; cite name_en for the wording of the source. |
| `display_ru` | VARCHAR | name_ru as a screen shows it; see display_en. |

### `reference_taxpayer_sector` (table, 3,137 rows)

Main economic activity of a taxpayer loaded from data/reference/taxpayer_sectors.csv. Generated reference data: SRC publishes no industry; a row is not human-reviewed unless reviewed is true.

| column | type | description |
|---|---|---|
| `taxpayer_tin` | VARCHAR |  |
| `nace_section` | VARCHAR | NACE Rev. 2 section letter of the main activity; NULL when basis is unknown. |
| `nace_division` | VARCHAR | Two-digit NACE Rev. 2 division, filled only where the evidence is firm. |
| `basis` | VARCHAR | mining_register: the TIN files a mining report (mining_report); licence_register: an official licence list named in source_url; state_register: the activity code the company declared in the State Register of Legal Entities, quoted in note; name_keyword: an activity word in the name; web_source: the page in source_url; model_knowledge: general knowledge of the language model that drafted the row; unknown: no label. |
| `source_url` | VARCHAR |  |
| `confidence` | VARCHAR | high, medium or low; NULL when basis is unknown. |
| `reviewed` | BOOLEAN | True only when a person has checked the row and set the flag in the CSV file. No generator sets it. |
| `note` | VARCHAR |  |

## Translations

### `translation` (table, 2,121 rows)

Persistent Armenian-English-Russian translation memory. A translation is not human-reviewed unless reviewed is true.

| column | type | description |
|---|---|---|
| `text_id` | VARCHAR |  |
| `hy` | VARCHAR |  |
| `en` | VARCHAR |  |
| `ru` | VARCHAR |  |
| `method` | VARCHAR | How each language was produced: manual_override (a row of overrides.csv, which has priority), google_*, mymemory_*, nllb600m_*, structured_title_*, structured_note_* or address_transliteration_*. |
| `reviewed` | BOOLEAN | True only for a row of overrides.csv that a person marked as checked in its reviewed column. Being an override does not imply review. |

## Data quality

### `qc_summary` (table, 44 rows)

Data quality checks executed during every build.

| column | type | description |
|---|---|---|
| `check_name` | VARCHAR |  |
| `status` | VARCHAR |  |
| `details` | VARCHAR |  |

### `qc_unmapped_numeric_cell` (table, 2 rows)

Numeric cells not consumed by a domain parser, including unlabeled auxiliary formulas. Non-formula non-zero values fail the build.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `row_num` | INTEGER |  |
| `col_num` | INTEGER |  |
| `value` | DOUBLE |  |
| `reason` | VARCHAR |  |

## Views

### `v_file_edition` (view, 95 rows)

Workbooks of periodic families (rankings, annual lists, mining) ranked within their family and period; edition_rank 1 is the preferred edition.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `family` | VARCHAR |  |
| `reference_year` | INTEGER |  |
| `reference_month` | INTEGER |  |
| `n_editions` | BIGINT | Number of workbooks published for the same family and period. |
| `edition_rank` | BIGINT | Preference order: recalculated first, then listed under its own year, then the latest upload. |

### `v_inspection_event` (view, 6,316 rows)

Taxpayer-level inspection events with translated event types, legal forms and tax regimes.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `row_num` | INTEGER |  |
| `reference_year` | INTEGER |  |
| `event_type_hy` | VARCHAR |  |
| `event_type_en` | VARCHAR |  |
| `event_type_ru` | VARCHAR |  |
| `rank_no` | INTEGER |  |
| `taxpayer_tin` | VARCHAR |  |
| `taxpayer_name_hy` | VARCHAR |  |
| `legal_form_hy` | VARCHAR |  |
| `legal_form_en` | VARCHAR |  |
| `legal_form_ru` | VARCHAR |  |
| `event_date` | DATE |  |
| `event_date_raw` | VARCHAR |  |
| `result_amount` | DOUBLE |  |
| `tax_regime_hy` | VARCHAR |  |
| `tax_regime_en` | VARCHAR |  |
| `tax_regime_ru` | VARCHAR |  |
| `url` | VARCHAR |  |
| `reference_month` | INTEGER |  |

### `v_list_entry` (view, 151,931 rows)

Trilingual taxpayer membership rows from major, annual and serviced-taxpayer lists.

| column | type | description |
|---|---|---|
| `entry_id` | VARCHAR |  |
| `file_id` | VARCHAR |  |
| `family` | VARCHAR |  |
| `family_hy` | VARCHAR |  |
| `family_en` | VARCHAR |  |
| `family_ru` | VARCHAR |  |
| `reference_year` | INTEGER |  |
| `reference_month` | INTEGER |  |
| `is_archive` | BOOLEAN |  |
| `is_recalculated` | BOOLEAN |  |
| `url` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `row_num` | INTEGER |  |
| `rank_no` | INTEGER |  |
| `taxpayer_tin` | VARCHAR |  |
| `taxpayer_name_hy` | VARCHAR |  |
| `location_hy` | VARCHAR |  |
| `location_en` | VARCHAR |  |
| `location_ru` | VARCHAR |  |
| `tax_office_hy` | VARCHAR |  |
| `tax_office_en` | VARCHAR |  |
| `tax_office_ru` | VARCHAR |  |
| `taxpayer_status_hy` | VARCHAR |  |
| `taxpayer_status_en` | VARCHAR |  |
| `taxpayer_status_ru` | VARCHAR |  |
| `legal_form_hy` | VARCHAR |  |
| `legal_form_en` | VARCHAR |  |
| `legal_form_ru` | VARCHAR |  |

### `v_major_payment` (view, 363,336 rows)

Long-format major-taxpayer payments with trilingual metrics, units and source-cell lineage.

| column | type | description |
|---|---|---|
| `entry_id` | VARCHAR |  |
| `file_id` | VARCHAR |  |
| `reference_year` | INTEGER |  |
| `reference_month` | INTEGER |  |
| `is_recalculated` | BOOLEAN |  |
| `sheet_index` | INTEGER |  |
| `row_num` | INTEGER |  |
| `col_num` | INTEGER |  |
| `rank_no` | INTEGER |  |
| `taxpayer_tin` | VARCHAR |  |
| `taxpayer_name_hy` | VARCHAR |  |
| `metric_code` | VARCHAR |  |
| `metric_hy` | VARCHAR |  |
| `metric_en` | VARCHAR |  |
| `metric_ru` | VARCHAR |  |
| `value` | DOUBLE |  |
| `unit_code` | VARCHAR |  |
| `unit_hy` | VARCHAR |  |
| `unit_en` | VARCHAR |  |
| `unit_ru` | VARCHAR |  |

### `v_major_taxpayer` (view, 43,000 rows)

One wide row per published major-taxpayer rank; all monetary columns retain the published thousand-AMD unit. The English and Russian names and the sector are generated reference data keyed by TIN, not SRC data; they are NULL for taxpayers outside the reference files.

| column | type | description |
|---|---|---|
| `entry_id` | VARCHAR |  |
| `file_id` | VARCHAR |  |
| `content_id` | INTEGER |  |
| `source_order` | INTEGER |  |
| `reference_year` | INTEGER |  |
| `reference_month` | INTEGER |  |
| `is_archive` | BOOLEAN |  |
| `is_recalculated` | BOOLEAN |  |
| `url` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `row_num` | INTEGER |  |
| `rank_no` | INTEGER |  |
| `taxpayer_tin` | VARCHAR |  |
| `taxpayer_name_hy` | VARCHAR |  |
| `location_hy` | VARCHAR |  |
| `location_en` | VARCHAR |  |
| `location_ru` | VARCHAR |  |
| `total_1000_amd` | DOUBLE |  |
| `tax_authority_1000_amd` | DOUBLE |  |
| `customs_1000_amd` | DOUBLE |  |
| `profit_tax_1000_amd` | DOUBLE |  |
| `income_tax_1000_amd` | DOUBLE |  |
| `vat_1000_amd` | DOUBLE |  |
| `excise_tax_1000_amd` | DOUBLE |  |
| `other_taxes_1000_amd` | DOUBLE |  |
| `vat_excise_refund_1000_amd` | DOUBLE |  |
| `taxpayer_name_en` | VARCHAR | English name from reference_taxpayer_name; NULL when the TIN has no reference row. |
| `taxpayer_name_ru` | VARCHAR |  |
| `taxpayer_name_method` | VARCHAR | How the English and Russian names were obtained: official, known_brand, translated or transliterated. |
| `nace_section` | VARCHAR | NACE Rev. 2 section of the main activity from reference_taxpayer_sector; NULL when unknown or not classified. |
| `nace_division` | VARCHAR |  |
| `sector_hy` | VARCHAR |  |
| `sector_en` | VARCHAR |  |
| `sector_ru` | VARCHAR |  |
| `sector_basis` | VARCHAR | Evidence behind the sector; unknown means the taxpayer was examined and deliberately left without a label. |
| `taxpayer_display_en` | VARCHAR | English name in ordinary case for screens and charts; taxpayer_name_en keeps the wording of the source. |
| `taxpayer_display_ru` | VARCHAR |  |

### `v_major_taxpayer_latest` (view, 35,000 rows)

One complete preferred workbook edition per year-to-date period; recalculated editions take precedence and editions are never mixed.

| column | type | description |
|---|---|---|
| `entry_id` | VARCHAR |  |
| `file_id` | VARCHAR |  |
| `content_id` | INTEGER |  |
| `source_order` | INTEGER |  |
| `reference_year` | INTEGER |  |
| `reference_month` | INTEGER |  |
| `is_archive` | BOOLEAN |  |
| `is_recalculated` | BOOLEAN |  |
| `url` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `row_num` | INTEGER |  |
| `rank_no` | INTEGER |  |
| `taxpayer_tin` | VARCHAR |  |
| `taxpayer_name_hy` | VARCHAR |  |
| `location_hy` | VARCHAR |  |
| `location_en` | VARCHAR |  |
| `location_ru` | VARCHAR |  |
| `total_1000_amd` | DOUBLE |  |
| `tax_authority_1000_amd` | DOUBLE |  |
| `customs_1000_amd` | DOUBLE |  |
| `profit_tax_1000_amd` | DOUBLE |  |
| `income_tax_1000_amd` | DOUBLE |  |
| `vat_1000_amd` | DOUBLE |  |
| `excise_tax_1000_amd` | DOUBLE |  |
| `other_taxes_1000_amd` | DOUBLE |  |
| `vat_excise_refund_1000_amd` | DOUBLE |  |
| `taxpayer_name_en` | VARCHAR |  |
| `taxpayer_name_ru` | VARCHAR |  |
| `taxpayer_name_method` | VARCHAR |  |
| `nace_section` | VARCHAR |  |
| `nace_division` | VARCHAR |  |
| `sector_hy` | VARCHAR |  |
| `sector_en` | VARCHAR |  |
| `sector_ru` | VARCHAR |  |
| `sector_basis` | VARCHAR |  |
| `taxpayer_display_en` | VARCHAR |  |
| `taxpayer_display_ru` | VARCHAR |  |

### `v_mining_export` (view, 99 rows)

Trilingual product-level mining exports with source provenance.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `row_num` | INTEGER |  |
| `reference_year` | INTEGER |  |
| `product_hy` | VARCHAR |  |
| `product_en` | VARCHAR |  |
| `product_ru` | VARCHAR |  |
| `product_code` | VARCHAR |  |
| `taxpayer_tin` | VARCHAR |  |
| `taxpayer_name_hy` | VARCHAR |  |
| `unit_hy` | VARCHAR |  |
| `unit_en` | VARCHAR |  |
| `unit_ru` | VARCHAR |  |
| `volume` | DOUBLE |  |
| `customs_value` | DOUBLE |  |
| `unit_code` | VARCHAR |  |
| `countries_raw_hy` | VARCHAR |  |
| `notes_hy` | VARCHAR |  |
| `notes_en` | VARCHAR |  |
| `notes_ru` | VARCHAR |  |
| `url` | VARCHAR |  |
| `source_title_hy` | VARCHAR |  |
| `source_title_en` | VARCHAR |  |
| `source_title_ru` | VARCHAR |  |

### `v_mining_report` (view, 145 rows)

Mining taxpayer worksheets of every published edition, flagged with the preferred edition of each reporting year.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `reference_year` | INTEGER |  |
| `taxpayer_tin` | VARCHAR |  |
| `taxpayer_name_hy` | VARCHAR |  |
| `taxpayer_name_en` | VARCHAR |  |
| `sheet_name` | VARCHAR |  |
| `sheet_state` | VARCHAR |  |
| `url` | VARCHAR |  |
| `listed_year` | INTEGER |  |
| `uploaded_at` | TIMESTAMP WITH TIME ZONE |  |
| `n_editions` | BIGINT |  |
| `is_preferred_edition` | BOOLEAN |  |

### `v_mining_state_duty` (view, 265 rows)

Trilingual mining state-duty rows of every published edition; amounts are AMD. Filter is_preferred_edition or use v_mining_state_duty_latest before summing.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `row_num` | INTEGER |  |
| `duty_code` | VARCHAR |  |
| `duty_name_hy` | VARCHAR |  |
| `duty_name_en` | VARCHAR |  |
| `duty_name_ru` | VARCHAR |  |
| `permit_number` | VARCHAR |  |
| `duty_rate` | DOUBLE |  |
| `calculated_amount` | DOUBLE |  |
| `paid_amount` | DOUBLE |  |
| `notes_hy` | VARCHAR |  |
| `notes_en` | VARCHAR |  |
| `notes_ru` | VARCHAR |  |
| `reference_year` | INTEGER |  |
| `taxpayer_tin` | VARCHAR |  |
| `taxpayer_name_hy` | VARCHAR |  |
| `taxpayer_name_en` | VARCHAR |  |
| `url` | VARCHAR |  |
| `is_preferred_edition` | BOOLEAN |  |
| `sheet_state` | VARCHAR |  |

### `v_mining_state_duty_latest` (view, 221 rows)

Mining state-duty rows from one preferred workbook per reporting year; safe to aggregate by year.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `row_num` | INTEGER |  |
| `duty_code` | VARCHAR |  |
| `duty_name_hy` | VARCHAR |  |
| `duty_name_en` | VARCHAR |  |
| `duty_name_ru` | VARCHAR |  |
| `permit_number` | VARCHAR |  |
| `duty_rate` | DOUBLE |  |
| `calculated_amount` | DOUBLE |  |
| `paid_amount` | DOUBLE |  |
| `notes_hy` | VARCHAR |  |
| `notes_en` | VARCHAR |  |
| `notes_ru` | VARCHAR |  |
| `reference_year` | INTEGER |  |
| `taxpayer_tin` | VARCHAR |  |
| `taxpayer_name_hy` | VARCHAR |  |
| `taxpayer_name_en` | VARCHAR |  |
| `url` | VARCHAR |  |
| `is_preferred_edition` | BOOLEAN |  |
| `sheet_state` | VARCHAR |  |

### `v_mining_tax_payment` (view, 6,479 rows)

Trilingual mining tax/payment rows of every published edition; amounts are AMD. A year with two editions appears twice: filter is_preferred_edition or use v_mining_tax_payment_latest before summing.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `row_num` | INTEGER |  |
| `tax_code` | VARCHAR |  |
| `tax_name_hy` | VARCHAR |  |
| `tax_name_en` | VARCHAR |  |
| `tax_name_ru` | VARCHAR |  |
| `declared_amount` | DOUBLE |  |
| `declaration_date` | DATE |  |
| `declaration_date_raw` | VARCHAR |  |
| `assessed_amount` | DOUBLE |  |
| `inspection_date` | DATE |  |
| `inspection_date_raw` | VARCHAR |  |
| `inspection_act` | VARCHAR |  |
| `paid_amount` | DOUBLE |  |
| `refunded_amount` | DOUBLE |  |
| `notes_hy` | VARCHAR |  |
| `notes_en` | VARCHAR |  |
| `notes_ru` | VARCHAR |  |
| `reference_year` | INTEGER |  |
| `taxpayer_tin` | VARCHAR |  |
| `taxpayer_name_hy` | VARCHAR |  |
| `taxpayer_name_en` | VARCHAR |  |
| `url` | VARCHAR |  |
| `is_preferred_edition` | BOOLEAN |  |
| `sheet_state` | VARCHAR |  |

### `v_mining_tax_payment_latest` (view, 5,412 rows)

Mining tax/payment rows from one preferred workbook per reporting year; safe to aggregate by year.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `row_num` | INTEGER |  |
| `tax_code` | VARCHAR |  |
| `tax_name_hy` | VARCHAR |  |
| `tax_name_en` | VARCHAR |  |
| `tax_name_ru` | VARCHAR |  |
| `declared_amount` | DOUBLE |  |
| `declaration_date` | DATE |  |
| `declaration_date_raw` | VARCHAR |  |
| `assessed_amount` | DOUBLE |  |
| `inspection_date` | DATE |  |
| `inspection_date_raw` | VARCHAR |  |
| `inspection_act` | VARCHAR |  |
| `paid_amount` | DOUBLE |  |
| `refunded_amount` | DOUBLE |  |
| `notes_hy` | VARCHAR |  |
| `notes_en` | VARCHAR |  |
| `notes_ru` | VARCHAR |  |
| `reference_year` | INTEGER |  |
| `taxpayer_tin` | VARCHAR |  |
| `taxpayer_name_hy` | VARCHAR |  |
| `taxpayer_name_en` | VARCHAR |  |
| `url` | VARCHAR |  |
| `is_preferred_edition` | BOOLEAN |  |
| `sheet_state` | VARCHAR |  |

### `v_registry_entry` (view, 217,675 rows)

Registry lists with trilingual family names and the title of the source list, which tells the three deregistration lists apart.

| column | type | description |
|---|---|---|
| `entry_id` | VARCHAR |  |
| `file_id` | VARCHAR |  |
| `family` | VARCHAR |  |
| `family_hy` | VARCHAR |  |
| `family_en` | VARCHAR |  |
| `family_ru` | VARCHAR |  |
| `reference_year` | INTEGER |  |
| `list_title_hy` | VARCHAR |  |
| `list_title_en` | VARCHAR |  |
| `list_title_ru` | VARCHAR |  |
| `url` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `row_num` | INTEGER |  |
| `sequence_no` | INTEGER |  |
| `taxpayer_tin` | VARCHAR |  |
| `taxpayer_name_hy` | VARCHAR |  |
| `legal_form_hy` | VARCHAR |  |
| `legal_form_en` | VARCHAR |  |
| `legal_form_ru` | VARCHAR |  |
| `registration_date` | DATE |  |
| `registration_date_raw` | VARCHAR |  |
| `registration_number` | VARCHAR |  |
| `address_hy` | VARCHAR |  |
| `address_en` | VARCHAR |  |
| `address_ru` | VARCHAR |  |
| `cash_register_registration_no` | VARCHAR |  |
| `cash_register_serial_no` | VARCHAR |  |
| `cash_register_model` | VARCHAR |  |
| `period_start` | DATE |  |
| `period_end` | DATE |  |

### `v_sector_tax_mix_check` (view, 16 rows)

Sector labels that look odd against the tax mix of the latest annual ranking. A cross-check for reviewers only: the tax mix is never the basis of a label.

| column | type | description |
|---|---|---|
| `taxpayer_tin` | VARCHAR |  |
| `taxpayer_name_hy` | VARCHAR |  |
| `reference_year` | INTEGER |  |
| `rank_no` | INTEGER |  |
| `total_1000_amd` | DOUBLE |  |
| `excise_share` | DOUBLE |  |
| `customs_share` | DOUBLE |  |
| `nace_section` | VARCHAR |  |
| `nace_division` | VARCHAR |  |
| `basis` | VARCHAR |  |
| `reason` | VARCHAR |  |

### `v_sources` (view, 160 rows)

Complete source inventory with trilingual family and document labels.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `family` | VARCHAR |  |
| `family_hy` | VARCHAR |  |
| `family_en` | VARCHAR |  |
| `family_ru` | VARCHAR |  |
| `reference_year` | INTEGER |  |
| `reference_month` | INTEGER |  |
| `is_archive` | BOOLEAN |  |
| `is_recalculated` | BOOLEAN |  |
| `source_langs` | VARCHAR |  |
| `original_filename` | VARCHAR |  |
| `url` | VARCHAR |  |
| `size_bytes` | BIGINT |  |
| `sha256` | VARCHAR |  |
| `title_hy` | VARCHAR |  |
| `title_en` | VARCHAR |  |
| `title_ru` | VARCHAR |  |
| `n_sheets` | BIGINT |  |
| `n_cells` | HUGEINT |  |
| `parsed_rows` | HUGEINT |  |
| `source_kind` | VARCHAR |  |
| `ext` | VARCHAR |  |
| `listed_year` | INTEGER |  |
| `uploaded_at` | TIMESTAMP WITH TIME ZONE |  |
| `n_editions` | BIGINT |  |
| `is_preferred_edition` | BOOLEAN | TRUE for the preferred workbook of a period, FALSE for a superseded edition, NULL for families without periodic editions. |
| `is_listed` | BOOLEAN |  |
| `delisted_at` | TIMESTAMP WITH TIME ZONE |  |

### `v_summary_observation` (view, 188 rows)

Trilingual long-format summary statistics with units and source-cell lineage.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `row_num` | INTEGER |  |
| `col_num` | INTEGER |  |
| `family` | VARCHAR |  |
| `category_hy` | VARCHAR |  |
| `category_en` | VARCHAR |  |
| `category_ru` | VARCHAR |  |
| `group_hy` | VARCHAR |  |
| `group_en` | VARCHAR |  |
| `group_ru` | VARCHAR |  |
| `measure_hy` | VARCHAR |  |
| `measure_en` | VARCHAR |  |
| `measure_ru` | VARCHAR |  |
| `unit_code` | VARCHAR |  |
| `value` | DOUBLE |  |
| `reference_year` | INTEGER |  |
| `reference_month` | INTEGER |  |
| `url` | VARCHAR |  |
| `family_hy` | VARCHAR |  |
| `family_en` | VARCHAR |  |
| `family_ru` | VARCHAR |  |
| `unit_hy` | VARCHAR |  |
| `unit_en` | VARCHAR |  |
| `unit_ru` | VARCHAR |  |

### `v_taxpayer` (view, 42,055 rows)

Taxpayer dimension keyed by TIN: canonical Armenian name with the generated English and Russian names and NACE sector. Names and sectors are reference data, not SRC data, and cover only the taxpayers of the reference files.

| column | type | description |
|---|---|---|
| `taxpayer_tin` | VARCHAR |  |
| `name_hy` | VARCHAR |  |
| `name_en` | VARCHAR |  |
| `name_ru` | VARCHAR |  |
| `name_method` | VARCHAR |  |
| `name_source_url` | VARCHAR |  |
| `name_reviewed` | BOOLEAN |  |
| `n_spellings` | INTEGER |  |
| `n_entries` | INTEGER |  |
| `first_year` | INTEGER |  |
| `last_year` | INTEGER |  |
| `in_major_ranking` | BOOLEAN |  |
| `nace_section` | VARCHAR |  |
| `nace_division` | VARCHAR |  |
| `sector_hy` | VARCHAR |  |
| `sector_en` | VARCHAR |  |
| `sector_ru` | VARCHAR |  |
| `sector_basis` | VARCHAR |  |
| `sector_confidence` | VARCHAR |  |
| `sector_source_url` | VARCHAR |  |
| `sector_reviewed` | BOOLEAN |  |
| `display_en` | VARCHAR |  |
| `display_ru` | VARCHAR |  |
