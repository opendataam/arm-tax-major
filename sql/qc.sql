INSERT INTO qc_summary
SELECT 'source_files', CASE WHEN count(*) > 0 THEN 'OK' ELSE 'ERROR' END, count(*) || ' files'
FROM meta_file;

INSERT INTO qc_summary
SELECT 'source_sheets', CASE WHEN count(*) > 0 THEN 'OK' ELSE 'ERROR' END, count(*) || ' sheets'
FROM meta_sheet;

INSERT INTO qc_summary
SELECT 'raw_cells', CASE WHEN count(*) > 0 THEN 'OK' ELSE 'ERROR' END, count(*) || ' non-empty cells'
FROM raw_cell;

INSERT INTO qc_summary
SELECT 'list_entries', CASE WHEN count(*) > 0 THEN 'OK' ELSE 'ERROR' END, count(*) || ' rows'
FROM list_entry;

INSERT INTO qc_summary
SELECT 'major_entry_count',
       CASE WHEN (SELECT count(*) FROM list_entry WHERE family = 'major_taxpayers') =
                 (SELECT count(*) * 1000 FROM meta_file WHERE family = 'major_taxpayers') THEN 'OK' ELSE 'ERROR' END,
       (SELECT count(*) FROM list_entry WHERE family = 'major_taxpayers') || ' entries; expected 1000 per major-taxpayer file';

INSERT INTO qc_summary
WITH ranked AS (
    SELECT file_id, count(*) AS n, min(rank_no) AS min_rank, max(rank_no) AS max_rank, count(DISTINCT rank_no) AS distinct_ranks
    FROM list_entry WHERE family = 'major_taxpayers' GROUP BY file_id
)
SELECT 'major_rank_sequences', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'ERROR' END,
       count(*) || ' files with invalid rank sequences'
FROM ranked WHERE n <> 1000 OR min_rank <> 1 OR max_rank <> 1000 OR distinct_ranks <> 1000;

INSERT INTO qc_summary
SELECT 'major_duplicate_tin', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'ERROR' END,
       count(*) || ' duplicate file/TIN pairs'
FROM (
    SELECT file_id, taxpayer_tin FROM v_major_taxpayer GROUP BY ALL HAVING count(*) > 1
);

INSERT INTO qc_summary
WITH periods AS (
    SELECT reference_year, reference_month, count(*) AS n, count(DISTINCT file_id) AS n_files
    FROM v_major_taxpayer_latest GROUP BY reference_year, reference_month
)
SELECT 'major_latest_editions', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'ERROR' END,
       count(*) || ' periods not containing exactly 1000 rows from one preferred workbook'
FROM periods WHERE n <> 1000 OR n_files <> 1;

INSERT INTO qc_summary
SELECT 'taxpayer_tin_format', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'ERROR' END,
       count(*) || ' invalid list-entry TINs'
FROM list_entry WHERE NOT regexp_matches(taxpayer_tin, '^[0-9]{8}$');

INSERT INTO qc_summary
WITH balances AS (
    SELECT abs(total_1000_amd - coalesce(tax_authority_1000_amd, 0) - coalesce(customs_1000_amd, 0)) AS difference
    FROM v_major_taxpayer WHERE total_1000_amd IS NOT NULL
)
SELECT 'major_total_balance', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'WARN' END,
       count(*) || ' rows differ by more than 0.05 thousand AMD; published values are retained'
FROM balances WHERE difference > 0.05;

INSERT INTO qc_summary
SELECT 'mining_report_sheets',
       CASE WHEN (SELECT count(*) FROM mining_report) = (SELECT count(*) FROM meta_file f JOIN meta_sheet s USING (file_id) WHERE family = 'mining_payments')
            THEN 'OK' ELSE 'ERROR' END,
       (SELECT count(*) FROM mining_report) || ' parsed mining taxpayer worksheets';

INSERT INTO qc_summary
SELECT 'unmapped_nonzero_numeric', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'ERROR' END,
       count(*) || ' non-zero numeric cells not mapped by parsers'
FROM qc_unmapped_numeric_cell WHERE value <> 0 AND reason <> 'auxiliary_formula';

INSERT INTO qc_summary
SELECT 'unmapped_zero_numeric', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'WARN' END,
       count(*) || ' zero numeric cells not mapped by parsers'
FROM qc_unmapped_numeric_cell WHERE value = 0 AND reason <> 'auxiliary_formula';

INSERT INTO qc_summary
SELECT 'unmapped_auxiliary_formulas', 'OK', count(*) || ' unlabeled helper formulas retained only in raw_cell'
FROM qc_unmapped_numeric_cell WHERE reason = 'auxiliary_formula';

INSERT INTO qc_summary
SELECT 'translation_coverage',
       CASE WHEN count(*) = 0 THEN 'OK' ELSE 'WARN' END,
       count(*) || ' required source texts missing English or Russian translation'
FROM (
    SELECT hy FROM translation WHERE en IS NULL OR ru IS NULL
    UNION ALL
    SELECT note_hy FROM source_note
    WHERE NOT EXISTS (SELECT 1 FROM translation t WHERE t.hy = source_note.note_hy)
);

