# Data quality

Quality controls are part of every build and are stored in `qc_summary`. Run `make qc` to print them. A fatal `ERROR` prevents the temporary database from replacing the working file; `WARN` records a source discrepancy or incomplete translations without altering published values.

## Current results

| check | result |
|---|---|
| source files / worksheets | **101 / 258**, OK |
| lossless cells | **1,074,670**, OK |
| taxpayer list rows | **151,931**, OK |
| major-taxpayer rows | **43,000**, exactly 1000 per each of 43 files, OK |
| major rank sequences | no invalid sequence, OK |
| preferred latest editions | **35 periods**, exactly 1000 rows from one workbook in each, OK |
| duplicate file/TIN pairs in rankings | none, OK |
| list-entry TIN format | all eight digits, OK |
| mining report identity extraction | **145 of 145 worksheets**, OK |
| non-formula unmapped non-zero numeric cells | **0**, OK |
| non-formula unmapped zero cells | **0**, OK |
| unlabelled auxiliary formulas | **2**, retained in `raw_cell`, documented below |
| major total balance | **2 published discrepancies**, warning, documented below |
| translation coverage | complete for required texts; machine/manual provenance remains available |
| populated trilingual fields | **0 missing English/Russian values**, OK |
| export country normalization | no unsplit Netherlands/China artifact, OK |

`qc_unmapped_numeric_cell` provides the coordinates and values of unconsumed cells. Any non-formula non-zero unconsumed value is fatal. This check caught layout changes during development and remains in place for future publications.

## Published balance discrepancies

The ranking check compares `total` with `tax_authority + customs`. Empty components are treated as zero only for this diagnostic; normalized cells remain null. Two rows differ by more than 0.05 thousand AMD:

1. **2024 January–September**, file `1359_8cd0cf07df799d66`, rank 24, TIN `02566492`, Ardshinbank: total **8,128,394.000**, tax authority **8,124,533.000**, customs **3,861.263**, difference **−0.263 thousand AMD**.
2. **2018 January–September**, file `1226_abaa9ecdfaa1cdf6`, rank 351, TIN `00852909`, Inter A.K.V.A.: total **307,391.2**, tax authority **56,425.4**, customs blank, difference **250,965.8 thousand AMD**.

These are not repaired, imputed or used to overwrite the source. Analysts can inspect the original cells through the file/sheet/row lineage.

## Auxiliary formulas

Two unconsumed non-zero cells are in the 2025 mining payments file `1359_3038f45eec417e1c`, worksheet `Մեղրաձոր Գոլդ_02709666`: `M18` and `M20`. Their formulas are `L18-I18` and `L20-I20`; column L is blank and there is no header defining a published measure. They are classified as `auxiliary_formula`, retained losslessly and excluded from normalized payment fields.

## Structural controls

- Every workbook is checked as a valid ZIP/XLSX package or OLE2/XLS file at download time.
- Local byte size and SHA-256 are verified before every build.
- The XLSX reader preserves cached formula values and formulas; legacy XLS cells are read with `xlrd`.
- Domain parsing maps every numeric source cell to a measure, date, identifier/rank/code or a documented auxiliary formula.
- `meta_sheet` reports row/cell counts and parsing targets for all 258 sheets, so empty or future layouts are visible.
- Atomic replacement prevents a failed refresh from destroying the last valid database.

## Translation quality

Translation coverage is a completeness check, not a claim of human review. `translation.method` identifies `manual_override`, `google_*`, `mymemory_*`, `nllb600m_*`, `structured_title_*` and `address_transliteration_*`. Only `manual_override` records are marked reviewed.

The local NLLB model is not used for standalone geographic names because validation showed hallucinations. Addresses instead use deterministic transliteration with translations of generic address terms and a curated dictionary for common Armenian locations. Document titles use structured templates based on verified file metadata. Countries, export products, legal forms and key tax terms have curated overrides.

Official taxpayer names are not machine-translated. English company names in `mining_report` come directly from the source. Addresses are translated/transliterated as printed and are not validated against a postal registry. Users should consult Armenian originals for legal or official use.

## Known source limitations

- Annual membership lists do not publish individual tax, debt or loss amounts.
- Blank cells, zeroes and `X` placeholders are distinct and must not be treated as interchangeable.
- Recent location fields may contain full addresses rather than normalized geography.
- Some mining declaration-date cells contain only a year; no exact date is inferred.
- Two different 2022 mining-payment URLs are both retained; the database does not silently choose one.
- Cumulative ranking editions may revise the same period. Use `v_major_taxpayer` to study editions or `v_major_taxpayer_latest` for a preferred-edition time series.

## Enrichment checks

`karg_fetch_errors` is fatal for any Karg `partial/error` state, preventing a release built on incomplete required pages. `major_name_enrichment` and `major_nace_coverage` separately report target TINs missing EN/RU names or a primary industry. `nace_label_coverage` reports missing Armenian/English/Russian industry labels, and `nace_referential_integrity` is fatal for an industry link without a NACE dictionary row. `taxpayer_dimension` verifies that every TIN from every source domain is represented exactly once in the canonical dimension.

`deferred_taxpayers` documents the intentionally unenriched non-major scope. A source that exposes no NACE produces `names_only` and a coverage warning rather than an invented classification. See [Taxpayer names and NACE enrichment](enrichment.md) for the current scope, evidence fields and SQL examples.
