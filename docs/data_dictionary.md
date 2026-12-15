# Data dictionary

Generated from DuckDB catalog comments by `make docs`; do not edit manually. Localized schema overviews are in [English](en/database.md), [Armenian](hy/database.md) and [Russian](ru/database.md).

## Metadata and provenance

### `meta_file` (table, 101 rows)

Every downloadable workbook with provenance, reporting period, edition, size and SHA-256.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `content_id` | INTEGER |  |
| `source_order` | INTEGER |  |
| `source_langs` | VARCHAR | Comma-separated website languages that linked the file. All current source workbooks are Armenian. |
| `url` | VARCHAR |  |
| `source_path` | VARCHAR |  |
| `original_filename` | VARCHAR |  |
| `ext` | VARCHAR |  |
| `family` | VARCHAR |  |
| `reference_year` | INTEGER |  |
| `reference_month` | INTEGER | Last month covered by a year-to-date publication; December for annual lists, NULL where not applicable. |
| `is_archive` | BOOLEAN |  |
| `is_recalculated` | BOOLEAN |  |
| `title_hy` | VARCHAR |  |
| `title_en` | VARCHAR |  |
| `title_ru` | VARCHAR |  |
| `size_bytes` | BIGINT |  |
| `sha256` | VARCHAR |  |
| `downloaded_at` | TIMESTAMP WITH TIME ZONE |  |
| `local_path` | VARCHAR |  |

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

### `meta_sheet` (table, 258 rows)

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
| `parse_status` | VARCHAR |  |

## Dimensions

### `dim_family` (table, 12 rows)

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

### `dim_nace` (table, 10 rows)

NACE codes discovered during Karg enrichment with Armenian, English and Russian source labels.

| column | type | description |
|---|---|---|
| `nace_code` | VARCHAR |  |
| `section_code` | VARCHAR |  |
| `name_hy` | VARCHAR |  |
| `name_en` | VARCHAR |  |
| `name_ru` | VARCHAR |  |

### `dim_taxpayer` (table, 45,546 rows)

One canonical row per taxpayer across all domains. HY is the latest published name; EN/RU and NACE come from Karg when available.

| column | type | description |
|---|---|---|
| `taxpayer_tin` | VARCHAR |  |
| `name_hy` | VARCHAR |  |
| `name_en` | VARCHAR |  |
| `name_ru` | VARCHAR |  |
| `nace_code` | VARCHAR | Primary NACE code from Karg; additional codes are normalized in taxpayer_industry. |
| `enrichment_status` | VARCHAR | enriched \| names_only \| partial \| error \| deferred. Deferred means full-registry enrichment has not been run yet, not that the taxpayer has no industry. |
| `enrichment_source` | VARCHAR |  |
| `source_url` | VARCHAR |  |
| `enriched_at` | TIMESTAMP WITH TIME ZONE |  |

### `dim_unit` (table, 5 rows)

Published units of measure. Numeric values are stored without scaling.

| column | type | description |
|---|---|---|
| `unit_code` | VARCHAR |  |
| `name_hy` | VARCHAR |  |
| `name_en` | VARCHAR |  |
| `name_ru` | VARCHAR |  |

## Lossless source cells

### `raw_cell` (table, 1,074,670 rows)

Lossless dump of every non-empty XLSX/XLS cell, including cached values, formulas and source coordinates.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `row_num` | INTEGER |  |
| `col_num` | INTEGER |  |
| `cell_ref` | VARCHAR |  |
| `cell_type` | VARCHAR |  |
| `value_text` | VARCHAR |  |
| `value_number` | DOUBLE |  |
| `value_bool` | BOOLEAN |  |
| `formula` | VARCHAR |  |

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

### `source_note` (table, 7,817 rows)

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

## Karg enrichment

### `karg_company` (table, 12 rows)

Source-specific enrichment snapshot from karg.am for major-taxpayer TINs, with trilingual names, NACE, page hashes and fetch status.

| column | type | description |
|---|---|---|
| `taxpayer_tin` | VARCHAR |  |
| `name_hy` | VARCHAR |  |
| `name_en` | VARCHAR |  |
| `name_ru` | VARCHAR |  |
| `nace_code` | VARCHAR |  |
| `nace_name_hy` | VARCHAR |  |
| `nace_name_en` | VARCHAR |  |
| `nace_name_ru` | VARCHAR |  |
| `nace_codes_json` | VARCHAR |  |
| `source_url_hy` | VARCHAR |  |
| `source_url_en` | VARCHAR |  |
| `source_url_ru` | VARCHAR |  |
| `fetched_at` | TIMESTAMP WITH TIME ZONE |  |
| `hy_sha256` | VARCHAR |  |
| `en_sha256` | VARCHAR |  |
| `ru_sha256` | VARCHAR |  |
| `status` | VARCHAR |  |
| `errors_json` | VARCHAR |  |

## Taxpayer and industry

### `taxpayer_industry` (table, 12 rows)

Normalized many-to-many taxpayer–NACE relationship from Karg. is_primary identifies the first published code.

| column | type | description |
|---|---|---|
| `taxpayer_tin` | VARCHAR |  |
| `nace_code` | VARCHAR |  |
| `is_primary` | BOOLEAN |  |
| `source_url` | VARCHAR |  |

## Translations

### `translation` (table, 2,008 rows)

