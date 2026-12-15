CREATE VIEW v_sources AS
SELECT f.file_id, f.family, d.name_hy AS family_hy, d.name_en AS family_en, d.name_ru AS family_ru,
       f.reference_year, f.reference_month, f.is_archive, f.is_recalculated, f.source_langs,
       f.original_filename, f.url, f.size_bytes, f.sha256, f.title_hy, f.title_en, f.title_ru,
       count(s.sheet_index) AS n_sheets, sum(s.n_cells) AS n_cells, sum(s.parsed_rows) AS parsed_rows
FROM meta_file f
JOIN dim_family d USING (family)
LEFT JOIN meta_sheet s USING (file_id)
GROUP BY ALL;
COMMENT ON VIEW v_sources IS 'Complete source inventory with trilingual family and document labels.';

CREATE VIEW v_list_entry AS
SELECT e.entry_id, e.file_id, f.family, d.name_hy AS family_hy, d.name_en AS family_en, d.name_ru AS family_ru,
       f.reference_year, f.reference_month, f.is_archive, f.is_recalculated, f.url,
       e.sheet_index, e.row_num, e.rank_no, e.taxpayer_tin, e.taxpayer_name_hy,
       l.name_hy AS location_hy, l.name_en AS location_en, l.name_ru AS location_ru,
       e.tax_office_hy, e.tax_office_en, e.tax_office_ru,
       t.name_en AS taxpayer_name_en, t.name_ru AS taxpayer_name_ru,
       t.nace_code, n.name_hy AS nace_name_hy, n.name_en AS nace_name_en, n.name_ru AS nace_name_ru,
       t.enrichment_status
FROM list_entry e
JOIN meta_file f USING (file_id)
JOIN dim_family d ON d.family = e.family
LEFT JOIN dim_location l USING (location_id)
LEFT JOIN dim_taxpayer t ON t.taxpayer_tin = e.taxpayer_tin
LEFT JOIN dim_nace n ON n.nace_code = t.nace_code;
COMMENT ON VIEW v_list_entry IS 'Trilingual taxpayer membership rows from major, annual and serviced-taxpayer lists.';

CREATE VIEW v_major_payment AS
SELECT e.entry_id, e.file_id, f.reference_year, f.reference_month, f.is_recalculated,
       e.sheet_index, e.row_num, p.col_num, e.rank_no, e.taxpayer_tin, e.taxpayer_name_hy,
       p.metric_code, m.name_hy AS metric_hy, m.name_en AS metric_en, m.name_ru AS metric_ru,
       p.value, p.unit_code, u.name_hy AS unit_hy, u.name_en AS unit_en, u.name_ru AS unit_ru,
       t.name_en AS taxpayer_name_en, t.name_ru AS taxpayer_name_ru,
       t.nace_code, n.name_hy AS nace_name_hy, n.name_en AS nace_name_en, n.name_ru AS nace_name_ru,
       t.enrichment_status
FROM major_payment p
JOIN list_entry e USING (entry_id)
JOIN meta_file f USING (file_id)
JOIN dim_major_metric m USING (metric_code)
JOIN dim_unit u ON u.unit_code = p.unit_code
LEFT JOIN dim_taxpayer t ON t.taxpayer_tin = e.taxpayer_tin
LEFT JOIN dim_nace n ON n.nace_code = t.nace_code;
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
       t.name_en AS taxpayer_name_en, t.name_ru AS taxpayer_name_ru,
       t.nace_code, n.name_hy AS nace_name_hy, n.name_en AS nace_name_en, n.name_ru AS nace_name_ru,
       t.enrichment_status
FROM list_entry e
JOIN meta_file f USING (file_id)
LEFT JOIN dim_location l USING (location_id)
JOIN payments p USING (entry_id)
LEFT JOIN dim_taxpayer t ON t.taxpayer_tin = e.taxpayer_tin
LEFT JOIN dim_nace n ON n.nace_code = t.nace_code
WHERE e.family = 'major_taxpayers';
COMMENT ON VIEW v_major_taxpayer IS 'One wide row per published major-taxpayer rank; all monetary columns retain the published thousand-AMD unit.';

CREATE VIEW v_major_taxpayer_latest AS
WITH preferred_files AS (
    SELECT file_id, reference_year, reference_month
    FROM (
        SELECT file_id, reference_year, reference_month,
               row_number() OVER (
                   PARTITION BY reference_year, reference_month
                   ORDER BY is_recalculated DESC, content_id DESC, source_order ASC, file_id
               ) AS edition_rank
        FROM meta_file
        WHERE family = 'major_taxpayers'
    )
    WHERE edition_rank = 1
)
SELECT v.*
FROM v_major_taxpayer v
JOIN preferred_files p USING (file_id, reference_year, reference_month);
COMMENT ON VIEW v_major_taxpayer_latest IS 'One complete preferred workbook edition per year-to-date period; recalculated editions take precedence and editions are never mixed.';

