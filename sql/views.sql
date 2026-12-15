CREATE VIEW v_file_edition AS
SELECT file_id, family, reference_year, reference_month,
       count(*) OVER (PARTITION BY family, reference_year, reference_month) AS n_editions,
       row_number() OVER (
           PARTITION BY family, reference_year, reference_month
           ORDER BY is_recalculated DESC,
                    (listed_year IS NULL OR listed_year = reference_year) DESC,
                    uploaded_at DESC NULLS LAST, content_id DESC, source_order ASC, file_id
       ) AS edition_rank
FROM meta_file
WHERE reference_year IS NOT NULL AND reference_month IS NOT NULL;
COMMENT ON VIEW v_file_edition IS 'Workbooks of periodic families (rankings, annual lists, mining) ranked within their family and period; edition_rank 1 is the preferred edition.';
COMMENT ON COLUMN v_file_edition.n_editions IS 'Number of workbooks published for the same family and period.';
COMMENT ON COLUMN v_file_edition.edition_rank IS 'Preference order: recalculated first, then listed under its own year, then the latest upload.';

CREATE VIEW v_sources AS
SELECT f.file_id, f.family, d.name_hy AS family_hy, d.name_en AS family_en, d.name_ru AS family_ru,
       f.reference_year, f.reference_month, f.is_archive, f.is_recalculated, f.source_langs,
       f.original_filename, f.url, f.size_bytes, f.sha256, f.title_hy, f.title_en, f.title_ru,
       count(s.sheet_index) AS n_sheets, sum(s.n_cells) AS n_cells, sum(s.parsed_rows) AS parsed_rows,
       f.source_kind, f.ext, f.listed_year, f.uploaded_at, e.n_editions, e.edition_rank = 1 AS is_preferred_edition,
       f.is_listed, f.delisted_at
FROM meta_file f
JOIN dim_family d USING (family)
LEFT JOIN meta_sheet s USING (file_id)
LEFT JOIN v_file_edition e USING (file_id)
GROUP BY ALL;
COMMENT ON VIEW v_sources IS 'Complete source inventory with trilingual family and document labels.';
COMMENT ON COLUMN v_sources.is_preferred_edition IS 'TRUE for the preferred workbook of a period, FALSE for a superseded edition, NULL for families without periodic editions.';

CREATE VIEW v_list_entry AS
SELECT e.entry_id, e.file_id, f.family, d.name_hy AS family_hy, d.name_en AS family_en, d.name_ru AS family_ru,
       f.reference_year, f.reference_month, f.is_archive, f.is_recalculated, f.url,
       e.sheet_index, e.row_num, e.rank_no, e.taxpayer_tin, e.taxpayer_name_hy,
       l.name_hy AS location_hy, l.name_en AS location_en, l.name_ru AS location_ru,
       e.tax_office_hy, e.tax_office_en, e.tax_office_ru,
       e.taxpayer_status_hy, e.taxpayer_status_en, e.taxpayer_status_ru,
       e.legal_form_hy, e.legal_form_en, e.legal_form_ru,
       k.name_en AS karg_name_en, k.name_ru AS karg_name_ru, k.nace_code AS karg_nace_code,
       kn.name_hy AS karg_nace_name_hy, kn.name_en AS karg_nace_name_en, kn.name_ru AS karg_nace_name_ru,
       k.status AS karg_enrichment_status
FROM list_entry e
JOIN meta_file f USING (file_id)
JOIN dim_family d ON d.family = e.family
LEFT JOIN dim_location l USING (location_id)
LEFT JOIN karg_company k ON k.taxpayer_tin = e.taxpayer_tin
LEFT JOIN dim_nace kn ON kn.nace_code = k.nace_code;
COMMENT ON VIEW v_list_entry IS 'Trilingual taxpayer membership rows from major, annual and serviced-taxpayer lists.';

