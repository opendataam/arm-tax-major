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
    source_kind VARCHAR NOT NULL,
    source_order INTEGER NOT NULL,
    page_heading VARCHAR,
    listed_year INTEGER,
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
    uploaded_at TIMESTAMPTZ,
    downloaded_at TIMESTAMPTZ,
    local_path VARCHAR NOT NULL,
    is_listed BOOLEAN NOT NULL,
    delisted_at TIMESTAMPTZ
);
COMMENT ON TABLE meta_file IS 'Every downloadable workbook or document with provenance, reporting period, edition, size and SHA-256.';
COMMENT ON COLUMN meta_file.source_kind IS 'description_link: an anchor in the section HTML; attachment: an entry of the section''s structured files[] block.';
COMMENT ON COLUMN meta_file.source_order IS 'Position among the anchors or attachments of the section, in page order.';
COMMENT ON COLUMN meta_file.page_heading IS 'Armenian period heading printed above a description link, exactly as published; NULL for attachments.';
COMMENT ON COLUMN meta_file.listed_year IS 'Year named in page_heading. It differs from reference_year when SRC lists a file under another period.';
COMMENT ON COLUMN meta_file.reference_year IS 'Reporting year taken from the link title or the file name, not from the page heading.';
COMMENT ON COLUMN meta_file.is_listed IS 'FALSE when SRC no longer links the file: the record and the downloaded copy are kept from an earlier snapshot.';
COMMENT ON COLUMN meta_file.delisted_at IS 'Time of the catalogue run that first found the link missing; NULL while the file is listed.';
COMMENT ON COLUMN meta_file.uploaded_at IS 'Upload time decoded from the uniqid suffix SRC appends to stored file names; a hint, not an official publication date.';
COMMENT ON COLUMN meta_file.ext IS 'File extension. xlsx/xlsm/xls workbooks are parsed; other documents such as pdf are only catalogued and checksummed.';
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
COMMENT ON COLUMN meta_sheet.parse_status IS 'parsed: normalized by a domain parser; raw_only: no parser for the family yet, cells are available in raw_cell only.';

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
    number_format VARCHAR,
    PRIMARY KEY (file_id, sheet_index, row_num, col_num)
);
COMMENT ON TABLE raw_cell IS 'Every non-empty XLSX/XLS cell: cached value, formula, value type, number format and source coordinates. Fonts, colours, borders, column widths and comments are not stored.';
COMMENT ON COLUMN raw_cell.cell_type IS 'Value type in one vocabulary for XLSX and XLS: text, number, date, boolean, error or empty (a formula without a cached value). A date is a serial number in value_number whose number format displays it as a date or time.';
COMMENT ON COLUMN raw_cell.value_number IS 'Numeric value; for cell_type date the Excel serial number (days since 1899-12-30).';
COMMENT ON COLUMN raw_cell.formula IS 'Formula text of an XLSX cell; legacy XLS formulas are not available, only their cached values.';
COMMENT ON COLUMN raw_cell.number_format IS 'Excel number-format code of the cell, for example #,##0.0 or dd/mm/yyyy; null for the General format.';

CREATE TABLE raw_merged_range (
    file_id VARCHAR NOT NULL,
    sheet_index INTEGER NOT NULL,
    range_ref VARCHAR NOT NULL,
    first_row INTEGER NOT NULL,
    first_col INTEGER NOT NULL,
    last_row INTEGER NOT NULL,
    last_col INTEGER NOT NULL,
    PRIMARY KEY (file_id, sheet_index, range_ref)
);
COMMENT ON TABLE raw_merged_range IS 'Merged cell ranges of every worksheet; the value of a merged range is stored in raw_cell at its top-left cell.';
COMMENT ON COLUMN raw_merged_range.range_ref IS 'Range in A1 notation, for example A1:M1.';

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

CREATE TABLE dim_sector (
    nace_section VARCHAR PRIMARY KEY,
    name_hy VARCHAR NOT NULL,
    name_en VARCHAR NOT NULL,
    name_ru VARCHAR NOT NULL,
    first_division INTEGER NOT NULL,
    last_division INTEGER NOT NULL
);
COMMENT ON TABLE dim_sector IS 'Sections of NACE Rev. 2, the classification of economic activities used by Armstat, with trilingual titles. Curated in the code, not published by SRC.';
COMMENT ON COLUMN dim_sector.first_division IS 'First two-digit NACE division of the section.';
COMMENT ON COLUMN dim_sector.last_division IS 'Last two-digit NACE division of the section.';