Persistent Armenian-English-Russian translation memory. Machine translations are not marked as human-reviewed.

| column | type | description |
|---|---|---|
| `text_id` | VARCHAR |  |
| `hy` | VARCHAR |  |
| `en` | VARCHAR |  |
| `ru` | VARCHAR |  |
| `method` | VARCHAR |  |
| `reviewed` | BOOLEAN |  |

## Data quality

### `qc_summary` (table, 24 rows)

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
| `taxpayer_name_en` | VARCHAR |  |
| `taxpayer_name_ru` | VARCHAR |  |
| `nace_code` | VARCHAR |  |
| `nace_name_hy` | VARCHAR |  |
| `nace_name_en` | VARCHAR |  |
| `nace_name_ru` | VARCHAR |  |
| `enrichment_status` | VARCHAR |  |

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
| `taxpayer_name_en` | VARCHAR |  |
| `taxpayer_name_ru` | VARCHAR |  |
| `nace_code` | VARCHAR |  |
| `nace_name_hy` | VARCHAR |  |
| `nace_name_en` | VARCHAR |  |
| `nace_name_ru` | VARCHAR |  |
| `enrichment_status` | VARCHAR |  |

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
| `taxpayer_name_en` | VARCHAR |  |
| `taxpayer_name_ru` | VARCHAR |  |
| `nace_code` | VARCHAR |  |
| `nace_name_hy` | VARCHAR |  |
| `nace_name_en` | VARCHAR |  |
| `nace_name_ru` | VARCHAR |  |
| `enrichment_status` | VARCHAR |  |

### `v_major_taxpayer` (view, 43,000 rows)

One wide row per published major-taxpayer rank; all monetary columns retain the published thousand-AMD unit.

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
| `nace_code` | VARCHAR |  |
| `nace_name_hy` | VARCHAR |  |
| `nace_name_en` | VARCHAR |  |
| `nace_name_ru` | VARCHAR |  |
| `enrichment_status` | VARCHAR |  |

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
| `nace_code` | VARCHAR |  |
| `nace_name_hy` | VARCHAR |  |
| `nace_name_en` | VARCHAR |  |
| `nace_name_ru` | VARCHAR |  |
| `enrichment_status` | VARCHAR |  |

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
| `taxpayer_name_en` | VARCHAR |  |
| `taxpayer_name_ru` | VARCHAR |  |
| `nace_code` | VARCHAR |  |
| `nace_name_hy` | VARCHAR |  |
| `nace_name_en` | VARCHAR |  |
| `nace_name_ru` | VARCHAR |  |
| `enrichment_status` | VARCHAR |  |

### `v_mining_state_duty` (view, 265 rows)

Trilingual mining state-duty rows joined to taxpayer identity; amounts are AMD.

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
| `taxpayer_name_ru` | VARCHAR |  |
| `nace_code` | VARCHAR |  |
| `nace_name_hy` | VARCHAR |  |
| `nace_name_en` | VARCHAR |  |
| `nace_name_ru` | VARCHAR |  |
| `enrichment_status` | VARCHAR |  |
| `url` | VARCHAR |  |

### `v_mining_tax_payment` (view, 6,479 rows)

Trilingual mining tax/payment rows joined to taxpayer identity; amounts are AMD.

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
| `taxpayer_name_ru` | VARCHAR |  |
| `nace_code` | VARCHAR |  |
| `nace_name_hy` | VARCHAR |  |
| `nace_name_en` | VARCHAR |  |
| `nace_name_ru` | VARCHAR |  |
| `enrichment_status` | VARCHAR |  |
| `url` | VARCHAR |  |

### `v_sources` (view, 101 rows)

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

### `v_taxpayer` (view, 45,546 rows)

Canonical taxpayer dimension with trilingual names, primary NACE and explicit enrichment coverage.

| column | type | description |
|---|---|---|
| `taxpayer_tin` | VARCHAR |  |
| `taxpayer_name_hy` | VARCHAR |  |
| `taxpayer_name_en` | VARCHAR |  |
| `taxpayer_name_ru` | VARCHAR |  |
| `nace_code` | VARCHAR |  |
| `nace_name_hy` | VARCHAR |  |
| `nace_name_en` | VARCHAR |  |
| `nace_name_ru` | VARCHAR |  |
| `enrichment_status` | VARCHAR |  |
| `enrichment_source` | VARCHAR |  |
| `source_url` | VARCHAR |  |
| `enriched_at` | TIMESTAMP WITH TIME ZONE |  |

### `v_taxpayer_industry` (view, 12 rows)

Normalized taxpayer–NACE links with trilingual company and industry names and Karg provenance.

| column | type | description |
|---|---|---|
| `taxpayer_tin` | VARCHAR |  |
| `taxpayer_name_hy` | VARCHAR |  |
| `taxpayer_name_en` | VARCHAR |  |
| `taxpayer_name_ru` | VARCHAR |  |
| `nace_code` | VARCHAR |  |
| `section_code` | VARCHAR |  |
| `nace_name_hy` | VARCHAR |  |
| `nace_name_en` | VARCHAR |  |
| `nace_name_ru` | VARCHAR |  |
| `is_primary` | BOOLEAN |  |
| `source_url` | VARCHAR |  |
| `enrichment_status` | VARCHAR |  |
| `fetched_at` | TIMESTAMP WITH TIME ZONE |  |