INSERT INTO qc_summary
WITH missing AS (
    SELECT count(*) AS n FROM meta_file WHERE title_hy IS NOT NULL AND (title_en IS NULL OR title_ru IS NULL)
    UNION ALL SELECT count(*) FROM meta_section WHERE title_hy IS NOT NULL AND (title_en IS NULL OR title_ru IS NULL)
    UNION ALL SELECT count(*) FROM meta_sheet WHERE title_hy IS NOT NULL AND (title_en IS NULL OR title_ru IS NULL)
    UNION ALL SELECT count(*) FROM dim_location WHERE name_en IS NULL OR name_ru IS NULL
    UNION ALL SELECT count(*) FROM list_entry WHERE tax_office_hy IS NOT NULL AND (tax_office_en IS NULL OR tax_office_ru IS NULL)
    UNION ALL SELECT count(*) FROM mining_export WHERE product_hy IS NOT NULL AND (product_en IS NULL OR product_ru IS NULL)
    UNION ALL SELECT count(*) FROM mining_export WHERE unit_hy IS NOT NULL AND (unit_en IS NULL OR unit_ru IS NULL)
    UNION ALL SELECT count(*) FROM mining_export WHERE notes_hy IS NOT NULL AND (notes_en IS NULL OR notes_ru IS NULL)
    UNION ALL SELECT count(*) FROM mining_export_country WHERE country_en IS NULL OR country_ru IS NULL
    UNION ALL SELECT count(*) FROM mining_tax_payment WHERE tax_name_hy IS NOT NULL AND (tax_name_en IS NULL OR tax_name_ru IS NULL)
    UNION ALL SELECT count(*) FROM mining_tax_payment WHERE notes_hy IS NOT NULL AND (notes_en IS NULL OR notes_ru IS NULL)
    UNION ALL SELECT count(*) FROM mining_state_duty WHERE duty_name_hy IS NOT NULL AND (duty_name_en IS NULL OR duty_name_ru IS NULL)
    UNION ALL SELECT count(*) FROM mining_state_duty WHERE notes_hy IS NOT NULL AND (notes_en IS NULL OR notes_ru IS NULL)
    UNION ALL SELECT count(*) FROM inspection_event WHERE event_type_hy IS NOT NULL AND (event_type_en IS NULL OR event_type_ru IS NULL)
    UNION ALL SELECT count(*) FROM inspection_event WHERE legal_form_hy IS NOT NULL AND (legal_form_en IS NULL OR legal_form_ru IS NULL)
    UNION ALL SELECT count(*) FROM inspection_event WHERE tax_regime_hy IS NOT NULL AND (tax_regime_en IS NULL OR tax_regime_ru IS NULL)
    UNION ALL SELECT count(*) FROM summary_observation WHERE category_hy IS NOT NULL AND (category_en IS NULL OR category_ru IS NULL)
    UNION ALL SELECT count(*) FROM summary_observation WHERE group_hy IS NOT NULL AND (group_en IS NULL OR group_ru IS NULL)
    UNION ALL SELECT count(*) FROM summary_observation WHERE measure_hy IS NOT NULL AND (measure_en IS NULL OR measure_ru IS NULL)
    UNION ALL SELECT count(*) FROM source_note WHERE note_en IS NULL OR note_ru IS NULL
)
SELECT 'translation_field_coverage', CASE WHEN sum(n) = 0 THEN 'OK' ELSE 'WARN' END,
       sum(n) || ' populated trilingual fields missing English or Russian values'
FROM missing;

INSERT INTO qc_summary
SELECT 'export_country_split', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'ERROR' END,
       count(*) || ' unsplit Netherlands/China source artifacts'
FROM mining_export_country WHERE country_hy = 'Նիդերլանդներ Չինաստան';

INSERT INTO qc_summary
WITH expected AS (
    SELECT DISTINCT taxpayer_tin FROM list_entry
    UNION SELECT DISTINCT taxpayer_tin FROM mining_report
    UNION SELECT DISTINCT taxpayer_tin FROM mining_export
    UNION SELECT DISTINCT taxpayer_tin FROM inspection_event
)
SELECT 'taxpayer_dimension', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'ERROR' END,
       count(*) || ' taxpayers missing from dim_taxpayer'
FROM expected WHERE taxpayer_tin NOT IN (SELECT taxpayer_tin FROM dim_taxpayer);

INSERT INTO qc_summary
SELECT 'karg_fetch_errors', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'ERROR' END,
       count(*) || ' Karg records with partial/error status'
FROM karg_company WHERE status IN ('partial', 'error');

INSERT INTO qc_summary
SELECT 'major_name_enrichment', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'WARN' END,
       count(DISTINCT e.taxpayer_tin) || ' major-taxpayer TINs missing EN or RU names'
FROM list_entry e
LEFT JOIN dim_taxpayer t USING (taxpayer_tin)
WHERE e.family = 'major_taxpayers' AND (t.name_en IS NULL OR t.name_ru IS NULL);

INSERT INTO qc_summary
SELECT 'major_nace_coverage', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'WARN' END,
       count(DISTINCT e.taxpayer_tin) || ' major-taxpayer TINs missing primary NACE'
FROM list_entry e
LEFT JOIN dim_taxpayer t USING (taxpayer_tin)
WHERE e.family = 'major_taxpayers' AND t.nace_code IS NULL;

INSERT INTO qc_summary
SELECT 'nace_referential_integrity', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'ERROR' END,
       count(*) || ' taxpayer_industry rows without a dim_nace code'
FROM taxpayer_industry i LEFT JOIN dim_nace n USING (nace_code) WHERE n.nace_code IS NULL;

INSERT INTO qc_summary
SELECT 'nace_label_coverage', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'WARN' END,
       count(*) || ' NACE codes missing a trilingual label'
FROM dim_nace WHERE name_hy IS NULL OR name_en IS NULL OR name_ru IS NULL;

INSERT INTO qc_summary
SELECT 'deferred_taxpayers', 'OK', count(*) || ' non-major taxpayers intentionally left for a later full-registry enrichment'
FROM dim_taxpayer WHERE enrichment_status = 'deferred';
