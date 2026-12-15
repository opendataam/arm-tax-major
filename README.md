# Armenia major taxpayer data

**English** | [Հայերեն](README.hy.md) | [Русский](README.ru.md)

A reproducible collector, trilingual [DuckDB](https://duckdb.org/) database and documentation for taxpayer information lists published by the State Revenue Committee of the Republic of Armenia (SRC) in [Information on taxpayers](https://www.src.am/am/getMenusContents/120).

The snapshot collected on 3 December 2026 contains **101 workbooks** (98 XLSX and 3 XLS), **258 worksheets** and **1,074,670 source cells**. It covers 2018–2026 and includes 43 quarterly first-1000-major-taxpayer publications, annual profit/income-tax, arrears, losses and unregistered-employment lists, mining exports/payments, serviced-taxpayer registers, two legacy inspection reports and one electronic-reporting note.

## Deliverables

- `data/arm_tax_major.duckdb` — normalized tables, trilingual analytical views, translations, quality checks and a lossless copy of every source cell;
- `data/raw/files/` — all original workbooks; `data/raw/pages/` — the Armenian, English and Russian source pages and decoded `window.menus` manifests;
- `data/catalog/` — versioned JSON source manifests with URLs, periods, editions, sizes and SHA-256 checksums;
- `data/catalog/karg_companies.json` — resumable EN/RU/HY name and NACE enrichment snapshot for major-taxpayer TINs;
- `data/translations/` — persistent Armenian–English–Russian translation memory and curated terminology overrides;
- `docs/` — English, Armenian and Russian guides, executable Jupyter notebooks, generated source inventories and a complete data dictionary.

The database contains **151,931 taxpayer list rows**, including **43,000 major-taxpayer rows**, plus 99 mining export rows, 145 mining taxpayer worksheets, 6,479 mining tax/payment rows, 265 state-duty rows and 6,316 inspection events. Every major-taxpayer publication has exactly 1000 ranks. Version 0.2.0 adds EN/RU company names for all **3,169 major-taxpayer TINs** and NACE classifications where published by the enrichment source; the remaining 42,377 TINs are explicitly deferred for a later full-registry run.

## Download and release

The collected raw documents and DuckDB database are versioned with the repository; `*.duckdb` uses Git LFS. After cloning with Git LFS installed, run `git lfs pull` if the database was not retrieved automatically.

The [v0.2.0 release](https://github.com/opendataam/arm-tax-major/releases/tag/v0.2.0) also provides `arm_tax_major.duckdb.zst` (the full ZStandard-compressed database), `arm-tax-major-raw.zip` (all source pages and workbooks) and `SHA256SUMS`. Restore the downloaded database with:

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
```

To rebuild from the collected snapshot without contacting SRC or a translation service:

```bash
make build
make docs
```

The first build discovers texts requiring translation. `make translate` uses Google Translate when available and automatically falls back to MyMemory after an HTTP 429 response. Both services are used without credentials. Results are saved in `data/translations/labels.csv`; subsequent builds are local. Curated terms in `data/translations/overrides.csv` take precedence and are marked as reviewed. Other translations are explicitly marked as machine-generated.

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

Open the notebook for your language and choose **Run → Run All Cells**. To open the English notebook directly, run `.venv/bin/jupyter lab docs/en/getting_started.ipynb`. The notebooks locate `data/arm_tax_major.duckdb` automatically and connect to it read-only.

## Main objects

| object | contents |
|---|---|
| `v_taxpayer`, `v_taxpayer_industry` | canonical trilingual company names and normalized company–NACE links with explicit enrichment status |
| `v_major_taxpayer` | every published ranking row with nine payment measures in thousand AMD |
| `v_major_taxpayer_latest` | one complete preferred workbook per year-to-date period; recalculated files take precedence and editions never mix |
| `v_major_payment` | long-format payments with trilingual metrics and source coordinates |
| `v_list_entry` | major, annual threshold/compliance and serviced-taxpayer membership rows |
| `v_mining_export`, `mining_export_country` | product exports, quantities, customs values and translated destinations |
| `v_mining_tax_payment`, `v_mining_state_duty` | taxpayer-level mining payments and duties in AMD |
| `v_inspection_event`, `v_summary_observation` | taxpayer-level inspections and normalized summary statistics |
| `meta_file`, `meta_sheet`, `raw_cell` | complete provenance and lossless source data |
| `source_note`, `translation` | trilingual headings/notes and translation provenance |
| `qc_summary`, `qc_unmapped_numeric_cell` | repeatable data-quality controls |

See [database guide](docs/en/database.md), [source guide](docs/en/sources.md), [name and NACE enrichment](docs/en/enrichment.md), [data quality](docs/en/data_quality.md), [maintenance](docs/en/maintenance.md) and the [data dictionary](docs/data_dictionary.md).

## Repository layout

```
├── Makefile                    reproducible pipeline commands
├── pyproject.toml              Python package and dependencies
├── src/arm_tax_major/
│   ├── catalog.py              SRC HTML/window.menus → versioned manifests
│   ├── fetch.py                downloads, XLSX/XLS validation and checksums
│   ├── workbook.py             streaming XLSX and legacy XLS readers
│   ├── parsers/                family-specific normalization
│   ├── translations.py         persistent hy/en/ru translation memory
│   ├── build.py                atomic DuckDB rebuild and quality checks
│   └── docs.py                 generated inventories and data dictionary
├── sql/
│   ├── schema.sql              tables and catalog comments
│   ├── views.sql               trilingual and preferred-edition views
│   └── qc.sql                  quality checks
├── data/
│   ├── catalog/                source manifests (versioned)
│   ├── translations/           translation memory and overrides (versioned)
│   ├── raw/                    collected source snapshot (versioned)
│   └── arm_tax_major.duckdb    working database (versioned via Git LFS)
└── docs/
    ├── en/, hy/, ru/           localized guides, notebooks and inventories
    └── data_dictionary.md      generated table and column reference
```

## Important caveats

- Values retain their published units; no implicit scaling is applied. Major rankings and mining customs values use thousand AMD; mining payments/duties and inspection results use AMD; the electronic-reporting note also uses million AMD, counts and percent.
- Empty cells, zero values and `X` placeholders are different. Empty cells are null in normalized tables; all original representations remain in `raw_cell`.
- Official taxpayer names are preserved in Armenian and are not machine-translated by this repository. EN/RU names for the 3,169 major-taxpayer TINs and their NACE codes come from linked Karg source cards; English company names supplied by mining workbooks retain precedence. The remaining TINs are explicitly `deferred`, not assigned guessed names or industries.
- Original and recalculated editions are both preserved. `v_major_taxpayer_latest` selects an edition but does not turn cumulative quarters into monthly values.
- Some recent location fields contain full addresses rather than a region or city. They are preserved and translated as printed, not geocoded.
- Machine translations are not represented as human-reviewed; terminology overrides are the exception.

Data source: State Revenue Committee of the Republic of Armenia, <https://www.src.am>. No licence for repository code has been selected; source-data rights remain with the original publisher.
