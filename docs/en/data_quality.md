# Data quality

Quality controls are part of every build and are stored in `qc_summary`. Run `make qc` to print them. A fatal `ERROR` prevents the temporary database from replacing the working file; `WARN` records a source discrepancy or incomplete translations without altering published values.

## Current results

| check | result |
|---|---|
| source files / worksheets | **160 / 266**, OK: 109 workbooks and 51 PDF documents |
| source cells | **2,210,694**, OK |
| source-cell value types | all within `text`/`number`/`date`/`boolean`/`error`/`empty`, OK |
| hidden worksheets | **1** (`1359_3038f45eec417e1c`, sheet 2), warning, loaded and flagged by `sheet_state` |
| taxpayer list rows | **151,931**, OK |
| registry list rows | **217,675** from 8 workbooks, OK |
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
| translation coverage | complete for required texts; the method is recorded for every row, **0** rows are marked human-reviewed |
| populated trilingual fields | **0 missing English/Russian values**, OK |
| export country normalization | no unsplit Netherlands/China artifact, OK |
| worksheets without a domain parser | **0**, OK |
| registry row numbering | a complete 1..n sequence in every numbered worksheet, OK |
| microenterprise periods | **2** rows end a day before they start, warning, see below |
| taxpayers repeated within a registry list | **4** in the 2017 liquidation list, warning, see below |
| registry address transliteration | no missing value and no Armenian letter left, OK |
| files no longer listed by SRC | **0**, OK |
| annual periods published in several workbooks | **1** (mining payments 2022), warning, documented below |
| files listed under the heading of another year | **1** (`1359_9d49c39897361acf`), warning, documented below |
| preferred mining editions | one workbook per reporting year, OK |
| translations still containing Armenian letters | **0**, OK |
| taxpayer dimension | **42,055** TINs, 4,957 with more than one published spelling, OK |
| reference names | **3,137** taxpayers: every TIN of the rankings; no Armenian letters, every TIN known, OK |
| reference sectors | **2,512** labelled (80.1% of the TINs, 97.0% of the 2025 annual list) and 625 left `unknown`, OK; the tax mix flags **16** labels, warning, see below |
| reference rows checked by a person | **0** of 6,274 |

`qc_unmapped_numeric_cell` provides the coordinates and values of unconsumed cells. Any non-formula non-zero unconsumed value is fatal. This check caught layout changes during development and remains in place for future publications.

## Published balance discrepancies

The ranking check compares `total` with `tax_authority + customs`. Empty components are treated as zero only for this diagnostic; normalized cells remain null. Two rows differ by more than 0.05 thousand AMD:

1. **2024 January–September**, file `1359_8cd0cf07df799d66`, rank 24, TIN `02566492`, Ardshinbank: total **8,128,394.000**, tax authority **8,124,533.000**, customs **3,861.263**, difference **−0.263 thousand AMD**.
2. **2018 January–September**, file `1226_abaa9ecdfaa1cdf6`, rank 351, TIN `00852909`, Inter A.K.V.A.: total **307,391.2**, tax authority **56,425.4**, customs blank, difference **250,965.8 thousand AMD**.

These are not repaired, imputed or used to overwrite the source. Analysts can inspect the original cells through the file/sheet/row lineage.

## Auxiliary formulas

Two unconsumed non-zero cells are in the 2025 mining payments file `1359_3038f45eec417e1c`, worksheet `Մեղրաձոր Գոլդ_02709666`: `M18` and `M20`. Their formulas are `L18-I18` and `L20-I20`; column L is blank and there is no header defining a published measure. They are classified as `auxiliary_formula`, retained in `raw_cell` with formula and cached value and excluded from normalized payment fields.

## Mining payments published twice

Reporting year 2022 exists in two mining-payment workbooks and 2023 in none; see [Sources and coverage](sources.md). The two editions report **147.898** and **147.902 bn AMD** paid, so an unfiltered sum over `v_mining_tax_payment` returns 295.8 bn AMD for 2022. `v_file_edition` marks the later upload as preferred, `v_mining_tax_payment_latest` and `v_mining_state_duty_latest` keep one workbook per year, and the `mining_latest_editions` check fails the build if a year ever draws preferred rows from two workbooks.