CREATE VIEW v_registry_entry AS
SELECT e.entry_id, e.file_id, f.family, d.name_hy AS family_hy, d.name_en AS family_en, d.name_ru AS family_ru,
       f.reference_year, f.title_hy AS list_title_hy, f.title_en AS list_title_en, f.title_ru AS list_title_ru, f.url,
       e.sheet_index, e.row_num, e.sequence_no, e.taxpayer_tin, e.taxpayer_name_hy,
       e.legal_form_hy, e.legal_form_en, e.legal_form_ru,
       e.registration_date, e.registration_date_raw, e.registration_number,
       e.address_hy, e.address_en, e.address_ru,
       e.cash_register_registration_no, e.cash_register_serial_no, e.cash_register_model,
       e.period_start, e.period_end
FROM registry_entry e
JOIN meta_file f USING (file_id)
JOIN dim_family d ON d.family = e.family;
COMMENT ON VIEW v_registry_entry IS 'Registry lists with trilingual family names and the title of the source list, which tells the three deregistration lists apart.';

CREATE VIEW v_major_payment AS
SELECT e.entry_id, e.file_id, f.reference_year, f.reference_month, f.is_recalculated,
       e.sheet_index, e.row_num, p.col_num, e.rank_no, e.taxpayer_tin, e.taxpayer_name_hy,
       p.metric_code, m.name_hy AS metric_hy, m.name_en AS metric_en, m.name_ru AS metric_ru,
       p.value, p.unit_code, u.name_hy AS unit_hy, u.name_en AS unit_en, u.name_ru AS unit_ru,
       k.name_en AS karg_name_en, k.name_ru AS karg_name_ru, k.nace_code AS karg_nace_code,
       kn.name_hy AS karg_nace_name_hy, kn.name_en AS karg_nace_name_en, kn.name_ru AS karg_nace_name_ru,
       k.status AS karg_enrichment_status
FROM major_payment p
JOIN list_entry e USING (entry_id)
JOIN meta_file f USING (file_id)
JOIN dim_major_metric m USING (metric_code)
JOIN dim_unit u ON u.unit_code = p.unit_code
LEFT JOIN karg_company k ON k.taxpayer_tin = e.taxpayer_tin
LEFT JOIN dim_nace kn ON kn.nace_code = k.nace_code;
COMMENT ON VIEW v_major_payment IS 'Long-format major-taxpayer payments with trilingual metrics, units and source-cell lineage.';

CREATE VIEW v_major_taxpayer AS
WITH payments AS (
    SELECT entry_id,
           max(CASE WHEN metric_code = 'total' THEN value END) AS total_1000_amd,
           max(CASE WHEN metric_code = 'tax_authority' THEN value END) AS tax_authority_1000_amd,
           max(CASE WHEN metric_code = 'customs' THEN value END) AS customs_1000_amd,
           max(CASE WHEN metric_code = 'profit_tax' THEN value END) AS profit_tax_1000_amd,
           max(CASE WHEN metric_code = 'income_tax' THEN value END) AS income_tax_1000_amd,
           max(CASE WHEN metric_code = 'vat' THEN value END) AS vat_1000_amd,
           max(CASE WHEN metric_code = 'excise_tax' THEN value END) AS excise_tax_1000_amd,
           max(CASE WHEN metric_code = 'other_taxes' THEN value END) AS other_taxes_1000_amd,
           max(CASE WHEN metric_code = 'vat_excise_refund' THEN value END) AS vat_excise_refund_1000_amd
    FROM major_payment GROUP BY entry_id
)
SELECT e.entry_id, e.file_id, f.content_id, f.source_order, f.reference_year, f.reference_month,
       f.is_archive, f.is_recalculated, f.url, e.sheet_index, e.row_num, e.rank_no,
       e.taxpayer_tin, e.taxpayer_name_hy, l.name_hy AS location_hy, l.name_en AS location_en, l.name_ru AS location_ru,
       p.total_1000_amd, p.tax_authority_1000_amd, p.customs_1000_amd, p.profit_tax_1000_amd,
       p.income_tax_1000_amd, p.vat_1000_amd, p.excise_tax_1000_amd, p.other_taxes_1000_amd,
       p.vat_excise_refund_1000_amd,
       n.name_en AS taxpayer_name_en, n.name_ru AS taxpayer_name_ru, n.method AS taxpayer_name_method,
       s.nace_section, s.nace_division, d.name_hy AS sector_hy, d.name_en AS sector_en, d.name_ru AS sector_ru,
       s.basis AS sector_basis,
       k.name_en AS karg_name_en, k.name_ru AS karg_name_ru, k.nace_code AS karg_nace_code,
       kn.name_hy AS karg_nace_name_hy, kn.name_en AS karg_nace_name_en, kn.name_ru AS karg_nace_name_ru,
       k.status AS karg_enrichment_status