CREATE TABLE dim_taxpayer (
    taxpayer_tin VARCHAR PRIMARY KEY,
    name_hy VARCHAR NOT NULL,
    n_spellings INTEGER NOT NULL,
    n_entries INTEGER NOT NULL,
    first_year INTEGER,
    last_year INTEGER,
    in_major_ranking BOOLEAN NOT NULL
);
COMMENT ON TABLE dim_taxpayer IS 'One row per TIN of list_entry. SRC prints the same taxpayer under several spellings (quotation marks, legal form, renames), so a taxpayer is identified by TIN and never by its name.';
COMMENT ON COLUMN dim_taxpayer.name_hy IS 'Canonical Armenian name: the spelling of the latest period; within a period a major-taxpayer ranking and its preferred edition win.';
COMMENT ON COLUMN dim_taxpayer.n_spellings IS 'Number of distinct spellings published for the TIN; they are listed in dim_taxpayer_name.';
COMMENT ON COLUMN dim_taxpayer.in_major_ranking IS 'TRUE when the TIN appears in a preferred edition of a first-1000 major-taxpayer ranking (v_major_taxpayer_latest).';

CREATE TABLE dim_taxpayer_name (
    taxpayer_tin VARCHAR NOT NULL,
    name_hy VARCHAR NOT NULL,
    n_entries INTEGER NOT NULL,
    first_year INTEGER,
    last_year INTEGER,
    is_canonical BOOLEAN NOT NULL,
    PRIMARY KEY (taxpayer_tin, name_hy)
);
COMMENT ON TABLE dim_taxpayer_name IS 'Every spelling of a taxpayer name published in list_entry, with the years it was used; is_canonical marks the one copied to dim_taxpayer.';

CREATE TABLE reference_taxpayer_name (
    taxpayer_tin VARCHAR PRIMARY KEY,
    name_hy VARCHAR,
    name_en VARCHAR NOT NULL,
    name_ru VARCHAR NOT NULL,
    method VARCHAR NOT NULL,
    source_url VARCHAR,
    reviewed BOOLEAN NOT NULL DEFAULT FALSE,
    note VARCHAR
);
COMMENT ON TABLE reference_taxpayer_name IS 'English and Russian taxpayer names loaded from data/reference/taxpayer_names.csv. Generated reference data, not published by SRC; a row is not human-reviewed unless reviewed is true.';
COMMENT ON COLUMN reference_taxpayer_name.name_hy IS 'Armenian spelling the row was written for; dim_taxpayer.name_hy is the current canonical spelling.';
COMMENT ON COLUMN reference_taxpayer_name.method IS 'official: printed by the State Register of Legal Entities, the Central Bank licence lists or another authoritative source named in source_url; known_brand: a Latin brand restored from its phonetic Armenian spelling; translated: a meaningful Armenian phrase; transliterated: a personal or coined name. When the two languages differ, the weaker method is recorded and note explains.';
COMMENT ON COLUMN reference_taxpayer_name.source_url IS 'Page that prints the name; always filled for method official.';
COMMENT ON COLUMN reference_taxpayer_name.reviewed IS 'True only when a person has checked the row and set the flag in the CSV file. No generator sets it.';

CREATE TABLE reference_taxpayer_sector (
    taxpayer_tin VARCHAR PRIMARY KEY,
    nace_section VARCHAR,
    nace_division VARCHAR,
    basis VARCHAR NOT NULL,
    source_url VARCHAR,
    confidence VARCHAR,
    reviewed BOOLEAN NOT NULL DEFAULT FALSE,
    note VARCHAR
);
COMMENT ON TABLE reference_taxpayer_sector IS 'Main economic activity of a taxpayer loaded from data/reference/taxpayer_sectors.csv. Generated reference data: SRC publishes no industry; a row is not human-reviewed unless reviewed is true.';
COMMENT ON COLUMN reference_taxpayer_sector.nace_section IS 'NACE Rev. 2 section letter of the main activity; NULL when basis is unknown.';
COMMENT ON COLUMN reference_taxpayer_sector.nace_division IS 'Two-digit NACE Rev. 2 division, filled only where the evidence is firm.';
COMMENT ON COLUMN reference_taxpayer_sector.basis IS 'mining_register: the TIN files a mining report (mining_report); licence_register: an official licence list named in source_url; state_register: the activity code the company declared in the State Register of Legal Entities, quoted in note; name_keyword: an activity word in the name; web_source: the page in source_url; model_knowledge: general knowledge of the language model that drafted the row; unknown: no label.';
COMMENT ON COLUMN reference_taxpayer_sector.confidence IS 'high, medium or low; NULL when basis is unknown.';
COMMENT ON COLUMN reference_taxpayer_sector.reviewed IS 'True only when a person has checked the row and set the flag in the CSV file. No generator sets it.';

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
    taxpayer_status_hy VARCHAR,
    taxpayer_status_en VARCHAR,
    taxpayer_status_ru VARCHAR,
    legal_form_hy VARCHAR,
    legal_form_en VARCHAR,
    legal_form_ru VARCHAR,
    UNIQUE (file_id, sheet_index, row_num)
);
COMMENT ON COLUMN list_entry.taxpayer_status_hy IS 'Registration status column printed by a few workbooks (so far only the January-September 2018 ranking); null elsewhere.';
COMMENT ON COLUMN list_entry.legal_form_hy IS 'Organizational-legal form column printed by a few workbooks (so far only the January-September 2018 ranking); null elsewhere.';
COMMENT ON TABLE list_entry IS 'One taxpayer membership row from a major-taxpayer, annual threshold, compliance or serviced-taxpayer list.';
COMMENT ON COLUMN list_entry.taxpayer_name_hy IS 'Official taxpayer name as published. Proper names are deliberately not machine-translated.';
COMMENT ON COLUMN list_entry.taxpayer_tin IS 'Armenian taxpayer identification number stored as text; numeric XLS identifiers are left-padded to eight digits.';

