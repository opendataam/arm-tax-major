CREATE TABLE meta_language (
    lang VARCHAR PRIMARY KEY,
    site_code VARCHAR NOT NULL,
    name_en VARCHAR NOT NULL,
    name_native VARCHAR NOT NULL
);
COMMENT ON TABLE meta_language IS 'Languages of the SRC website and the consolidated database.';

CREATE TABLE meta_page (
    lang VARCHAR PRIMARY KEY,
    menu_id INTEGER NOT NULL,
    url VARCHAR NOT NULL,
    title_hy VARCHAR,
    title_en VARCHAR,
    title_ru VARCHAR,
    fetched_at TIMESTAMPTZ NOT NULL,
    sha256 VARCHAR NOT NULL
);
COMMENT ON TABLE meta_page IS 'Armenian, English and Russian HTML snapshots of SRC menu 120.';

CREATE TABLE meta_section (
    content_id INTEGER PRIMARY KEY,
    menu_id INTEGER NOT NULL,
    parent_menu_id INTEGER,
    title_hy VARCHAR,
    title_en VARCHAR,
    title_ru VARCHAR,
    is_archive BOOLEAN NOT NULL,
    created_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ
);
COMMENT ON TABLE meta_section IS 'Content blocks embedded in window.menus on the SRC taxpayer information page.';

CREATE TABLE meta_file (
    file_id VARCHAR PRIMARY KEY,
    content_id INTEGER NOT NULL,
    source_order INTEGER NOT NULL,
    source_langs VARCHAR NOT NULL,
    url VARCHAR NOT NULL,
    source_path VARCHAR NOT NULL,
    original_filename VARCHAR NOT NULL,
    ext VARCHAR NOT NULL,
    family VARCHAR NOT NULL,
    reference_year INTEGER,
    reference_month INTEGER,
    is_archive BOOLEAN NOT NULL,
    is_recalculated BOOLEAN NOT NULL,
    title_hy VARCHAR,
    title_en VARCHAR,
    title_ru VARCHAR,
    size_bytes BIGINT,
    sha256 VARCHAR,
    downloaded_at TIMESTAMPTZ,
    local_path VARCHAR NOT NULL
);
COMMENT ON TABLE meta_file IS 'Every downloadable workbook with provenance, reporting period, edition, size and SHA-256.';
COMMENT ON COLUMN meta_file.reference_month IS 'Last month covered by a year-to-date publication; December for annual lists, NULL where not applicable.';
COMMENT ON COLUMN meta_file.source_langs IS 'Comma-separated website languages that linked the file. All current source workbooks are Armenian.';

CREATE TABLE meta_sheet (
    file_id VARCHAR NOT NULL,
    sheet_index INTEGER NOT NULL,
    sheet_name VARCHAR NOT NULL,
    sheet_state VARCHAR NOT NULL,
    sheet_type VARCHAR NOT NULL,
    title_hy VARCHAR,
    title_en VARCHAR,
    title_ru VARCHAR,
    source_rows INTEGER NOT NULL,
    n_cells INTEGER NOT NULL,
    numeric_cells INTEGER NOT NULL,
    parsed_rows INTEGER NOT NULL,
    target_table VARCHAR,
    parse_status VARCHAR NOT NULL,
    PRIMARY KEY (file_id, sheet_index)
);
COMMENT ON TABLE meta_sheet IS 'Every XLSX/XLS worksheet, its detected structure, cell counts and parsing result.';

CREATE TABLE raw_cell (
    file_id VARCHAR NOT NULL,
    sheet_index INTEGER NOT NULL,
    row_num INTEGER NOT NULL,
    col_num INTEGER NOT NULL,
    cell_ref VARCHAR NOT NULL,
    cell_type VARCHAR,
    value_text VARCHAR,
    value_number DOUBLE,
    value_bool BOOLEAN,
    formula VARCHAR,
    PRIMARY KEY (file_id, sheet_index, row_num, col_num)
);
COMMENT ON TABLE raw_cell IS 'Lossless dump of every non-empty XLSX/XLS cell, including cached values, formulas and source coordinates.';

CREATE TABLE dim_family (
    family VARCHAR PRIMARY KEY,
    name_hy VARCHAR NOT NULL,
    name_en VARCHAR NOT NULL,
    name_ru VARCHAR NOT NULL,
    description_en VARCHAR NOT NULL
);
COMMENT ON TABLE dim_family IS 'Logical publication families with curated trilingual names.';