FROM list_entry e
JOIN meta_file f USING (file_id)
LEFT JOIN dim_location l USING (location_id)
JOIN payments p USING (entry_id)
LEFT JOIN reference_taxpayer_name n ON n.taxpayer_tin = e.taxpayer_tin
LEFT JOIN reference_taxpayer_sector s ON s.taxpayer_tin = e.taxpayer_tin
LEFT JOIN dim_sector d ON d.nace_section = s.nace_section
LEFT JOIN karg_company k ON k.taxpayer_tin = e.taxpayer_tin
LEFT JOIN dim_nace kn ON kn.nace_code = k.nace_code
WHERE e.family = 'major_taxpayers';
COMMENT ON VIEW v_major_taxpayer IS 'One wide row per published major-taxpayer rank; all monetary columns retain the published thousand-AMD unit. The English and Russian names and the sector are generated reference data keyed by TIN, not SRC data; they are NULL for taxpayers outside the reference files.';
COMMENT ON COLUMN v_major_taxpayer.taxpayer_name_en IS 'English name from reference_taxpayer_name; NULL when the TIN has no reference row.';
COMMENT ON COLUMN v_major_taxpayer.taxpayer_name_method IS 'How the English and Russian names were obtained: official, known_brand, translated or transliterated.';
COMMENT ON COLUMN v_major_taxpayer.nace_section IS 'NACE Rev. 2 section of the main activity from reference_taxpayer_sector; NULL when unknown or not classified.';
COMMENT ON COLUMN v_major_taxpayer.sector_basis IS 'Evidence behind the sector; unknown means the taxpayer was examined and deliberately left without a label.';

CREATE VIEW v_major_taxpayer_latest AS
SELECT v.*
FROM v_major_taxpayer v
JOIN v_file_edition p USING (file_id)
WHERE p.edition_rank = 1;
COMMENT ON VIEW v_major_taxpayer_latest IS 'One complete preferred workbook edition per year-to-date period; recalculated editions take precedence and editions are never mixed.';

CREATE VIEW v_taxpayer AS
SELECT t.taxpayer_tin, t.name_hy, n.name_en, n.name_ru, n.method AS name_method, n.source_url AS name_source_url,
       n.reviewed AS name_reviewed, t.n_spellings, t.n_entries, t.first_year, t.last_year, t.in_major_ranking,
       s.nace_section, s.nace_division, d.name_hy AS sector_hy, d.name_en AS sector_en, d.name_ru AS sector_ru,
       s.basis AS sector_basis, s.confidence AS sector_confidence, s.source_url AS sector_source_url,
       s.reviewed AS sector_reviewed,
       k.name_en AS karg_name_en, k.name_ru AS karg_name_ru, k.nace_code AS karg_nace_code,
       kn.name_hy AS karg_nace_name_hy, kn.name_en AS karg_nace_name_en, kn.name_ru AS karg_nace_name_ru,
       CASE
           WHEN k.taxpayer_tin IS NOT NULL THEN k.status
           WHEN t.taxpayer_tin IN (SELECT taxpayer_tin FROM list_entry WHERE family = 'major_taxpayers') THEN 'pending'
           ELSE 'deferred'
       END AS karg_enrichment_status,
       k.source_url_en AS karg_source_url, k.fetched_at AS karg_enriched_at
FROM dim_taxpayer t
LEFT JOIN reference_taxpayer_name n USING (taxpayer_tin)
LEFT JOIN reference_taxpayer_sector s USING (taxpayer_tin)
LEFT JOIN dim_sector d USING (nace_section)
LEFT JOIN karg_company k USING (taxpayer_tin)
LEFT JOIN dim_nace kn ON kn.nace_code = k.nace_code;
COMMENT ON VIEW v_taxpayer IS 'Taxpayer dimension keyed by TIN. Unprefixed names and sectors are generated reference data; karg_* fields are the independent source-backed Karg snapshot.';
COMMENT ON COLUMN v_taxpayer.karg_enrichment_status IS 'Karg status, pending for an uncollected ranking TIN, or deferred for a TIN outside the Karg ranking scope.';