## Structural controls

- Every download is validated before it is kept: workbooks as a ZIP/XLSX package or OLE2/XLS file, PDF documents by their header and end-of-file marker.
- Local byte size and SHA-256 are verified before every build.
- The XLSX reader preserves cached formula values and formulas; legacy XLS cells are read with `xlrd`.
- In families with a domain parser, parsing maps every numeric source cell to a measure, date, identifier/rank/code or a documented auxiliary formula.
- `meta_sheet` reports row/cell counts, parsing targets and `parse_status` for all 266 sheets, so empty, unparsed or future layouts are visible.
- Atomic replacement prevents a failed refresh from destroying the last valid database.
- `make test` replays the catalog from the saved pages, checks the translation memory against the address transliterator and re-checks editions in the built database.

## Translation quality

Translation coverage is a completeness check, not a claim of human review. `translation.method` identifies `manual_override`, `google_*`, `mymemory_*`, `nllb600m_*`, `structured_title_*`, `structured_note_*` and `address_transliteration_*`. `manual_override` marks the 216 rows of `overrides.csv`, which take priority over generated translations. `reviewed` is true only for an override that a person has marked as checked in that file. No row is marked in the current snapshot, so every translation, the overrides included, should be treated as unreviewed.

The local NLLB model is not used for standalone geographic names because validation showed hallucinations. Addresses instead use deterministic transliteration with translations of generic address terms and a dictionary for common Armenian locations. Document titles use structured templates based on verified file metadata. Mining notes about a terminated or annulled subsoil-use right are translated clause by clause: dates, order numbers and amounts are taken from the Armenian text, and a note with an unrecognized clause gets no rule-based translation and is left to machine translation. Countries, export products, legal forms and key tax terms have overrides. Before the dictionary lookup the transliterator folds the three spellings of the Armenian ligature `և` (`և`, `եւ`, `ԵՒ`) into one, and the `translation_source_script` check warns when an English or Russian value still contains Armenian letters.

Official taxpayer names are not machine-translated. English company names in `mining_report` come directly from the source. Addresses are translated/transliterated as printed and are not validated against a postal registry. Users should consult Armenian originals for legal or official use.

## Generated names and sectors

The English and Russian taxpayer names and the sector labels are reference data produced for this project, not SRC data. They cover all 3,137 TINs of the major-taxpayer rankings, and no row has been reviewed by a person. Ranks 1–300 of the 2025 annual list, which paid 77.6% of it, were drafted first and examined most closely; the other 2,837 TINs were drafted in bulk. Treat them as a draft:

- 1,684 names are `official`: 1,657 were checked on the State Register site on 16 December 2026, 11 retain the register snapshot of 22 November 2023 and 16 are printed by the Central Bank. A snapshot name is used only when the snapshot's Armenian name is a spelling SRC published for that TIN; it may predate a later rename. The other 1,453 were drafted by a language model as `known_brand`, `translated` or `transliterated`; the spelling of a proper name may differ from the one the company uses, and 183 rows say so in `note` (`spelling not confirmed`).
- For 18 state bodies and foreign branches the register prints the legal form instead of a name (`STATE BODY`, `ИКОТ`). It is not taken as a name: these rows are translated from the Armenian spelling and are not `official`.
- `display_en` and `display_ru` change case and layout by rule and 73 names by hand. The case of a short word (abbreviation or syllable) is often a guess: `AV Metal`, `Ela Shin`.
- 62 sector labels rest on firm register evidence (mining reports, Central Bank licences). 1,070 rest on the activity code declared in the State Register as of 22 November 2023. That code is self-declared: 1,810 of the 2,978 ranked taxpayers found in the snapshot carry a placeholder, and of the 637 specific codes that could be compared with an independent model label 122 contradicted it, about one in five. A declared code is `high` only when the model draft agrees with it (298 rows), `medium` when nothing else supports it (597) and `low` when the code is vague or the draft disagrees (175).
- 599 labels rest on a web page, including 432 previously unknown companies checked online on 16–18 December 2026. Business directories refused direct requests, so most pages were read through search-engine extracts; these rows have `medium` confidence at most. Beyond the pilot the initial web review covered only the taxpayers of ranks 301–1000 of the 2025 annual list that had no label: 270 of the 273 were searched, and the three sole proprietors among them were not. The seventh through twenty-first passes extended the search to previously unchecked organizations outside the annual list. A further 26 labels, all outside the annual list, come from a separate search of 7 December 2026 (21 `medium`, 5 `low`). In the annual-list review, 36 pages that matched a taxpayer by name alone, or not firmly, were not used: those rows stay `unknown`, with the page in `note`.
- 629 labels are `model_knowledge`, with no page read. Beyond the pilot the model wrote two independent drafts; the second saw only the TIN, the Armenian name and the place. A label of the first draft is `high` only when it names a company the model knows and the second draft agrees; it is lowered when the second draft is silent or disagrees, and a weak hint that the second draft does not confirm is dropped. 625 taxpayers are `unknown`: 12 in ranks 1–300, 61 in ranks 301–1000 and 552 outside the 2025 annual list; together they paid 3.0% of that list. Confidence is `high` in 923 rows, `medium` in 1,191 and `low` in 398.
- `review_queue.csv` lists 2,530 unresolved disagreements with the independent second draft: 921 about names and 1,609 about sectors; in 1,528 of the latter only one of the two sides names a section.

