# Armenia major taxpayer data

**English** | [Հայերեն](README.hy.md) | [Русский](README.ru.md)

A reproducible collector, trilingual [DuckDB](https://duckdb.org/) database and documentation for taxpayer information lists published by the State Revenue Committee of the Republic of Armenia (SRC) in [Information on taxpayers](https://www.src.am/am/getMenusContents/120).

The SRC pages were collected on 3 December 2026. The snapshot contains **160 files**: **109 workbooks** (106 XLSX and 3 XLS) with **266 worksheets** and **2,210,694 source cells**, plus **51 PDF documents**. It covers 2018–2026 and includes 43 quarterly first-1000-major-taxpayer publications, annual profit/income-tax, arrears, losses and unregistered-employment lists, mining exports/payments, serviced-taxpayer registers, two legacy inspection reports and one electronic-reporting note. Eight workbooks published as page attachments (microenterprise declarations, deregistration lists, cash registers and taxpayers liquidated in 2017) are stored cell by cell and have no normalized table yet; the 51 PDF lists of diplomatic missions are catalogued and checksummed but not parsed.

## Deliverables

- `data/arm_tax_major.duckdb` — normalized tables, trilingual analytical views, translations, quality checks and a copy of every source cell (values, formulas, value types, number formats and merged ranges);
- `data/raw/files/` — all original workbooks and PDF documents; `data/raw/pages/` — the Armenian, English and Russian source pages and decoded `window.menus` manifests;
- `data/catalog/` — versioned JSON source manifests with URLs, periods, editions, sizes and SHA-256 checksums;
- `data/catalog/karg_companies.json` — resumable source-backed EN/RU names and detailed NACE codes for 3,169 TINs found in any major-taxpayer edition;
- `data/translations/` — persistent Armenian–English–Russian translation memory and terminology overrides;
- `data/reference/` — generated English and Russian names and NACE sectors of the 3,137 taxpayers of the major-taxpayer rankings, with register caches and a review queue; reference data, not SRC data;
- `docs/` — English, Armenian and Russian guides, executable Jupyter notebooks, generated source inventories and a complete data dictionary.

The database contains **151,931 taxpayer list rows**, including **43,000 major-taxpayer rows**, plus 99 mining export rows, 145 mining taxpayer worksheets, 6,479 mining tax/payment rows, 265 state-duty rows and 6,316 inspection events. Every major-taxpayer publication has exactly 1000 ranks. Four registry lists published as attachments add **217,675 rows**: microenterprise declarations for 2023–2025, taxpayers and cash registers subject to deregistration, and taxpayers liquidated in 2017.

## Download and release

The collected raw documents and DuckDB database are versioned with the repository; `*.duckdb` uses Git LFS. After cloning with Git LFS installed, run `git lfs pull` if the database was not retrieved automatically.

The [v0.1.0 release](https://github.com/opendataam/arm-tax-major/releases/tag/v0.1.0) also provides `arm_tax_major.duckdb.zst` (the full ZStandard-compressed database), `arm-tax-major-raw.zip` (all source pages and workbooks) and `SHA256SUMS`. The release was packaged before the page attachments were collected and holds the first 101 workbooks. Restore the downloaded database with:

```bash
zstd -d arm_tax_major.duckdb.zst -o arm_tax_major.duckdb
```

## Build

Python 3.10+ is required. `make install` uses `uv` when available and otherwise creates a standard virtual environment.

```bash
make install
make all       # catalog → fetch → build → enrich-karg → translate → final build → docs
make qc        # quality checks stored in qc_summary
make lint      # static checks
make test      # unit tests and checks of the built database
```

To rebuild from the collected snapshot without contacting SRC or a translation service:

```bash
make build
make docs
```

The first build discovers texts requiring translation. `make translate` uses Google Translate when available and automatically falls back to MyMemory after an HTTP 429 response. Both services are used without credentials. Results are saved in `data/translations/labels.csv`; subsequent builds are local. Terms in `data/translations/overrides.csv` take precedence. No translation has been reviewed by a person: `translation.reviewed` is false for every row, and `translation.method` tells how each one was produced.

## Query

Top ten taxpayers in the preferred edition of the 2025 annual ranking:

```bash
duckdb data/arm_tax_major.duckdb -readonly -c "
SELECT rank_no, taxpayer_tin, taxpayer_name_hy, location_en, total_1000_amd
FROM v_major_taxpayer_latest
WHERE reference_year = 2025 AND reference_month = 12
ORDER BY rank_no LIMIT 10"
```

Use the long view for trilingual metric names and source-cell lineage:

```sql
SELECT metric_hy, metric_en, metric_ru, unit_en, sum(value) AS value
FROM v_major_payment
WHERE reference_year = 2025 AND reference_month = 12
GROUP BY ALL ORDER BY metric_en;
```

Annual threshold and compliance lists contain membership, not individual tax amounts:

```sql
SELECT family_en, reference_year, count(*) AS taxpayers
FROM v_list_entry
WHERE family <> 'major_taxpayers'
GROUP BY ALL ORDER BY reference_year, family_en;
```

## Jupyter notebooks

Executable introductions with SQL queries, pandas DataFrames and Matplotlib charts are available in [English](docs/en/getting_started.ipynb), [Armenian](docs/hy/getting_started.ipynb) and [Russian](docs/ru/getting_started.ipynb).

From the repository root:

```bash
make install
make build       # only if the database is missing or needs an intentional rebuild
make notebooks   # start JupyterLab in docs/
```

Open the notebook for your language and choose **Run → Run All Cells**. To open the English notebook directly, run `python -m jupyterlab docs/en/getting_started.ipynb` in the activated environment. The notebooks locate `data/arm_tax_major.duckdb` automatically and connect to it read-only.

## Main objects

| object | contents |
|---|---|
| `v_major_taxpayer` | every published ranking row with nine payment measures in thousand AMD |
| `v_major_taxpayer_latest` | one complete preferred workbook per year-to-date period; recalculated files take precedence and editions never mix |
| `v_major_payment` | long-format payments with trilingual metrics and source coordinates |
| `v_list_entry` | major, annual threshold/compliance and serviced-taxpayer membership rows |
| `v_taxpayer`, `dim_taxpayer_name`, `dim_sector` | taxpayers keyed by TIN with every published spelling; generated English/Russian names and NACE sectors for every taxpayer of the preferred rankings |
| `v_taxpayer_industry`, `karg_company`, `dim_nace` | independent Karg names and detailed taxpayer–NACE links with source evidence and `karg_*` analytical fields |
| `v_registry_entry` | registry lists: microenterprise declarations, taxpayers and cash registers subject to deregistration, taxpayers liquidated in 2017 |
| `v_mining_export`, `mining_export_country` | product exports, quantities, customs values and translated destinations |
| `v_mining_tax_payment`, `v_mining_state_duty` | taxpayer-level mining payments and duties in AMD for every published edition, flagged with `is_preferred_edition` |
| `v_mining_tax_payment_latest`, `v_mining_state_duty_latest` | the same rows from one preferred workbook per reporting year; use them for totals |
| `v_inspection_event`, `v_summary_observation` | taxpayer-level inspections and normalized summary statistics |
| `meta_file`, `meta_sheet`, `raw_cell`, `raw_merged_range` | complete provenance and every source cell with its value type, number format and merged ranges |
| `v_sources`, `v_file_edition` | file inventory with link kind, upload time and the preferred edition of each period |
| `source_note`, `translation` | trilingual headings/notes and translation provenance |
| `qc_summary`, `qc_unmapped_numeric_cell` | repeatable data-quality controls |

See [database guide](docs/en/database.md), [source guide](docs/en/sources.md), [name and NACE enrichment](docs/en/enrichment.md), [data quality](docs/en/data_quality.md), [maintenance](docs/en/maintenance.md) and the [data dictionary](docs/data_dictionary.md).

## Repository layout

```
├── Makefile                    reproducible pipeline commands
├── pyproject.toml              Python package and dependencies
├── .github/workflows/ci.yml    lint, offline rebuild, tests and quality checks
├── src/arm_tax_major/
│   ├── catalog.py              SRC HTML/window.menus → versioned manifests
│   ├── fetch.py                downloads, XLSX/XLS/PDF validation and checksums
│   ├── workbook.py             streaming XLSX and legacy XLS readers
│   ├── parsers/                family-specific normalization
│   ├── translations.py         persistent hy/en/ru translation memory
│   ├── reference.py            generated names and sectors (with register.py and licences.py)
│   ├── karg.py                 resumable source-backed Karg names and detailed NACE codes
│   ├── build.py                atomic DuckDB rebuild and quality checks
│   └── docs.py                 generated inventories and data dictionary
├── sql/
│   ├── schema.sql              tables and catalog comments
│   ├── views.sql               trilingual and preferred-edition views
│   ├── taxpayers.sql           taxpayer dimension keyed by TIN
│   └── qc.sql                  quality checks
├── tests/                      unit tests and checks of the built database
├── data/
│   ├── catalog/                source manifests (versioned)
│   ├── translations/           translation memory and overrides (versioned)
│   ├── reference/              generated names and sectors, register caches (versioned)
│   ├── raw/                    collected source snapshot (versioned)
│   └── arm_tax_major.duckdb    working database (versioned via Git LFS)
└── docs/
    ├── en/, hy/, ru/           localized guides, notebooks and inventories
    └── data_dictionary.md      generated table and column reference
```

## Important caveats

- Values retain their published units; no implicit scaling is applied. Major rankings and mining customs values use thousand AMD; mining payments/duties and inspection results use AMD; the electronic-reporting note also uses million AMD, counts and percent.
- Empty cells, zero values and `X` placeholders are different. Empty cells are null in normalized tables; all original representations remain in `raw_cell`.
- Official taxpayer names and other proper nouns are not machine-translated. English company names supplied by mining workbooks are retained as source data.
- The exception is the 3,137 taxpayers of the preferred major-taxpayer rankings: their English and Russian names and NACE sectors (`taxpayer_name_en/ru`, `nace_section`) are generated reference data, not official SRC data, and no row has been reviewed by a person. Check `method`, `basis` and `confidence` before relying on them.
- Independent Karg `karg_*` fields cover 3,169 TINs from any ranking edition. They are source-backed secondary data, not official SRC data, and never replace the generated reference fields or mining source names.
- Original and recalculated editions are both preserved. `v_major_taxpayer_latest` selects an edition but does not turn cumulative quarters into monthly values.
- SRC published two workbooks for the 2022 mining payments and none for 2023: the 2023 heading links the first 2022 file. Both are preserved; totals must go through `is_preferred_edition` or the `*_latest` views, otherwise 2022 is counted twice.
- Registry lists (`v_registry_entry`) fill a column only for the families whose workbooks print it; the cash-register list has one row per device, so a TIN repeats. PDF documents have a `meta_file` row and no cells.
- One worksheet of the 2025 mining-payments workbook is hidden in Excel. It is loaded like the visible ones and flagged by `sheet_state = 'hidden'` in `v_mining_report`, `v_mining_tax_payment` and `v_mining_state_duty`.
- Some recent location fields contain full addresses rather than a region or city. They are preserved and translated as printed, not geocoded.
- No translation is represented as human-reviewed. The 216 terminology overrides were prepared without human review as well; `translation.reviewed` becomes true only for a row that a person marks in `overrides.csv`.

Data source: State Revenue Committee of the Republic of Armenia, <https://www.src.am>. Repository code is available under the [MIT License](LICENSE); source-data rights remain with the original publisher.