CREATE VIEW v_taxpayer_industry AS
SELECT i.taxpayer_tin, t.name_hy, k.name_en AS karg_name_en, k.name_ru AS karg_name_ru,
       i.nace_code, n.section_code, n.name_hy AS nace_name_hy, n.name_en AS nace_name_en, n.name_ru AS nace_name_ru,
       i.is_primary, i.source_url, k.status AS enrichment_status, k.fetched_at
FROM taxpayer_industry i
JOIN karg_company k USING (taxpayer_tin)
JOIN dim_taxpayer t USING (taxpayer_tin)
JOIN dim_nace n ON n.nace_code = i.nace_code;
COMMENT ON VIEW v_taxpayer_industry IS 'Normalized taxpayer–NACE links from Karg with trilingual industry labels and source provenance.';

CREATE VIEW v_sector_tax_mix_check AS
WITH annual AS (
    SELECT taxpayer_tin, taxpayer_name_hy, reference_year, rank_no, total_1000_amd,
           coalesce(excise_tax_1000_amd, 0) / total_1000_amd AS excise_share,
           coalesce(customs_1000_amd, 0) / total_1000_amd AS customs_share
    FROM v_major_taxpayer_latest
    WHERE reference_month = 12 AND total_1000_amd > 0
      AND reference_year = (SELECT max(reference_year) FROM v_major_taxpayer_latest WHERE reference_month = 12)
), flagged AS (
    SELECT a.*, s.nace_section, s.nace_division, s.basis,
           CASE
               WHEN s.nace_section <> 'B' AND a.taxpayer_tin IN (SELECT taxpayer_tin FROM mining_report) THEN 'files a mining report but is not labelled as mining'
               WHEN a.excise_share >= 0.2 AND s.nace_section NOT IN ('C', 'G') THEN 'excise tax is 20% or more of payments, yet the label is neither manufacturing nor trade'
               WHEN a.customs_share >= 0.5 AND s.nace_section NOT IN ('B', 'C', 'G') THEN 'customs payments are 50% or more of payments, yet the label is neither mining, manufacturing nor trade'
           END AS reason
    FROM annual a JOIN reference_taxpayer_sector s USING (taxpayer_tin)
)
SELECT * FROM flagged WHERE reason IS NOT NULL;
COMMENT ON VIEW v_sector_tax_mix_check IS 'Sector labels that look odd against the tax mix of the latest annual ranking. A cross-check for reviewers only: the tax mix is never the basis of a label.';

CREATE VIEW v_mining_export AS
SELECT x.*, f.url, f.title_hy AS source_title_hy, f.title_en AS source_title_en, f.title_ru AS source_title_ru,
       k.name_en AS karg_name_en, k.name_ru AS karg_name_ru, k.nace_code AS karg_nace_code,
       kn.name_hy AS karg_nace_name_hy, kn.name_en AS karg_nace_name_en, kn.name_ru AS karg_nace_name_ru,
       k.status AS karg_enrichment_status
FROM mining_export x
JOIN meta_file f USING (file_id)
LEFT JOIN karg_company k ON k.taxpayer_tin = x.taxpayer_tin
LEFT JOIN dim_nace kn ON kn.nace_code = k.nace_code;
COMMENT ON VIEW v_mining_export IS 'Trilingual product-level mining exports with source provenance.';

CREATE VIEW v_mining_report AS
SELECT r.*, s.sheet_name, s.sheet_state, f.url, f.listed_year, f.uploaded_at,
       e.n_editions, e.edition_rank = 1 AS is_preferred_edition
FROM mining_report r
JOIN meta_sheet s USING (file_id, sheet_index)
JOIN meta_file f USING (file_id)
JOIN v_file_edition e USING (file_id);
COMMENT ON VIEW v_mining_report IS 'Mining taxpayer worksheets of every published edition, flagged with the preferred edition of each reporting year.';

