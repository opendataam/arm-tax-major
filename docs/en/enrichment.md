# Taxpayer names and NACE enrichment

## Scope and source

This release adds source-backed English and Russian company names and, where published by the enrichment source, NACE classifications for **3,169 distinct TINs** that occur in at least one first-1000-major-taxpayer ranking. The remaining **42,377 TINs** are deliberately marked `deferred`: a full-registry enrichment run has not been performed and is deferred by project decision. `deferred` does **not** mean that a company has no industry.

Tax publications from the State Revenue Committee (SRC) do not contain industry codes. Enrichment therefore uses the public [karg.am](https://karg.am/) company cards as a secondary source. Karg is not the SRC and its data may be incomplete, transliterated or updated at a different time. Always use `source_url` and `enriched_at` to audit a record. No industry is inferred from a company name.

For every enriched TIN the collector fetches English and Russian cards. Armenian NACE labels are fetched only once per distinct NACE code and reused for all companies with that code. Armenian company names continue to come from the original tax workbooks, with the latest publication preferred for the canonical dimension. English/Russian company names are source variants, not machine-generated translations by this repository.

## Tables and views

- `dim_taxpayer` — one canonical row per all 45,546 TINs across lists, mining and inspections. Contains latest `name_hy`, source-backed `name_en`/`name_ru`, primary `nace_code` and explicit `enrichment_status`, source, URL and timestamp.
- `karg_company` — the source-specific snapshot: trilingual page names when fetched, NACE labels, all discovered codes, English/Russian/Armenian source URLs, per-page SHA-256 hashes and fetch errors. `nace_hy_source_url` identifies the representative page used for an Armenian NACE label.
- `dim_nace` — distinct NACE codes, section letter and Armenian/English/Russian labels.
- `taxpayer_industry` — normalized many-to-many TIN–NACE links. `is_primary` identifies the first code printed by Karg; additional codes are retained.
- `v_taxpayer` — canonical trilingual company and primary-industry view.
- `v_taxpayer_industry` — all normalized company–industry links with trilingual names and provenance.

Existing views (`v_list_entry`, `v_major_payment`, `v_major_taxpayer`, `v_major_taxpayer_latest`, mining and inspection views) gain additive fields `taxpayer_name_en`, `taxpayer_name_ru`, `nace_code`, `nace_name_hy`, `nace_name_en`, `nace_name_ru` and `enrichment_status`. Existing columns and source tables are not renamed or removed.

For mining reports, source-supplied English company names retain precedence: `coalesce(mining_report.taxpayer_name_en, dim_taxpayer.name_en)`.

## Enrichment status

- `enriched` — EN/RU names and at least one NACE code were collected.
- `names_only` — EN/RU names were collected, but Karg exposed no NACE code.
- `partial` — at least one required EN/RU page failed. The build treats this as an error to be retried.
- `error` — no usable company record was collected. The build treats this as an error to be retried.
- `deferred` — the TIN is outside the current major-taxpayer scope and has not been sent to Karg.

The `nace_hy_error` field is separate: it records an unavailable Armenian industry label without invalidating an otherwise usable company record. `nace_label_coverage` reports any remaining label gaps.

## Reproduce or resume

```bash
make enrich-karg-pilot  # 12 companies at 2 requests/second
make enrich-karg        # all 3,169, default 1 request/second, two workers
make build && make qc
```

`make all` performs an initial build before enrichment so the target TIN list is available, then runs `enrich-karg`, translation and a final build. Already completed records are reused. Interrupted runs resume from `data/catalog/karg_companies.json`; progress is written atomically every 20 companies and every 20 NACE-label codes. HTTP 429 triggers an adaptive cooldown and later retry.

Useful overrides:

```bash
PYTHONPATH=src .venv/bin/python -m arm_tax_major enrich-karg --limit 32 --rate 1 --workers 2
```

`--limit` is for pilots only. Do not increase the rate just to finish faster: Karg may throttle bursts. Deleting or changing a source URL in the JSON catalog requires a new enrichment commit, not a silent database edit.

## Query examples

```sql
SELECT taxpayer_tin, taxpayer_name_en, taxpayer_name_ru,
       nace_code, nace_name_en, nace_name_ru
FROM v_major_taxpayer_latest
WHERE reference_year = 2025 AND reference_month = 12
ORDER BY rank_no LIMIT 20;
```

```sql
SELECT nace_code, nace_name_en, nace_name_ru, count(*) AS companies
FROM v_taxpayer
WHERE enrichment_status = 'enriched'
GROUP BY ALL
ORDER BY companies DESC, nace_code;
```

```sql
SELECT *
FROM v_taxpayer_industry
WHERE taxpayer_tin = '00046317'
ORDER BY is_primary DESC, nace_code;
```

## Quality and interpretation

`make qc` checks canonical-dimension completeness, Karg `partial/error` states, EN/RU coverage of the 3,169 target TINs, primary-NACE coverage, trilingual NACE labels and referential integrity. A `partial/error` fetch state is fatal for the release build. Missing NACE codes or industry labels remain explicit warnings rather than fabricated values.

Karg and SRC names can legitimately differ because of rebranding, transliteration and different update dates. The original `taxpayer_name_hy` in each source row is unchanged. EN/RU fields are enrichment attributes and do not assert a legally certified translation. If a legally authoritative current name or industry is required, verify the linked registry record before using it.