CREATE TABLE registry_entry (
    entry_id VARCHAR PRIMARY KEY,
    file_id VARCHAR NOT NULL,
    sheet_index INTEGER NOT NULL,
    row_num INTEGER NOT NULL,
    family VARCHAR NOT NULL,
    reference_year INTEGER,
    sequence_no INTEGER,
    taxpayer_tin VARCHAR NOT NULL,
    taxpayer_name_hy VARCHAR,
    legal_form_hy VARCHAR,
    legal_form_en VARCHAR,
    legal_form_ru VARCHAR,
    registration_date DATE,
    registration_date_raw VARCHAR,
    registration_number VARCHAR,
    address_hy VARCHAR,
    address_en VARCHAR,
    address_ru VARCHAR,
    cash_register_registration_no VARCHAR,
    cash_register_serial_no VARCHAR,
    cash_register_model VARCHAR,
    period_start DATE,
    period_end DATE,
    UNIQUE (file_id, sheet_index, row_num)
);
COMMENT ON TABLE registry_entry IS 'One source row of a registry list published as an attachment: microenterprise declarations, taxpayers and cash registers subject to deregistration, taxpayers liquidated in 2017. A column is filled only for the families whose workbooks print it.';
COMMENT ON COLUMN registry_entry.sequence_no IS 'Row number printed by the source; null when the workbook has no numbering column.';
COMMENT ON COLUMN registry_entry.taxpayer_tin IS 'Armenian taxpayer identification number stored as text. A cash-register list repeats it once per device.';
COMMENT ON COLUMN registry_entry.taxpayer_name_hy IS 'Taxpayer name as published, including names of individual entrepreneurs. Proper names are deliberately not machine-translated.';
COMMENT ON COLUMN registry_entry.legal_form_hy IS 'Organizational-legal form as printed; absent from the 2025 microenterprise list and the 2017 liquidation list.';
COMMENT ON COLUMN registry_entry.registration_date IS 'State registration date parsed from registration_date_raw; printed only by the list of taxpayers with a non-conforming legal form.';
COMMENT ON COLUMN registry_entry.registration_number IS 'State registration number as printed. Where Excel stored it as a number, trailing zeros were already lost in the source.';
COMMENT ON COLUMN registry_entry.address_hy IS 'Location or place of residence as printed by the 2017 liquidation list.';
COMMENT ON COLUMN registry_entry.address_en IS 'Rule-based transliteration of address_hy computed at build time; it is not kept in the translation table.';
COMMENT ON COLUMN registry_entry.address_ru IS 'Rule-based transliteration of address_hy computed at build time; it is not kept in the translation table.';
COMMENT ON COLUMN registry_entry.cash_register_registration_no IS 'Registration number of the cash register (cash-register list only).';
COMMENT ON COLUMN registry_entry.cash_register_serial_no IS 'Factory number of the cash register; blank in some source rows.';
COMMENT ON COLUMN registry_entry.cash_register_model IS 'Cash register model as printed; a product name, not translated.';
COMMENT ON COLUMN registry_entry.period_start IS 'First day of microenterprise status (microenterprise lists only).';
COMMENT ON COLUMN registry_entry.period_end IS 'Last day of microenterprise status (microenterprise lists only).';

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
COMMENT ON TABLE translation IS 'Persistent Armenian-English-Russian translation memory. A translation is not human-reviewed unless reviewed is true.';
COMMENT ON COLUMN translation.method IS 'How each language was produced: manual_override (a row of overrides.csv, which has priority), google_*, mymemory_*, nllb600m_*, structured_title_*, structured_note_* or address_transliteration_*.';
COMMENT ON COLUMN translation.reviewed IS 'True only for a row of overrides.csv that a person marked as checked in its reviewed column. Being an override does not imply review.';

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

CREATE TABLE taxpayer_industry (
    taxpayer_tin VARCHAR NOT NULL,
    nace_code VARCHAR NOT NULL,
    is_primary BOOLEAN NOT NULL,
    source_url VARCHAR NOT NULL,
    PRIMARY KEY (taxpayer_tin, nace_code)
);
COMMENT ON TABLE taxpayer_industry IS 'Normalized many-to-many taxpayer–NACE relationship from Karg. is_primary identifies the first published code.';
