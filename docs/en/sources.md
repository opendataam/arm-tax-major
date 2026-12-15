# Sources and coverage

The primary tax-statistics source is the State Revenue Committee of the Republic of Armenia (SRC): [Information on taxpayers, menu 120](https://www.src.am/am/getMenusContents/120). The [Russian](https://www.src.am/ru/getMenusContents/120) and [English](https://www.src.am/en/getMenusContents/120) interfaces were collected as well. A separate, secondary [Karg enrichment source](enrichment.md) supplies EN/RU names and NACE for the 3,169 major-taxpayer TINs; it is not part of the SRC publications.

## How documents are discovered

The document links are not ordinary visible anchors in the initial HTML. They are embedded in the JavaScript assignment `window.menus`. The collector saves each original HTML page, decodes the JSON object with `json.JSONDecoder.raw_decode`, walks nested menus and extracts downloadable links from two places: anchors inside the `desc_am`, `desc_ru`, `desc_en` HTML (`meta_file.source_kind = 'description_link'`) and the structured `files[]` attachment array of every content record (`source_kind = 'attachment'`).

The current snapshot has seven content records, and every one of them publishes files:

| content | section | link kind | files |
|---:|---|---|---:|
| 1359 | taxpayer information lists | description links | 48 current workbooks |
| 1226 | archive of taxpayer information lists | description links | 53 archived workbooks |
| 1397 | taxpayers that filed a microenterprise declaration | attachments | 3 workbooks |
| 1366 | taxpayers subject to deregistration | attachments | 3 workbooks |
| 1227 | cash registers subject to deregistration | attachments | 1 workbook |
| 1229 | taxpayers liquidated in 2017 (untitled block) | attachments | 1 workbook |
| 109 | diplomatic missions and consular posts (untitled block) | attachments | 51 PDF documents |

All 160 linked files are collected: 109 workbooks and 51 PDF documents. The archive block also holds the two legacy inspection reports and the electronic-reporting note. `data/catalog/sections.json` retains all seven content records.

The Armenian descriptions and attachment arrays contain 160 unique links. `desc_ru`, `desc_en` and the Russian and English attachment paths are empty, so there are no separate Russian or English editions to merge. `meta_file.source_langs` is `hy` for every current file. Missing document titles are filled by the translation pipeline; original Armenian titles remain authoritative.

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
| `mining_payments` | 6 | 2020–2022, 2024–2025 | taxpayer worksheets; 2022 has two editions and 2023 is absent at the source, see below |
| `inspections` | 2 | 2018 | summary and taxpayer-level detail for Q1 and Q2 |
| `electronic_reporting` | 1 | 2018 | Q3 statistical note |
| `microenterprise` | 3 | 2023–2025 | TIN, name, legal form (2023–2024), start and end of the status |
| `deregistration` | 3 | undated | TIN, name, legal form; registration date and number in one list |
| `cash_register_deregistration` | 1 | undated | one row per cash register: TIN, name, legal form, registration and factory numbers, model |
| `liquidated_taxpayers` | 1 | 2017 | TIN, name, state registration number, address |
| `diplomatic_missions` | 51 | 2018–2026 | PDF lists and their amendments; catalogued and checksummed, not parsed |

The latest major-taxpayer file is January–September **2026**. The latest annual lists and mining publications are for **2025**. No data are inferred for missing years or unpublished measures.

## Editions and identifiers

- `file_id` is a stable hash of the SRC content ID and source path, not the display order. Reordering links does not rename files.
- A changed URL produces a separate source record; an unchanged downloaded URL retains its checksum metadata during recataloguing. A link that SRC removes keeps its record with `is_listed = false` and `delisted_at` for as long as the downloaded copy exists.
- `is_recalculated` identifies titles/file names referring to Government Decisions N 928-N or N 2157-N and file names containing `khmbagrvac`. Original and recalculated versions are both retained.
- `reference_month` is the inclusive end month of a cumulative major-taxpayer publication and December for annual lists. It is null where not applicable.
- Every downloaded file has `size_bytes`, `sha256` and `downloaded_at`. Builds verify local size and SHA-256 before parsing.
- `source_kind` tells whether a file came from a description link or an attachment. `page_heading` and `listed_year` keep the period heading SRC prints above a description link.
- `uploaded_at` is the upload time decoded from the 13-digit hexadecimal suffix SRC appends to stored file names (`…_66f24f6047d27.xlsx`); an attachment without the suffix uses its own timestamp.
- `v_file_edition` ranks the files of one family and period: a recalculated file first, then a file listed under the heading of its own year, then the latest upload. `v_sources.is_preferred_edition` exposes the result.

## Mining payments for 2022 and 2023

SRC prints one mining-payments link under each annual heading, but the link under **2023** leads to a 2022 workbook. Both workbooks report 2022:

| file | uploaded | listed under | sheets | paid, bn AMD |
|---|---|---:|---:|---:|
| `1359_9d49c39897361acf` | 29 June 2023 | 2023 | 23 | 147.898 |
| `1359_d8a907eeebf7d614` | 24 September 2024 | 2022 | 25 | 147.902 |

The second file is a later re-upload and is the preferred edition. No 2023 workbook is published, so the database has no mining payments for 2023. Both files are retained; `v_mining_tax_payment` and `v_mining_state_duty` flag them with `is_preferred_edition`, and the `*_latest` views return one workbook per reporting year.

## Registers behind the reference names and sectors

These sources are not SRC publications. They back the generated reference data in `data/reference/` and were read only for the 3,137 taxpayers of the major-taxpayer rankings.

| source | read | gives | result |
|---|---|---|---|
| State Register of Legal Entities, <https://e-register.moj.am> | 6–7 December 2026, search by TIN | registered English and Russian names | asked for 486 TINs — the 300 of the pilot and 186 that the snapshot could not answer: 430 found, 41 not found, 15 shared by several legal entities; 207 `official` names |
| Snapshot of the same register from the `arm-eregister` project | records as of 22 November 2023 | names, legal form and the declared activity code | 2,978 of 3,137 present; 1,805 with a name in both languages, 1,168 with a specific activity code, 1,810 with a placeholder; 1,438 `official` names |
| Central Bank of Armenia, lists of licensed organisations, <https://www.cba.am/en> | 6–7 December 2026 | licence type and English name by TIN | 47 ranked taxpayers; names of 16 banks, the Russian ones from the archived list at `old.cba.am` |

The State Register allows every path in `robots.txt` and shows no CAPTCHA; its entries are public and each `official` name carries the address of its page in `source_url`. The snapshot is three years older than the site: a name from it is used only when the snapshot's Armenian name is a spelling SRC published for that TIN, and English names typed in Cyrillic are left out. Of the 3,137 ranked TINs 159 are not in the snapshot; the site was asked for them.

See the generated [complete source inventory](inventory.md) for every URL, title, period, edition, sheet count and cell count.
