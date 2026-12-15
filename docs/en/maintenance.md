# Maintenance

## Commands

```bash
make install          # Python 3.12 virtual environment via uv, or the system Python fallback
make catalog          # refresh the three SRC pages and JSON manifests
make fetch            # validate/download every catalogued workbook
make build            # atomic local DuckDB rebuild
make enrich-karg      # refresh major-taxpayer EN/RU names and NACE from Karg
make translate        # fill missing translations through online services
make translate-local  # fill missing translations with optional local NLLB
make docs             # regenerate trilingual inventories and the data dictionary
make qc               # print database quality checks; fail on ERROR
make lint             # Ruff static checks
make all              # catalog → fetch → build → enrich-karg → translate → build → docs
make clean            # remove only generated working/temporary DuckDB files
```

`make all` runs an initial build to discover required texts and target major-taxpayer TINs before enrichment and translation, then a final build to embed both. When `labels.csv` and `karg_companies.json` already cover all required strings and target TINs, these steps make no network requests.

For a completely offline rebuild of the delivered snapshot use `make build && make docs && make qc`. The versioned catalog, translations, raw workbooks and DuckDB file are sufficient; DuckDB is stored through Git LFS. No network is needed after the Git LFS objects have been retrieved.

## Source refresh

1. Run `make catalog`. Review diffs in `data/catalog/pages.json`, `sections.json` and `files.json`.
2. Run `make fetch`. The command writes each file to `.part`, validates the XLSX/ZIP members or XLS/OLE2 signature and renames it only after success. Existing files with retained URL/checksum metadata are reused.
3. Run `make build`. A new layout either raises a parser error or leaves a non-formula numeric cell unconsumed, causing a fatal QC error. Do not suppress that check.
4. Inspect the diff and source workbook, then adapt the owning parser under `src/arm_tax_major/parsers/`.
5. Run `make enrich-karg` to collect missing major-taxpayer names and NACE records, then translate new labels with `make translate` or `make translate-local`, rebuild and regenerate docs.
6. Run `make lint`, `make qc` and representative SQL queries against the resulting file.

`file_id` is derived from content ID plus source path. Do not replace it with row order or original filename: both are unstable. Keep original and recalculated editions separate and update `v_major_taxpayer_latest` only when the publication rules change.

## Parser ownership

- `parsers/lists.py` — major, annual and serviced-taxpayer list rows; major payment cells.
- `parsers/mining.py` — mining exports and the two distinct mining worksheet sections.
- `parsers/inspections.py` — inspection detail/summary and electronic-reporting statistics.
- `parsers/common.py` — shared labels, identifiers, dates, source notes and consumed-cell bookkeeping.
- `build.py` — provenance verification, raw-cell loading, localization, atomic replacement and QC orchestration.

Every parser must return a `ParseResult` and mark all consumed numeric coordinates. Text used in a normalized categorical field should be excluded from `source_note` to avoid treating it as a heading. Taxpayer proper names must remain untranslated.

When adding a table, update `sql/schema.sql`, the relevant view in `sql/views.sql`, `sql/qc.sql`, translation discovery in `translations.py`, the generated-doc prefixes in `docs.py` and all three localized database guides. Add comments to the SQL catalog rather than documenting a column only in Markdown.

## Translation memory

`data/translations/labels.csv` is the persistent source of translated strings. `data/translations/overrides.csv` has priority and is intended for reviewed terminology. Do not edit generated translations to pretend they were reviewed: add an override instead.

Online translation first tries the public Google endpoint. HTTP 429 switches to MyMemory; MyMemory has an anonymous daily quota and can stop before completion. Progress is saved every 20 requests, so rerunning resumes from existing values.

### Optional local fallback

The local command uses `entai2965/nllb-200-distilled-600M-ctranslate2` through CTranslate2 INT8 on CPU. The model is research-licensed CC-BY-NC and is not included in the repository. It is needed only to refresh translations, not to use or rebuild an existing snapshot.

Install optional dependencies:

```bash
uv pip install --python .venv/bin/python -e '.[dev,local]'
# or, without uv: .venv/bin/python -m pip install -e '.[dev,local]'
```

Download the model files into the ignored directory:

```bash
mkdir -p data/models/nllb
for file in config.json shared_vocabulary.json sentencepiece.bpe.model model.bin; do
  curl -L --fail --retry 4 -o "data/models/nllb/$file" \
    "https://huggingface.co/entai2965/nllb-200-distilled-600M-ctranslate2/resolve/main/$file"
done
make translate-local
```

The local translator uses three safeguards:

- structured English/Russian document titles generated from verified family/year/month/edition metadata;
- deterministic address transliteration with generic-term translation and common-location names, avoiding NLLB hallucinations on standalone geography;
- curated overrides for countries, products, acronyms, legal forms and tax terminology. NLLB handles the remaining multiword phrases, and likely hallucination markers abort the run for review.

Methods are recorded separately for each language. The model can be deleted after completion; retain `labels.csv` and `overrides.csv`.

## Documentation and release checks

`make docs` writes generated files only: `docs/{en,hy,ru}/inventory.md` and `docs/data_dictionary.md`. The guides and README files are maintained manually in all three languages. Update counts, latest periods, known source discrepancies and translation instructions when behavior changes.

Before handing off a refresh:

```bash
make lint
make qc
duckdb data/arm_tax_major.duckdb -readonly -c \
  "SELECT reference_year, reference_month, count(*) FROM v_major_taxpayer_latest GROUP BY ALL ORDER BY 1, 2"
```

For the enrichment source, scope, status semantics and SQL examples, see [Taxpayer names and NACE enrichment](enrichment.md).

## Release packaging

Run `make release-pack` after a verified build. This creates `data/release/arm_tax_major.duckdb.zst` and `data/release/arm-tax-major-raw.zip`, verifies the decompressed database SHA-256 and every ZIP member, and writes `SHA256SUMS`. The raw ZIP also includes `data/catalog/karg_companies.json` when present. The ZStandard CLI is required.

Check `git status` for accidental files. Raw sources and DuckDB belong in version control, with `*.duckdb` handled by Git LFS; models, release staging files and environment directories remain ignored. Source catalogs, translations, SQL, parser code and guides belong in version control as before.