CREATE TABLE dim_unit (
    unit_code VARCHAR PRIMARY KEY,
    name_hy VARCHAR NOT NULL,
    name_en VARCHAR NOT NULL,
    name_ru VARCHAR NOT NULL
);
COMMENT ON TABLE dim_unit IS 'Published units of measure. Numeric values are stored without scaling.';

CREATE TABLE dim_location (
    location_id VARCHAR PRIMARY KEY,
    name_hy VARCHAR NOT NULL,
    name_en VARCHAR,
    name_ru VARCHAR
);
COMMENT ON TABLE dim_location IS 'Locations exactly as printed in taxpayer lists, with English and Russian translations.';

CREATE TABLE dim_major_metric (
    metric_code VARCHAR PRIMARY KEY,
    source_col INTEGER NOT NULL,
    name_hy VARCHAR NOT NULL,
    name_en VARCHAR NOT NULL,
    name_ru VARCHAR NOT NULL,
    unit_code VARCHAR NOT NULL
);
COMMENT ON TABLE dim_major_metric IS 'Tax payment measures in the first-1000-major-taxpayer workbooks.';

CREATE TABLE list_entry (
    entry_id VARCHAR PRIMARY KEY,
    file_id VARCHAR NOT NULL,
    sheet_index INTEGER NOT NULL,
    row_num INTEGER NOT NULL,
    family VARCHAR NOT NULL,
    reference_year INTEGER,
    reference_month INTEGER,
    rank_no INTEGER,
    taxpayer_tin VARCHAR NOT NULL,
    taxpayer_name_hy VARCHAR NOT NULL,
    location_id VARCHAR,
    tax_office_hy VARCHAR,
    tax_office_en VARCHAR,
    tax_office_ru VARCHAR,
    UNIQUE (file_id, sheet_index, row_num)
);
COMMENT ON TABLE list_entry IS 'One taxpayer membership row from a major-taxpayer, annual threshold, compliance or serviced-taxpayer list.';
COMMENT ON COLUMN list_entry.taxpayer_name_hy IS 'Official taxpayer name as published. Proper names are deliberately not machine-translated.';
COMMENT ON COLUMN list_entry.taxpayer_tin IS 'Armenian taxpayer identification number stored as text; numeric XLS identifiers are left-padded to eight digits.';

CREATE TABLE major_payment (
    entry_id VARCHAR NOT NULL,
    metric_code VARCHAR NOT NULL,
    col_num INTEGER NOT NULL,
    value DOUBLE NOT NULL,
    unit_code VARCHAR NOT NULL,
    PRIMARY KEY (entry_id, metric_code)
);
COMMENT ON TABLE major_payment IS 'Long-format tax payments for each major-taxpayer list entry. One row represents one published numeric cell.';
COMMENT ON COLUMN major_payment.unit_code IS 'All current major-taxpayer amounts use thousand_amd.';

CREATE TABLE mining_export (
    file_id VARCHAR NOT NULL,
    sheet_index INTEGER NOT NULL,
    row_num INTEGER NOT NULL,
    reference_year INTEGER NOT NULL,
    product_hy VARCHAR NOT NULL,
    product_en VARCHAR,
    product_ru VARCHAR,
    product_code VARCHAR,
    taxpayer_tin VARCHAR NOT NULL,
    taxpayer_name_hy VARCHAR NOT NULL,
    unit_hy VARCHAR,
    unit_en VARCHAR,
    unit_ru VARCHAR,
    volume DOUBLE,
    customs_value DOUBLE,
    unit_code VARCHAR,
    countries_raw_hy VARCHAR,
    notes_hy VARCHAR,
    notes_en VARCHAR,
    notes_ru VARCHAR,
    PRIMARY KEY (file_id, sheet_index, row_num)
);
COMMENT ON TABLE mining_export IS 'One exported product row for a mining taxpayer; volume retains its published unit and customs value uses thousand AMD.';
COMMENT ON COLUMN mining_export.unit_code IS 'Unit for customs_value: thousand_amd. Volume units are described by unit_hy/en/ru.';

CREATE TABLE mining_export_country (
    file_id VARCHAR NOT NULL,
    sheet_index INTEGER NOT NULL,
    row_num INTEGER NOT NULL,
    country_seq INTEGER NOT NULL,
    country_hy VARCHAR NOT NULL,
    country_en VARCHAR,
    country_ru VARCHAR,
    PRIMARY KEY (file_id, sheet_index, row_num, country_seq)
);
COMMENT ON TABLE mining_export_country IS 'Destination countries split from the published comma-separated export list.';