CREATE VIEW v_mining_tax_payment AS
SELECT p.*, r.reference_year, r.taxpayer_tin, r.taxpayer_name_hy, r.taxpayer_name_en, f.url,
       e.edition_rank = 1 AS is_preferred_edition, s.sheet_state,
       k.name_en AS karg_name_en, k.name_ru AS karg_name_ru, k.nace_code AS karg_nace_code,
       kn.name_hy AS karg_nace_name_hy, kn.name_en AS karg_nace_name_en, kn.name_ru AS karg_nace_name_ru,
       k.status AS karg_enrichment_status
FROM mining_tax_payment p
JOIN mining_report r USING (file_id, sheet_index)
JOIN meta_sheet s USING (file_id, sheet_index)
JOIN meta_file f USING (file_id)
JOIN v_file_edition e USING (file_id)
LEFT JOIN karg_company k ON k.taxpayer_tin = r.taxpayer_tin
LEFT JOIN dim_nace kn ON kn.nace_code = k.nace_code;
COMMENT ON VIEW v_mining_tax_payment IS 'Trilingual mining tax/payment rows of every published edition; amounts are AMD. A year with two editions appears twice: filter is_preferred_edition or use v_mining_tax_payment_latest before summing.';

CREATE VIEW v_mining_tax_payment_latest AS
SELECT * FROM v_mining_tax_payment WHERE is_preferred_edition;
COMMENT ON VIEW v_mining_tax_payment_latest IS 'Mining tax/payment rows from one preferred workbook per reporting year; safe to aggregate by year.';

CREATE VIEW v_mining_state_duty AS
SELECT p.*, r.reference_year, r.taxpayer_tin, r.taxpayer_name_hy, r.taxpayer_name_en, f.url,
       e.edition_rank = 1 AS is_preferred_edition, s.sheet_state,
       k.name_en AS karg_name_en, k.name_ru AS karg_name_ru, k.nace_code AS karg_nace_code,
       kn.name_hy AS karg_nace_name_hy, kn.name_en AS karg_nace_name_en, kn.name_ru AS karg_nace_name_ru,
       k.status AS karg_enrichment_status
FROM mining_state_duty p
JOIN mining_report r USING (file_id, sheet_index)
JOIN meta_sheet s USING (file_id, sheet_index)
JOIN meta_file f USING (file_id)
JOIN v_file_edition e USING (file_id)
LEFT JOIN karg_company k ON k.taxpayer_tin = r.taxpayer_tin
LEFT JOIN dim_nace kn ON kn.nace_code = k.nace_code;
COMMENT ON VIEW v_mining_state_duty IS 'Trilingual mining state-duty rows of every published edition; amounts are AMD. Filter is_preferred_edition or use v_mining_state_duty_latest before summing.';

CREATE VIEW v_mining_state_duty_latest AS
SELECT * FROM v_mining_state_duty WHERE is_preferred_edition;
COMMENT ON VIEW v_mining_state_duty_latest IS 'Mining state-duty rows from one preferred workbook per reporting year; safe to aggregate by year.';

CREATE VIEW v_inspection_event AS
SELECT e.*, f.url, f.reference_month,
       k.name_en AS karg_name_en, k.name_ru AS karg_name_ru, k.nace_code AS karg_nace_code,
       kn.name_hy AS karg_nace_name_hy, kn.name_en AS karg_nace_name_en, kn.name_ru AS karg_nace_name_ru,
       k.status AS karg_enrichment_status
FROM inspection_event e
JOIN meta_file f USING (file_id)
LEFT JOIN karg_company k ON k.taxpayer_tin = e.taxpayer_tin
LEFT JOIN dim_nace kn ON kn.nace_code = k.nace_code;
COMMENT ON VIEW v_inspection_event IS 'Taxpayer-level inspection events with translated event types, legal forms and tax regimes.';

CREATE VIEW v_summary_observation AS
SELECT s.*, f.reference_year, f.reference_month, f.url,
       d.name_hy AS family_hy, d.name_en AS family_en, d.name_ru AS family_ru,
       u.name_hy AS unit_hy, u.name_en AS unit_en, u.name_ru AS unit_ru
FROM summary_observation s
JOIN meta_file f USING (file_id)
JOIN dim_family d ON d.family = s.family
JOIN dim_unit u USING (unit_code);
COMMENT ON VIEW v_summary_observation IS 'Trilingual long-format summary statistics with units and source-cell lineage.';
