INSERT INTO dim_taxpayer_name
WITH ordered AS (
    SELECT e.taxpayer_tin, e.taxpayer_name_hy, e.reference_year,
           row_number() OVER (
               PARTITION BY e.taxpayer_tin
               ORDER BY e.reference_year DESC NULLS LAST, e.reference_month DESC NULLS LAST,
                        (e.family = 'major_taxpayers') DESC, coalesce(v.edition_rank, 1),
                        e.file_id DESC, e.sheet_index, e.row_num
           ) AS recency
    FROM list_entry e
    LEFT JOIN v_file_edition v USING (file_id)
)
SELECT taxpayer_tin, taxpayer_name_hy, count(*), min(reference_year), max(reference_year), min(recency) = 1
FROM ordered
GROUP BY taxpayer_tin, taxpayer_name_hy;

INSERT INTO dim_taxpayer
SELECT n.taxpayer_tin, max(n.name_hy) FILTER (WHERE n.is_canonical), count(*), sum(n.n_entries),
       min(n.first_year), max(n.last_year),
       n.taxpayer_tin IN (SELECT taxpayer_tin FROM v_major_taxpayer_latest)
FROM dim_taxpayer_name n
GROUP BY n.taxpayer_tin;
