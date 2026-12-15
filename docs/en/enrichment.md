# Taxpayer names and NACE enrichment

## Scope and sources

The repository keeps two independent enrichment tracks:

- `data/reference/` contains generated English/Russian names and NACE sections for the **3,137 TINs** in preferred editions of the first-1000-major-taxpayer rankings. These rows retain their existing `method`, `basis`, `confidence` and `reviewed` semantics.
- `data/catalog/karg_companies.json` contains source-backed English/Russian names and published NACE codes for the **3,169 distinct TINs** occurring in any edition of those rankings. This wider scope includes taxpayers found only in superseded editions.

The two tracks are separate. Karg values use the `karg_` prefix and do not overwrite generated reference fields or source-supplied mining names.

Karg uses public [karg.am](https://karg.am/) company cards as a secondary source. Karg is not the State Revenue Committee (SRC): data may be incomplete, transliterated or updated at a different time. Use `karg_source_url` and `karg_enriched_at` in `v_taxpayer`, or the page hashes in `karg_company`, to audit a record. No industry is inferred from a company name.

For every target TIN the collector fetches English and Russian cards. Armenian NACE labels are fetched once per distinct primary code and reused for companies with that code. Armenian company names continue to come from SRC workbooks. English/Russian Karg names are source variants, not machine-generated translations.

## Tables and views

- `dim_taxpayer` and `dim_taxpayer_name` — the SRC-derived dimension for all **42,055 TINs** in `list_entry`, with canonical and historical Armenian spellings.
- `karg_company` — the Karg snapshot: available page names, NACE labels and codes, source URLs, per-page SHA-256 hashes, timestamps and fetch errors. `nace_hy_source_url` identifies the representative page used for an Armenian NACE label.
- `dim_nace` — distinct detailed NACE codes discovered through Karg, with section letter and available Armenian/English/Russian labels.
- `taxpayer_industry` — normalized many-to-many TIN–NACE links. `is_primary` identifies the first published code; codes discovered in any language are retained.
- `v_taxpayer` — the SRC taxpayer dimension, generated reference fields, and Karg fields side by side.
- `v_taxpayer_industry` — all normalized company–industry links with labels and Karg provenance.

`v_list_entry`, `v_major_payment`, `v_major_taxpayer`, `v_major_taxpayer_latest`, mining and inspection views add `karg_name_en`, `karg_name_ru`, `karg_nace_code`, `karg_nace_name_hy/en/ru` and `karg_enrichment_status`. Existing columns keep their meanings. In particular, mining `taxpayer_name_en` remains the source-supplied English name.

In `v_taxpayer`, `karg_enrichment_status` is:

- `enriched` — EN/RU names and at least one NACE code were collected;
- `names_only` — EN/RU names were collected, but Karg exposed no NACE code;
- `partial` — at least one required EN/RU page failed and needs a retry;
- `error` — no usable company record was collected;
- `pending` — the TIN is in the Karg target scope but has not been collected;
- `deferred` — the TIN is outside the ranking-derived Karg scope. This does not mean that the company has no industry.

The 38,886 non-ranking TINs in the current taxpayer dimension therefore have `deferred` status in `v_taxpayer`. The `nace_hy_error` JSON field records an unavailable Armenian industry label without invalidating an otherwise usable company record.

## Reproduce or resume

```bash
make enrich-karg-pilot  # 12 companies at 2 requests/second
make enrich-karg        # all targets, default 1 request/second, two workers
make build && make qc
```

`make all` performs an initial build before enrichment so the target TIN list is available, then runs `enrich-karg`, translation and a final build. The initial build also works when the Karg catalogue is absent. Completed records are reused. Interrupted runs resume from `data/catalog/karg_companies.json`; progress is written atomically every 20 companies and every 20 NACE-label codes. HTTP 429 triggers a cooldown and retry.

Optional arguments can be passed through the module using the active Python environment:

```bash
PYTHONPATH=src python -m arm_tax_major enrich-karg --limit 32 --rate 1 --workers 2
```

`--limit` is for pilots. Rate and worker counts must be positive. Karg may throttle bursts.

## Query examples

```sql
SELECT taxpayer_tin, karg_name_en, karg_name_ru,
       karg_nace_code, karg_nace_name_en, karg_nace_name_ru
FROM v_major_taxpayer_latest
WHERE reference_year = 2025 AND reference_month = 12
ORDER BY rank_no LIMIT 20;
```

```sql
SELECT karg_nace_code, karg_nace_name_en, karg_nace_name_ru, count(*) AS companies
FROM v_taxpayer
WHERE karg_enrichment_status = 'enriched'
GROUP BY ALL
ORDER BY companies DESC, karg_nace_code;
```

```sql
SELECT *
FROM v_taxpayer_industry
WHERE taxpayer_tin = '00046317'
ORDER BY is_primary DESC, nace_code;
```

## Quality and interpretation

`make qc` checks Karg `partial/error` states, target and EN/RU coverage, primary-NACE coverage, trilingual NACE labels and referential integrity. An entirely absent catalogue is allowed only for the initial bootstrap build and produces coverage warnings. Once collection has started, missing target records or names are fatal. `make qc` also compares the JSON catalogue with `karg_company`, including timestamps and page hashes.

`make release-pack` requires a complete catalogue and an exact match between its loaded fields and DuckDB before creating archives. Missing NACE codes or industry labels remain explicit warnings rather than fabricated values.

Karg and SRC names can legitimately differ because of rebranding, transliteration and update dates. The original `taxpayer_name_hy` in each source row is unchanged. Karg fields do not assert a legally certified translation. For legally authoritative current names or industries, verify the linked registry record.
