INSERT INTO qc_summary
SELECT 'source_files', CASE WHEN count(*) > 0 THEN 'OK' ELSE 'ERROR' END, count(*) || ' files'
FROM meta_file;

INSERT INTO qc_summary
SELECT 'source_documents', 'OK', count(*) || ' catalogued non-workbook documents (not parsed)'
FROM meta_file WHERE ext NOT IN ('xlsx', 'xlsm', 'xls');

INSERT INTO qc_summary
SELECT 'delisted_files', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'WARN' END,
       count(*) || ' files no longer listed by SRC and kept from an earlier snapshot'
           || coalesce(' (' || string_agg(file_id, ', ' ORDER BY file_id) || ')', '')
FROM meta_file WHERE NOT is_listed;

INSERT INTO qc_summary
SELECT 'unparsed_sheets', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'WARN' END,
       count(*) || ' worksheets without a domain parser, available in raw_cell only'
           || coalesce(' (' || string_agg(DISTINCT f.family, ', ' ORDER BY f.family) || ')', '')
FROM meta_sheet s JOIN meta_file f USING (file_id) WHERE s.parse_status <> 'parsed';

INSERT INTO qc_summary
SELECT 'source_sheets', CASE WHEN count(*) > 0 THEN 'OK' ELSE 'ERROR' END, count(*) || ' sheets'
FROM meta_sheet;

INSERT INTO qc_summary
SELECT 'raw_cells', CASE WHEN count(*) > 0 THEN 'OK' ELSE 'ERROR' END, count(*) || ' non-empty cells'
FROM raw_cell;

INSERT INTO qc_summary
SELECT 'raw_cell_types', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'ERROR' END,
       count(*) || ' source cells with a value type outside text/number/date/boolean/error/empty'
FROM raw_cell WHERE cell_type IS NULL OR cell_type NOT IN ('text', 'number', 'date', 'boolean', 'error', 'empty');

INSERT INTO qc_summary
SELECT 'hidden_sheets', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'WARN' END,
       count(*) || ' hidden worksheets loaded like visible ones'
           || coalesce(' (' || string_agg(file_id || ' #' || sheet_index || ' ' || sheet_name, ', ' ORDER BY file_id, sheet_index) || ')', '')
           || '; filter on sheet_state to leave them out'
FROM meta_sheet WHERE sheet_state <> 'visible';

INSERT INTO qc_summary
SELECT 'list_entries', CASE WHEN count(*) > 0 THEN 'OK' ELSE 'ERROR' END, count(*) || ' rows'
FROM list_entry;

INSERT INTO qc_summary
SELECT 'registry_entries', CASE WHEN count(*) > 0 THEN 'OK' ELSE 'ERROR' END,
       count(*) || ' rows from ' || count(DISTINCT file_id) || ' registry workbooks'
FROM registry_entry;

INSERT INTO qc_summary
WITH numbered AS (
    SELECT file_id, sheet_index, count(*) AS n, min(sequence_no) AS first_no, max(sequence_no) AS last_no,
           count(DISTINCT sequence_no) AS distinct_no
    FROM registry_entry WHERE sequence_no IS NOT NULL GROUP BY ALL
)
SELECT 'registry_sequences', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'WARN' END,
       count(*) || ' registry worksheets whose printed row numbers are not a complete 1..n sequence'
FROM numbered WHERE first_no <> 1 OR last_no <> n OR distinct_no <> n;

INSERT INTO qc_summary
SELECT 'registry_periods', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'WARN' END,
       count(*) || ' microenterprise rows whose period ends before it starts or lies outside the year of the list'
FROM registry_entry
WHERE family = 'microenterprise'
  AND (period_start IS NULL OR period_end IS NULL OR period_end < period_start
       OR year(period_start) <> reference_year OR year(period_end) <> reference_year);

INSERT INTO qc_summary
WITH repeated AS (
    SELECT file_id, sheet_index, taxpayer_tin FROM registry_entry
    WHERE family <> 'cash_register_deregistration'
    GROUP BY ALL HAVING count(*) > 1
)
SELECT 'registry_repeated_tin', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'WARN' END,
       count(*) || ' taxpayers printed more than once in one registry list (cash-register lists have one row per device and are not counted)'
FROM repeated;