CREATE TABLE mining_report (
    file_id VARCHAR NOT NULL,
    sheet_index INTEGER NOT NULL,
    reference_year INTEGER NOT NULL,
    taxpayer_tin VARCHAR NOT NULL,
    taxpayer_name_hy VARCHAR,
    taxpayer_name_en VARCHAR,
    PRIMARY KEY (file_id, sheet_index)
);
COMMENT ON TABLE mining_report IS 'Taxpayer identity from one worksheet of an annual mining payments workbook. English names are source-supplied, not generated.';

CREATE TABLE mining_tax_payment (
    file_id VARCHAR NOT NULL,
    sheet_index INTEGER NOT NULL,
    row_num INTEGER NOT NULL,
    tax_code VARCHAR,
    tax_name_hy VARCHAR,
    tax_name_en VARCHAR,
    tax_name_ru VARCHAR,
    declared_amount DOUBLE,
    declaration_date DATE,
    declaration_date_raw VARCHAR,
    assessed_amount DOUBLE,
    inspection_date DATE,
    inspection_date_raw VARCHAR,
    inspection_act VARCHAR,
    paid_amount DOUBLE,
    refunded_amount DOUBLE,
    notes_hy VARCHAR,
    notes_en VARCHAR,
    notes_ru VARCHAR,
    PRIMARY KEY (file_id, sheet_index, row_num)
);
COMMENT ON TABLE mining_tax_payment IS 'One non-placeholder source row from the taxes and payments section of a mining report; monetary fields are AMD.';
COMMENT ON COLUMN mining_tax_payment.tax_name_hy IS 'Tax name filled down onto continuation rows within the same source tax block.';
COMMENT ON COLUMN mining_tax_payment.declaration_date_raw IS 'Original date/number/text retained because some cells contain only a year or non-standard date text.';

CREATE TABLE mining_state_duty (
    file_id VARCHAR NOT NULL,
    sheet_index INTEGER NOT NULL,
    row_num INTEGER NOT NULL,
    duty_code VARCHAR,
    duty_name_hy VARCHAR,
    duty_name_en VARCHAR,
    duty_name_ru VARCHAR,
    permit_number VARCHAR,
    duty_rate DOUBLE,
    calculated_amount DOUBLE,
    paid_amount DOUBLE,
    notes_hy VARCHAR,
    notes_en VARCHAR,
    notes_ru VARCHAR,
    PRIMARY KEY (file_id, sheet_index, row_num)
);
COMMENT ON TABLE mining_state_duty IS 'One non-placeholder source row from the state duties section of a mining report; monetary fields are AMD.';

CREATE TABLE inspection_event (
    file_id VARCHAR NOT NULL,
    sheet_index INTEGER NOT NULL,
    row_num INTEGER NOT NULL,
    reference_year INTEGER NOT NULL,
    event_type_hy VARCHAR NOT NULL,
    event_type_en VARCHAR,
    event_type_ru VARCHAR,
    rank_no INTEGER,
    taxpayer_tin VARCHAR,
    taxpayer_name_hy VARCHAR,
    legal_form_hy VARCHAR,
    legal_form_en VARCHAR,
    legal_form_ru VARCHAR,
    event_date DATE,
    event_date_raw VARCHAR,
    result_amount DOUBLE,
    tax_regime_hy VARCHAR,
    tax_regime_en VARCHAR,
    tax_regime_ru VARCHAR,
    PRIMARY KEY (file_id, sheet_index, row_num)
);
COMMENT ON TABLE inspection_event IS 'One taxpayer-level completed inspection/study row from the two legacy quarterly workbooks; result_amount is AMD.';

CREATE TABLE summary_observation (
    file_id VARCHAR NOT NULL,
    sheet_index INTEGER NOT NULL,
    row_num INTEGER NOT NULL,
    col_num INTEGER NOT NULL,
    family VARCHAR NOT NULL,
    category_hy VARCHAR,
    category_en VARCHAR,
    category_ru VARCHAR,
    group_hy VARCHAR,
    group_en VARCHAR,
    group_ru VARCHAR,
    measure_hy VARCHAR NOT NULL,
    measure_en VARCHAR,
    measure_ru VARCHAR,
    unit_code VARCHAR NOT NULL,
    value DOUBLE NOT NULL,
    PRIMARY KEY (file_id, sheet_index, row_num, col_num)
);
COMMENT ON TABLE summary_observation IS 'Long-format numeric cells from inspection summary sheets and the electronic-reporting statistical note.';

