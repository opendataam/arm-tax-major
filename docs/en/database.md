# Database guide

`data/arm_tax_major.duckdb` is built atomically from the local source snapshot. The working file is replaced only after all fatal quality checks pass. Table and column descriptions are also stored as DuckDB catalog comments and exported to [the complete data dictionary](../data_dictionary.md).

## Provenance and source cells

- `meta_language`, `meta_page`, `meta_section` — languages, the three HTML snapshots and embedded SRC content blocks.
- `meta_file` — one row per workbook or PDF document: canonical URL, original filename, family, period, link kind (`source_kind`), the heading and year SRC lists it under (`page_heading`, `listed_year`), upload time (`uploaded_at`), current/archive and original/recalculated status, byte size, SHA-256, local path and `is_listed`, which turns false when SRC stops linking a file whose downloaded copy is kept.
- `meta_sheet` — every worksheet, detected type, target table, source/cell counts and parser status (`parsed` or `raw_only`).
- `raw_cell` — every non-empty XLSX/XLS cell. `file_id`, `sheet_index`, `row_num`, `col_num` and `cell_ref` identify its origin; text, numeric and Boolean values occupy separate columns. `cell_type` uses one vocabulary for both formats (`text`, `number`, `date`, `boolean`, `error`, `empty`); a date is an Excel serial number in `value_number` that `number_format` displays as a date. `formula` retains XLSX formulas; legacy XLS files expose only cached values.
- `raw_merged_range` — merged cell ranges of every worksheet (7,108 ranges); the value of a range is stored in `raw_cell` at its top-left cell.
- `source_note` — titles, headers, methodology and explanatory notes in Armenian, English and Russian. Taxpayer proper names are excluded.

No source value is discarded because a parser does not understand it. Domain tables are a normalized layer over `raw_cell`, not a replacement for the originals. The raw layer keeps the values and the layout facts needed to read them (value type, number format, merged ranges, sheet visibility); fonts, colours, borders, column widths and cell comments are not stored, so use the original files in `data/raw/files/` for those.

A worksheet of a family without a domain parser is loaded into `raw_cell` with `meta_sheet.parse_status = 'raw_only'` and has no normalized rows; the current snapshot has no such worksheet. PDF documents (`diplomatic_missions`) have a `meta_file` row with a checksum and no sheets or cells.

## Taxpayer lists and major payments

`list_entry` stores one source row per taxpayer in a first-1000, annual threshold/compliance or serviced-taxpayer list. Important fields are:

- `family`, `reference_year`, `reference_month`, `rank_no`;
- `taxpayer_tin` — an eight-character identifier, left-padded when a legacy XLS stored it as a number;
- `taxpayer_name_hy` — the official name exactly as published;
- `location_id` — a link to `dim_location`, whose values range from regions/cities to full addresses;
- `tax_office_hy/en/ru` — previous registration office in the 2019–2020 serviced-taxpayer registers;
- `taxpayer_status_hy/en/ru`, `legal_form_hy/en/ru` — registration status and organizational-legal form; only the January–September 2018 ranking prints these columns (999 rows), they are null elsewhere.

`major_payment` is long format: one row per numeric payment cell, linked to `list_entry` by `entry_id`. `dim_major_metric` defines the nine measures:

| code | meaning | source column |
|---|---|---:|
| `total` | total taxes and payments | E |
| `tax_authority` | budget revenue administered by the tax authority | F |
| `customs` | budget revenue administered by the customs authority | G |
| `profit_tax` | profit tax | H |
| `income_tax` | personal income tax | I |
| `vat` | value added tax | J |
| `excise_tax` | excise tax | K |
| `other_taxes` | other taxes and payments | L |
| `vat_excise_refund` | VAT/excise refunded from the unified account | M |

All these amounts use `thousand_amd`. Blank cells are absent from `major_payment`; published zeroes are present with value 0.

`v_major_taxpayer` pivots the nine measures into named `*_1000_amd` columns. `v_major_payment` keeps the long form with trilingual metric/unit names. `v_major_taxpayer_latest` selects one complete preferred workbook per year-to-date period, preferring recalculated files, then a file listed under the heading of its own year, then the latest upload (the ranking lives in `v_file_edition`). Every period therefore contains exactly 1000 rows from one file; editions are never mixed. It does not aggregate across periods or convert cumulative values to monthly flows.

## Registry lists

`registry_entry` stores one source row of the four lists SRC publishes as attachments. The workbooks print the same facts in a different column order, so the parser locates a column by its header text and an unknown header stops the build. A column is filled only for the families that print it:

| family | rows | columns besides `taxpayer_tin` and `taxpayer_name_hy` |
|---|---:|---|
| `microenterprise` | 149,061 | `period_start`, `period_end`; `legal_form_*` in 2023–2024; `sequence_no` in 2025 |
| `deregistration` | 5,411 | `sequence_no`, `legal_form_*`; `registration_date`, `registration_number` in one of the three lists |
| `cash_register_deregistration` | 25,195 | `sequence_no`, `legal_form_*`, `cash_register_registration_no`, `cash_register_serial_no`, `cash_register_model` |
| `liquidated_taxpayers` | 38,008 | `sequence_no`, `registration_number`, `address_hy/en/ru` |

The cash-register list has one row per device, so a TIN repeats. The three deregistration lists differ by the reason for deregistration, which only the list title states; `v_registry_entry` carries it as `list_title_hy/en/ru`. `address_en` and `address_ru` are a rule-based transliteration computed at build time and are not kept in `translation`. Names, including those of individual entrepreneurs, are stored as published and are not translated.

## Taxpayers, names and sectors

`dim_taxpayer` has one row per TIN of `list_entry`: 42,055 taxpayers. SRC prints the same taxpayer under several spellings (quotation marks, legal form, renames), so a taxpayer is identified by TIN and never by the name string. `name_hy` is the spelling of the latest period, `dim_taxpayer_name` lists every published spelling with the years it was used, and 4,957 TINs have more than one.

English and Russian names and the industry are **generated reference data, not official SRC data**: SRC publishes Armenian names only and no industry. They are loaded from two versioned files in `data/reference/` and cover every taxpayer of the major-taxpayer rankings: 3,137 TINs. The taxpayers are taken in one order: first the 2025 annual ranking in its preferred edition (`v_major_taxpayer_latest` with `reference_year = 2025` and `reference_month = 12`, ordered by `total_1000_amd` descending, then by TIN), then every other ranked TIN by its latest period. Ranks 1–300 of that ranking, which paid 77.6% of its total, were the pilot and were examined most closely. No row has been checked by a person: `reviewed` is `false` everywhere, and only a person may set it to `true`.

`reference_taxpayer_name` (file `taxpayer_names.csv`) holds `name_en`, `name_ru` and one `method` per row:

| method | meaning | rows |
|---|---|---:|
| `official` | checked on the State Register site on 16 December 2026 (1,657), retained from its snapshot of 22 November 2023 (11) or printed by the Central Bank (16); `source_url` names the page | 1,684 |
| `known_brand` | an established brand, written the way the company itself writes it | 324 |
| `translated` | a descriptive name translated by meaning | 283 |
| `transliterated` | a proper name transcribed from the Armenian spelling | 846 |

`display_en` and `display_ru` are the same names in a form fit for a screen, computed at every build by `display.py`. The State Register prints almost everything in capitals and repeats legal forms (`CINEMA FOUNDATION OF ARMENIA Fund`), so capitals become ordinary case, a repeated legal form and stray quotation marks are dropped, and `STATE BODY`, `FCBR` and `ИКОТ` are left out. Two hand-written files hold what no rule can know: `name_case.csv` (abbreviations, brands and common words, 381 rows) and `display_names.csv` (73 whole names: seven firms the register already shows under a newer name than SRC does, Armenian descriptions the register prints only in other letters, misprints). Show `display_*` to readers; cite `name_*` for the wording of the source.

A Russian name of a Latin brand follows one rule: the Russian name registered in the State Register; failing that, the form the company itself uses in Russian; failing that, a Cyrillic transcription of the Armenian spelling (`ԴԻՋԻԹԵՅՆ` → `Диджитейн`), except for spellings long established in Russian (`Филип Моррис`, `Тойота`). `official` rows keep the printed wording without quotation marks; the other rows put the abbreviated legal form after the name (`LLC`, `ООО`). A name taken from the snapshot gets its legal form from the register's own field unless the registered name states it already, and a drafted name beyond the pilot gets the form the register records (`SP`, `ИП` for a sole proprietor); where the form has no settled abbreviation or the register has no record, the name stands without a form.

`reference_taxpayer_sector` (file `taxpayer_sectors.csv`) holds the NACE Rev. 2 section of the main activity (`dim_sector`: 21 sections with trilingual titles), a two-digit division only where the evidence is firm (1,996 rows), a `confidence` and one `basis` per row:

| basis | evidence | rows |
|---|---|---:|
| `mining_register` | the TIN files the mining payments report of SRC (`mining_report`) | 15 |
| `licence_register` | a licence list of the Central Bank, named in `source_url` | 47 |
| `state_register` | the activity code the company declared in the State Register, quoted in `note` | 1,070 |
| `name_keyword` | an unambiguous activity word in the Armenian name (bank, university, power plant) | 152 |
| `web_source` | a page named in `source_url` | 599 |
| `model_knowledge` | general knowledge of the language model that drafted the row; no page was read | 629 |
| `unknown` | examined and deliberately left without a label | 625 |