INSERT INTO qc_summary
SELECT 'registry_address_script', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'WARN' END,
       count(*) || ' registry addresses whose English or Russian transliteration is missing or still contains Armenian letters'
FROM registry_entry
WHERE address_hy IS NOT NULL
  AND (address_en IS NULL OR address_ru IS NULL OR regexp_matches(address_en, '[Ա-֏]') OR regexp_matches(address_ru, '[Ա-֏]'));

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
WITH periods AS (
    SELECT DISTINCT family, reference_year, reference_month, n_editions
    FROM v_file_edition WHERE family <> 'major_taxpayers' AND n_editions > 1
)
SELECT 'annual_period_editions', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'WARN' END,
       count(*) || ' annual periods published in more than one workbook'
           || coalesce(' (' || string_agg(family || ' ' || reference_year, ', ' ORDER BY family, reference_year) || ')', '')
           || '; aggregate through is_preferred_edition or the *_latest views'
FROM periods;

INSERT INTO qc_summary
SELECT 'listed_year_mismatch', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'WARN' END,
       count(*) || ' periodic files listed by SRC under the heading of another year'
           || coalesce(' (' || string_agg(file_id || ': ' || family || ' ' || reference_year || ' under ' || listed_year, ', ' ORDER BY file_id) || ')', '')
FROM meta_file
WHERE reference_month IS NOT NULL AND listed_year IS NOT NULL AND listed_year <> reference_year;

INSERT INTO qc_summary
WITH years AS (
    SELECT reference_year, count(DISTINCT file_id) AS n_files
    FROM (SELECT reference_year, file_id FROM v_mining_tax_payment_latest
          UNION ALL SELECT reference_year, file_id FROM v_mining_state_duty_latest)
    GROUP BY reference_year
)
SELECT 'mining_latest_editions', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'ERROR' END,
       count(*) || ' reporting years drawing preferred mining rows from more than one workbook'
FROM years WHERE n_files <> 1;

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
    UNION ALL SELECT count(*) FROM list_entry WHERE taxpayer_status_hy IS NOT NULL AND (taxpayer_status_en IS NULL OR taxpayer_status_ru IS NULL)
    UNION ALL SELECT count(*) FROM list_entry WHERE legal_form_hy IS NOT NULL AND (legal_form_en IS NULL OR legal_form_ru IS NULL)
    UNION ALL SELECT count(*) FROM registry_entry WHERE legal_form_hy IS NOT NULL AND (legal_form_en IS NULL OR legal_form_ru IS NULL)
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
SELECT 'translation_source_script', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'WARN' END,
       count(*) || ' English or Russian translations still containing Armenian letters'
FROM translation WHERE regexp_matches(en, '[Ա-֏]') OR regexp_matches(ru, '[Ա-֏]');

INSERT INTO qc_summary
SELECT 'export_country_split', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'ERROR' END,
       count(*) || ' unsplit Netherlands/China source artifacts'
FROM mining_export_country WHERE country_hy = 'Նիդերլանդներ Չինաստան';

INSERT INTO qc_summary
SELECT 'taxpayer_dimension',
       CASE WHEN count(*) > 0 AND count(*) = (SELECT count(DISTINCT taxpayer_tin) FROM list_entry) THEN 'OK' ELSE 'ERROR' END,
       count(*) || ' taxpayers keyed by TIN; ' || count(*) FILTER (WHERE n_spellings > 1)
           || ' are published under more than one spelling; ' || count(*) FILTER (WHERE in_major_ranking) || ' appear in the rankings'
FROM dim_taxpayer;

INSERT INTO qc_summary
SELECT 'reference_unknown_tin', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'ERROR' END,
       count(*) || ' rows of the reference name and sector files whose TIN is in no taxpayer list'
           || coalesce(' (' || string_agg(DISTINCT taxpayer_tin, ', ' ORDER BY taxpayer_tin) || ')', '')
FROM (SELECT taxpayer_tin FROM reference_taxpayer_name UNION ALL SELECT taxpayer_tin FROM reference_taxpayer_sector) r
WHERE NOT EXISTS (SELECT 1 FROM dim_taxpayer t WHERE t.taxpayer_tin = r.taxpayer_tin);