CREATE TABLE source_note (
    file_id VARCHAR NOT NULL,
    sheet_index INTEGER NOT NULL,
    row_num INTEGER NOT NULL,
    col_num INTEGER NOT NULL,
    note_type VARCHAR NOT NULL,
    note_hy VARCHAR NOT NULL,
    note_en VARCHAR,
    note_ru VARCHAR,
    PRIMARY KEY (file_id, sheet_index, row_num, col_num)
);
COMMENT ON TABLE source_note IS 'Trilingual titles, table headers, methodology and explanatory notes. Taxpayer proper names are excluded.';

CREATE TABLE translation (
    text_id VARCHAR PRIMARY KEY,
    hy VARCHAR NOT NULL UNIQUE,
    en VARCHAR,
    ru VARCHAR,
    method VARCHAR,
    reviewed BOOLEAN NOT NULL DEFAULT FALSE
);
COMMENT ON TABLE translation IS 'Persistent Armenian-English-Russian translation memory. Machine translations are not marked as human-reviewed.';

CREATE TABLE qc_unmapped_numeric_cell (
    file_id VARCHAR NOT NULL,
    sheet_index INTEGER NOT NULL,
    row_num INTEGER NOT NULL,
    col_num INTEGER NOT NULL,
    value DOUBLE NOT NULL,
    reason VARCHAR NOT NULL,
    PRIMARY KEY (file_id, sheet_index, row_num, col_num)
);
COMMENT ON TABLE qc_unmapped_numeric_cell IS 'Numeric cells not consumed by a domain parser, including unlabeled auxiliary formulas. Non-formula non-zero values fail the build.';

CREATE TABLE qc_summary (
    check_name VARCHAR PRIMARY KEY,
    status VARCHAR NOT NULL,
    details VARCHAR
);
COMMENT ON TABLE qc_summary IS 'Data quality checks executed during every build.';

CREATE TABLE karg_company (
    taxpayer_tin VARCHAR PRIMARY KEY,
    name_hy VARCHAR,
    name_en VARCHAR,
    name_ru VARCHAR,
    nace_code VARCHAR,
    nace_name_hy VARCHAR,
    nace_name_en VARCHAR,
    nace_name_ru VARCHAR,
    nace_codes_json VARCHAR,
    source_url_hy VARCHAR,
    nace_hy_source_url VARCHAR,
    source_url_en VARCHAR,
    source_url_ru VARCHAR,
    fetched_at TIMESTAMPTZ NOT NULL,
    hy_sha256 VARCHAR,
    en_sha256 VARCHAR,
    ru_sha256 VARCHAR,
    status VARCHAR NOT NULL,
    errors_json VARCHAR NOT NULL
);
COMMENT ON TABLE karg_company IS 'Source-specific enrichment snapshot from karg.am for major-taxpayer TINs, with trilingual names, NACE, page hashes and fetch status.';

CREATE TABLE dim_nace (
    nace_code VARCHAR PRIMARY KEY,
    section_code VARCHAR NOT NULL,
    name_hy VARCHAR,
    name_en VARCHAR,
    name_ru VARCHAR
);
COMMENT ON TABLE dim_nace IS 'NACE codes discovered during Karg enrichment with Armenian, English and Russian source labels.';

CREATE TABLE dim_taxpayer (
    taxpayer_tin VARCHAR PRIMARY KEY,
    name_hy VARCHAR NOT NULL,
    name_en VARCHAR,
    name_ru VARCHAR,
    nace_code VARCHAR,
    enrichment_status VARCHAR NOT NULL,
    enrichment_source VARCHAR,
    source_url VARCHAR,
    enriched_at TIMESTAMPTZ
);
COMMENT ON TABLE dim_taxpayer IS 'One canonical row per taxpayer across all domains. HY is the latest published name; EN/RU and NACE come from Karg when available.';
COMMENT ON COLUMN dim_taxpayer.enrichment_status IS 'enriched | names_only | partial | error | deferred. Deferred means full-registry enrichment has not been run yet, not that the taxpayer has no industry.';
COMMENT ON COLUMN dim_taxpayer.nace_code IS 'Primary NACE code from Karg; additional codes are normalized in taxpayer_industry.';

CREATE TABLE taxpayer_industry (
    taxpayer_tin VARCHAR NOT NULL,
    nace_code VARCHAR NOT NULL,
    is_primary BOOLEAN NOT NULL,
    source_url VARCHAR NOT NULL,
    PRIMARY KEY (taxpayer_tin, nace_code)
);
COMMENT ON TABLE taxpayer_industry IS 'Normalized many-to-many taxpayer–NACE relationship from Karg. is_primary identifies the first published code.';