The build checks what can be checked mechanically. `reference_unknown_tin`, `reference_name_script`, `reference_name_display` and `reference_sector_codes` are errors: a TIN absent from the taxpayer lists, an empty name, Armenian letters in `name_en` or `name_ru`, Cyrillic letters in `name_en`, a code outside NACE Rev. 2. `reference_name_coverage` and `reference_sector_coverage` report coverage by TIN count and by payment share and warn when a ranked taxpayer has no row, `reference_reviewed` counts the rows checked by a person, `reference_name_spelling` warns when the Armenian spelling a row was written for is no longer published, and `reference_sector_tax_mix` warns about labels that look odd against the tax mix (`v_sector_tax_mix_check`); it currently flags 16 labels, all outside ranks 1–300. Five of them are carriers and forwarders, which pay customs duties when they clear goods; the labels are left as they are for a person to check.

Additional evidence metrics are stored in `qc_summary`: `reference_name_evidence` separates official names, unconfirmed spellings and human review; `reference_sector_evidence` counts register-backed, web-backed, model-knowledge and unknown labels; `reference_unknown_payment_share` reports the annual-list payment share that remains unclassified. These metrics distinguish coverage from evidence quality.

## Known source limitations

- Annual membership lists do not publish individual tax, debt or loss amounts.
- Blank cells, zeroes and `X` placeholders are distinct and must not be treated as interchangeable.
- Recent location fields may contain full addresses rather than normalized geography.
- Some mining declaration-date cells contain only a year; no exact date is inferred.
- Two 2022 mining-payment workbooks are both retained and no 2023 workbook exists at the source. Use `is_preferred_edition` or the `*_latest` views for totals.
- One worksheet of the 2025 mining-payments workbook (`1359_3038f45eec417e1c`, sheet 2) is hidden in Excel. It is loaded like the visible ones and flagged by `sheet_state = 'hidden'`; the source does not say whether it was meant to be published.
- Two rows of the 2025 microenterprise list (`1397_18ccbd6c3d7301e9`, rows 5595 and 12294) give 12.03.2025 as the start and 11.03.2025 as the end of the status. The dates are kept as published.
- The 2017 liquidation list stores 21,597 registration numbers as Excel numbers; 2,082 of them have fewer than five decimal places, most likely because trailing zeros were dropped (`278.01`). They are kept as stored. Seven rows have no address. Four taxpayers are printed twice on adjacent rows (6793–6794, 34868–34869, 34976–34977 and 37383–37384); both rows are kept.
- Registry addresses are transliterated by rule; they are not translated, validated or geocoded.
- `raw_cell` and `raw_merged_range` keep values, formulas, value types, number formats and merged ranges. Fonts, colours, borders, column widths and cell comments are not stored; legacy XLS formulas are available only as cached values.
- Cumulative ranking editions may revise the same period. Use `v_major_taxpayer` to study editions or `v_major_taxpayer_latest` for a preferred-edition time series.