INSERT INTO qc_summary
SELECT 'reference_name_script', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'ERROR' END,
       count(*) || ' reference names that are empty, still contain Armenian letters or put Cyrillic letters in the English name'
           || coalesce(' (' || string_agg(taxpayer_tin, ', ' ORDER BY taxpayer_tin) || ')', '')
FROM reference_taxpayer_name
WHERE trim(name_en) = '' OR trim(name_ru) = '' OR regexp_matches(name_en, '[Ա-֏]') OR regexp_matches(name_ru, '[Ա-֏]')
   OR regexp_matches(name_en, '[А-Яа-яЁё]');

INSERT INTO qc_summary
SELECT 'reference_name_display', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'ERROR' END,
       count(*) || ' display names that are only a legal form, repeat one or use the wrong script'
           || coalesce(' (' || string_agg(taxpayer_tin, ', ' ORDER BY taxpayer_tin) || ')', '')
FROM reference_taxpayer_name
WHERE regexp_matches(display_en || ' | ' || display_ru, '[Ա-֏]') OR regexp_matches(display_en, '[А-Яа-яЁё]')
   OR regexp_matches(display_en, '^(LLC|CJSC|OJSC|SNCO|CNCO|Fund|State Body|STATE BODY|FCBR)?$')
   OR regexp_matches(display_ru, '^(ООО|ЗАО|ОАО|ГНКО|МНО|Фонд|Государственный орган|ГОСУДАРСТВЕННЫЙ ОРГАН|ИКОТ)?$')
   OR regexp_matches(display_en, '(LLC LLC|CJSC CJSC|OJSC OJSC|SNCO SNCO|(?i:foundation fund|fund fund))$')
   OR regexp_matches(display_ru, '(ООО ООО|ЗАО ЗАО|ОАО ОАО|ГНКО ГНКО|(?i:фонд фонд))$');

INSERT INTO qc_summary
SELECT 'reference_name_spelling', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'WARN' END,
       count(*) || ' reference names written for an Armenian spelling that SRC has not published for that TIN'
FROM reference_taxpayer_name r
WHERE r.name_hy IS NOT NULL
  AND NOT EXISTS (SELECT 1 FROM dim_taxpayer_name n WHERE n.taxpayer_tin = r.taxpayer_tin AND n.name_hy = r.name_hy);

INSERT INTO qc_summary
SELECT 'reference_sector_codes', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'ERROR' END,
       count(*) || ' sector rows with a section outside NACE Rev. 2, a division outside its section, an unknown sector that carries a code, or a mining_register basis for a TIN without a mining report'
           || coalesce(' (' || string_agg(s.taxpayer_tin, ', ' ORDER BY s.taxpayer_tin) || ')', '')
FROM reference_taxpayer_sector s
LEFT JOIN dim_sector d USING (nace_section)
WHERE (s.basis = 'unknown') <> (s.nace_section IS NULL)
   OR (s.nace_section IS NOT NULL AND d.nace_section IS NULL)
   OR (s.nace_division IS NOT NULL AND (d.nace_section IS NULL OR NOT regexp_matches(s.nace_division, '^[0-9]{2}$')
       OR NOT CAST(s.nace_division AS INTEGER) BETWEEN d.first_division AND d.last_division))
   OR (s.basis = 'mining_register' AND s.taxpayer_tin NOT IN (SELECT taxpayer_tin FROM mining_report));