CREATE VIEW v_mining_export AS
SELECT x.*, f.url, f.title_hy AS source_title_hy, f.title_en AS source_title_en, f.title_ru AS source_title_ru,
       t.name_en AS taxpayer_name_en, t.name_ru AS taxpayer_name_ru,
       t.nace_code, n.name_hy AS nace_name_hy, n.name_en AS nace_name_en, n.name_ru AS nace_name_ru,
       t.enrichment_status
FROM mining_export x
JOIN meta_file f USING (file_id)
LEFT JOIN dim_taxpayer t ON t.taxpayer_tin = x.taxpayer_tin
LEFT JOIN dim_nace n ON n.nace_code = t.nace_code;
COMMENT ON VIEW v_mining_export IS 'Trilingual product-level mining exports with source provenance.';

CREATE VIEW v_mining_tax_payment AS
SELECT p.*, r.reference_year, r.taxpayer_tin, r.taxpayer_name_hy, coalesce(r.taxpayer_name_en, t.name_en) AS taxpayer_name_en,
       t.name_ru AS taxpayer_name_ru, t.nace_code,
       n.name_hy AS nace_name_hy, n.name_en AS nace_name_en, n.name_ru AS nace_name_ru,
       t.enrichment_status, f.url
FROM mining_tax_payment p
JOIN mining_report r USING (file_id, sheet_index)
JOIN meta_file f USING (file_id)
LEFT JOIN dim_taxpayer t ON t.taxpayer_tin = r.taxpayer_tin
LEFT JOIN dim_nace n ON n.nace_code = t.nace_code;
COMMENT ON VIEW v_mining_tax_payment IS 'Trilingual mining tax/payment rows joined to taxpayer identity; amounts are AMD.';

CREATE VIEW v_mining_state_duty AS
SELECT p.*, r.reference_year, r.taxpayer_tin, r.taxpayer_name_hy, coalesce(r.taxpayer_name_en, t.name_en) AS taxpayer_name_en,
       t.name_ru AS taxpayer_name_ru, t.nace_code,
       n.name_hy AS nace_name_hy, n.name_en AS nace_name_en, n.name_ru AS nace_name_ru,
       t.enrichment_status, f.url
FROM mining_state_duty p
JOIN mining_report r USING (file_id, sheet_index)
JOIN meta_file f USING (file_id)
LEFT JOIN dim_taxpayer t ON t.taxpayer_tin = r.taxpayer_tin
LEFT JOIN dim_nace n ON n.nace_code = t.nace_code;
COMMENT ON VIEW v_mining_state_duty IS 'Trilingual mining state-duty rows joined to taxpayer identity; amounts are AMD.';

CREATE VIEW v_inspection_event AS
SELECT e.*, f.url, f.reference_month,
       t.name_en AS taxpayer_name_en, t.name_ru AS taxpayer_name_ru,
       t.nace_code, n.name_hy AS nace_name_hy, n.name_en AS nace_name_en, n.name_ru AS nace_name_ru,
       t.enrichment_status
FROM inspection_event e
JOIN meta_file f USING (file_id)
LEFT JOIN dim_taxpayer t ON t.taxpayer_tin = e.taxpayer_tin
LEFT JOIN dim_nace n ON n.nace_code = t.nace_code;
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

CREATE VIEW v_taxpayer AS
SELECT t.taxpayer_tin, t.name_hy AS taxpayer_name_hy, t.name_en AS taxpayer_name_en, t.name_ru AS taxpayer_name_ru,
       t.nace_code, n.name_hy AS nace_name_hy, n.name_en AS nace_name_en, n.name_ru AS nace_name_ru,
       t.enrichment_status, t.enrichment_source, t.source_url, t.enriched_at
FROM dim_taxpayer t
LEFT JOIN dim_nace n ON n.nace_code = t.nace_code;
COMMENT ON VIEW v_taxpayer IS 'Canonical taxpayer dimension with trilingual names, primary NACE and explicit enrichment coverage.';

CREATE VIEW v_taxpayer_industry AS
SELECT i.taxpayer_tin, t.name_hy AS taxpayer_name_hy, t.name_en AS taxpayer_name_en, t.name_ru AS taxpayer_name_ru,
       i.nace_code, n.section_code, n.name_hy AS nace_name_hy, n.name_en AS nace_name_en, n.name_ru AS nace_name_ru,
       i.is_primary, i.source_url, k.status AS enrichment_status, k.fetched_at
FROM taxpayer_industry i
JOIN karg_company k USING (taxpayer_tin)
JOIN dim_taxpayer t USING (taxpayer_tin)
JOIN dim_nace n ON n.nace_code = i.nace_code;
COMMENT ON VIEW v_taxpayer_industry IS 'Normalized taxpayer–NACE links with trilingual company and industry names and Karg provenance.';