An `unknown` is preferred to a guess. A conglomerate gets its main activity and a note. The tax mix is never the basis of a label: `v_sector_tax_mix_check` only lists labels that look odd against it. `second_pass.csv` is an independent second draft of the names and sectors, and `review_queue.csv` lists every disagreement between the two drafts (2,530 rows) for a person to settle. `review_sample.csv` (ranks 1–100 and a fixed random draw of 100 from the rest) and `uncertain_rows.csv` (1,206 rows that mark themselves as doubtful: `unknown` or `low` sectors, unconfirmed spellings) show where a hand check should start. None of these four files is loaded into the database.

`sector_categories.csv` is a separate dictionary of activity in plain words: 17 categories and 111 subcategories with unique codes (`ICT`, `ICT.TEL`), names and descriptions in English, Russian and Armenian, and the NACE Rev. 2 prefixes that map to each of them; the most specific prefix wins. Every NACE division belongs to exactly one category. The build does not load this file yet, so no table or view uses it.

`v_major_taxpayer` and `v_major_taxpayer_latest` keep their columns and add `taxpayer_name_en`, `taxpayer_name_ru`, `taxpayer_name_method`, `nace_section`, `nace_division`, `sector_hy/en/ru`, `sector_basis`, `taxpayer_display_en` and `taxpayer_display_ru`; the name columns are filled for every taxpayer of the reference files, and `nace_section` is null where `sector_basis` is `unknown`. `v_taxpayer` joins `dim_taxpayer` with both reference tables.

## Mining data

- `mining_export` — one product/taxpayer row with source-supplied product code, quantity, volume unit, customs value in thousand AMD and notes. Product, unit and note labels are trilingual.
- `mining_export_country` — destination countries split from the comma-separated cell. One source error lacking a comma between Netherlands and China is split explicitly; the original cell remains unchanged.
- `mining_report` — taxpayer identity per mining worksheet. `taxpayer_name_en` is the English name supplied by the source, never a generated company-name translation.
- `mining_tax_payment` — a non-placeholder row from the taxes/payments section: filled-down tax code/name, declared/assessed/paid/refunded amounts in AMD, declaration and inspection dates, inspection act and notes. Tax names are filled down only within the same source block.
- `mining_state_duty` — a non-placeholder row from the separate duties section: duty code/name, permit number, source duty rate, calculated/paid amounts in AMD and notes.

The two mining sections have different semantics and are intentionally not forced into one table. `X`/`x` placeholders are retained in `raw_cell` but do not become numeric amounts. Full Excel serial dates are converted to `DATE`; the original value is retained in `*_date_raw` as text: a serial number (`43215`) or a bare year (`2022`). A year-only value has a null date.

`v_mining_report`, `v_mining_tax_payment` and `v_mining_state_duty` return every published edition and carry `is_preferred_edition`. Reporting year 2022 exists in two workbooks, so totals must filter on that flag or use `v_mining_tax_payment_latest` and `v_mining_state_duty_latest`, which keep one preferred workbook per reporting year. The views also carry `sheet_state`: one worksheet of the 2025 workbook is hidden in Excel, is loaded like the visible ones and can be left out with `sheet_state = 'visible'`.

## Inspections and summary statistics

`inspection_event` stores 6,316 taxpayer-level rows from the Q1/Q2 2018 legacy reports: event type (worksheet name), rank, TIN, official name, legal form, act/information date, result amount in AMD and tax regime. Categorical fields are trilingual.

`summary_observation` is a generic long table for the inspection summary sheets and the electronic-reporting note. Each numeric observation retains its source row/column and has trilingual `category`, `group` and `measure`, a `unit_code` and a numeric `value`. Inspection amounts use AMD; electronic-reporting values use count, million AMD or percent as labelled.

## Shared dimensions and translations

- `dim_family` — trilingual publication-family names and English descriptions defined in the code.
- `dim_unit` — thousand AMD, AMD, million AMD, count and percent.
- `dim_location` — exact source location/address strings and translations. They are not geocoded or reduced to a region.
- `translation` — persistent translation memory keyed by Armenian text. `method` distinguishes terminology overrides (`manual_override`), Google, MyMemory, local NLLB-600M, structured document-title templates and address transliteration. `reviewed` is true only for an override that a person has marked as checked in `overrides.csv`; no row is marked in the current snapshot.

Analytical views (`v_sources`, `v_file_edition`, `v_list_entry`, `v_registry_entry`, `v_mining_export`, `v_mining_report`, `v_mining_tax_payment`, `v_mining_state_duty` and their `*_latest` variants, `v_inspection_event`, `v_summary_observation`) join provenance and shared labels. Use `SHOW TABLES` and the [data dictionary](../data_dictionary.md) for complete columns.

## Units and nulls

Do not sum values from different families without checking `unit_code` or the wide column suffix. Null means that the source cell was blank, non-numeric or not applicable; zero means the source published a numeric zero. Annual threshold lists establish membership only and do not contain the underlying individual tax/debt/loss amounts.