INSERT INTO qc_summary
WITH annual AS (
    SELECT taxpayer_tin, total_1000_amd, reference_year FROM v_major_taxpayer_latest
    WHERE reference_month = 12
      AND reference_year = (SELECT max(reference_year) FROM v_major_taxpayer_latest WHERE reference_month = 12)
), covered AS (
    SELECT (SELECT count(*) FROM reference_taxpayer_name) AS named,
           (SELECT count(*) FROM reference_taxpayer_sector WHERE nace_section IS NOT NULL) AS labelled,
           (SELECT count(*) FROM reference_taxpayer_sector WHERE nace_section IS NULL) AS unknown,
           (SELECT count(*) FROM dim_taxpayer WHERE in_major_ranking) AS ranked,
           (SELECT count(*) FROM dim_taxpayer WHERE in_major_ranking
               AND taxpayer_tin NOT IN (SELECT taxpayer_tin FROM reference_taxpayer_name)) AS unnamed,
           (SELECT count(*) FROM dim_taxpayer WHERE in_major_ranking
               AND taxpayer_tin NOT IN (SELECT taxpayer_tin FROM reference_taxpayer_sector)) AS unexamined,
           max(a.reference_year) AS year,
           coalesce(sum(a.total_1000_amd) FILTER (WHERE a.taxpayer_tin IN (SELECT taxpayer_tin FROM reference_taxpayer_name)), 0)
               / sum(a.total_1000_amd) AS named_share,
           coalesce(sum(a.total_1000_amd) FILTER (WHERE a.taxpayer_tin IN (SELECT taxpayer_tin FROM reference_taxpayer_sector WHERE nace_section IS NOT NULL)), 0)
               / sum(a.total_1000_amd) AS labelled_share
    FROM annual a
)
SELECT * FROM (
    SELECT 'reference_name_coverage', CASE WHEN unnamed = 0 THEN 'OK' ELSE 'WARN' END,
           named || ' taxpayers have an English and a Russian name: ' || round(100.0 * named / ranked, 1) || '% of the ' || ranked
               || ' ranked taxpayers, paying ' || round(100 * named_share, 1) || '% of the ' || year || ' annual ranking; '
               || unnamed || ' ranked taxpayers have no name row'
    FROM covered
    UNION ALL
    SELECT 'reference_sector_coverage', CASE WHEN unexamined = 0 THEN 'OK' ELSE 'WARN' END,
           labelled || ' taxpayers have a NACE section: ' || round(100.0 * labelled / ranked, 1) || '% of the ' || ranked
               || ' ranked taxpayers, paying ' || round(100 * labelled_share, 1) || '% of the ' || year || ' annual ranking; '
               || unknown || ' more were examined and left unknown; ' || unexamined || ' ranked taxpayers have no sector row'
    FROM covered
);

INSERT INTO qc_summary
SELECT 'reference_reviewed', 'OK',
       (SELECT count(*) FILTER (WHERE reviewed) || ' of ' || count(*) FROM reference_taxpayer_name) || ' name rows and '
           || (SELECT count(*) FILTER (WHERE reviewed) || ' of ' || count(*) FROM reference_taxpayer_sector)
           || ' sector rows are marked as checked by a person; the rest is unreviewed generated data';

INSERT INTO qc_summary
SELECT 'reference_name_evidence', 'OK',
       count(*) FILTER (WHERE method = 'official') || ' official names; '
           || count(*) FILTER (WHERE note LIKE '%spelling not confirmed%') || ' unconfirmed spellings; '
           || count(*) FILTER (WHERE reviewed) || ' reviewed by a person'
FROM reference_taxpayer_name;

INSERT INTO qc_summary
SELECT 'reference_sector_evidence', 'OK',
       count(*) FILTER (WHERE basis IN ('mining_register', 'licence_register', 'state_register')) || ' register-backed labels; '
           || count(*) FILTER (WHERE basis = 'web_source') || ' web-backed; '
           || count(*) FILTER (WHERE basis = 'model_knowledge') || ' model-knowledge; '
           || count(*) FILTER (WHERE basis = 'unknown') || ' unknown'
FROM reference_taxpayer_sector;

INSERT INTO qc_summary
WITH annual AS (
    SELECT v.taxpayer_tin, v.total_1000_amd FROM v_major_taxpayer_latest v
    WHERE v.reference_month = 12
      AND v.reference_year = (SELECT max(reference_year) FROM v_major_taxpayer_latest WHERE reference_month = 12)
)
SELECT 'reference_unknown_payment_share', CASE WHEN count(*) FILTER (WHERE s.nace_section IS NULL) = 0 THEN 'OK' ELSE 'WARN' END,
       count(*) FILTER (WHERE s.nace_section IS NULL) || ' annual-list taxpayers are unknown; they paid '
           || round(100 * coalesce(sum(a.total_1000_amd) FILTER (WHERE s.nace_section IS NULL), 0) / sum(a.total_1000_amd), 1)
           || '% of the annual-list total'
FROM annual a LEFT JOIN reference_taxpayer_sector s USING (taxpayer_tin);

INSERT INTO qc_summary
SELECT 'reference_sector_tax_mix', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'WARN' END,
       count(*) || ' sector labels look odd against the tax mix of the latest annual ranking; see v_sector_tax_mix_check'
FROM v_sector_tax_mix_check;
