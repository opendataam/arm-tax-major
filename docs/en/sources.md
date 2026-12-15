# Sources and coverage

The primary tax-statistics source is the State Revenue Committee of the Republic of Armenia (SRC): [Information on taxpayers, menu 120](https://www.src.am/am/getMenusContents/120). The [Russian](https://www.src.am/ru/getMenusContents/120) and [English](https://www.src.am/en/getMenusContents/120) interfaces were collected as well. A separate, secondary [Karg enrichment source](enrichment.md) supplies EN/RU names and NACE for the 3,169 major-taxpayer TINs; it is not part of the SRC publications.

## How documents are discovered

The document links are not ordinary visible anchors in the initial HTML. They are embedded in the JavaScript assignment `window.menus`. The collector saves each original HTML page, decodes the JSON object with `json.JSONDecoder.raw_decode`, walks nested menus and extracts downloadable links from `desc_am`, `desc_ru`, `desc_en` and structured file fields where present.

The current snapshot has two populated publication blocks:

- content **1359**, taxpayer information lists: **48 current files**;
- content **1226**, archive of taxpayer information lists: **53 archived files**.

Other nested sections currently provide no additional downloadable workbooks. All 101 linked workbooks are collected, including the two legacy inspection reports and the electronic-reporting note that sit in the same archive block. `data/catalog/sections.json` retains all seven discovered content records, including empty ones.

The Armenian descriptions contain 101 unique workbook links. `desc_ru` and `desc_en` are empty for both populated blocks, so there are no separate Russian or English editions to merge. `meta_file.source_langs` is `hy` for every current file. Missing document titles are filled by the translation pipeline; original Armenian titles remain authoritative.

## Coverage by family

| family | files | years | normalized content |
|---|---:|---|---|
| `major_taxpayers` | 43 | 2018–2026 | 1000 ranked taxpayers per quarterly year-to-date file and nine payment measures |
| `profit_tax` | 8 | 2018–2025 | annual membership list |
| `income_tax` | 8 | 2018–2025 | annual membership list of tax agents |
| `tax_debt` | 8 | 2018–2025 | annual membership list |
| `tax_losses` | 8 | 2018–2025 | annual membership list |
| `unregistered_employees` | 8 | 2018–2025 | annual membership list |
| `taxpayer_register` | 3 | 2018–2020 | taxpayers serviced by the large/medium taxpayer inspectorate |
| `mining_exports` | 6 | 2020–2025 | product, taxpayer, quantity, customs value and destinations |
| `mining_payments` | 6 | 2020–2025 | taxpayer worksheets; there are two distinct URLs labelled 2022 |
| `inspections` | 2 | 2018 | summary and taxpayer-level detail for Q1 and Q2 |
| `electronic_reporting` | 1 | 2018 | Q3 statistical note |

The latest major-taxpayer file is January–September **2026**. The latest annual lists and mining publications are for **2025**. No data are inferred for missing years or unpublished measures.

## Editions and identifiers

- `file_id` is a stable hash of the SRC content ID and source path, not the display order. Reordering links does not rename files.
- A changed URL produces a separate source record; an unchanged downloaded URL retains its checksum metadata during recataloguing.
- `is_recalculated` identifies titles/file names referring to Government Decisions N 928-N or N 2157-N and file names containing `khmbagrvac`. Original and recalculated versions are both retained.
- `reference_month` is the inclusive end month of a cumulative major-taxpayer publication and December for annual lists. It is null where not applicable.
- Every downloaded file has `size_bytes`, `sha256` and `downloaded_at`. Builds verify local size and SHA-256 before parsing.

See the generated [complete source inventory](inventory.md) for every URL, title, period, edition, sheet count and cell count.
