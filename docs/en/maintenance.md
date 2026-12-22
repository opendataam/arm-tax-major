# Maintenance

## Commands

```bash
make install          # Python 3.12 virtual environment via uv, or the system Python fallback
make catalog          # refresh the three SRC pages and JSON manifests
make fetch            # validate/download every catalogued workbook and document
make build            # atomic local DuckDB rebuild
make translate        # fill missing translations through online services
make translate-local  # rule-based titles and addresses; optional local NLLB for the rest
make register         # read official names and licence lists for the largest taxpayers (State Register, Central Bank)
make register-live    # refresh every selected taxpayer online, ignoring cache and snapshot answers
make snapshot         # copy the records of those taxpayers from a register snapshot (SNAPSHOT=path/to/eregister.parquet)
make reference        # refresh the generated names and sectors in data/reference
make docs             # regenerate trilingual inventories and the data dictionary
make qc               # print database quality checks; fail on ERROR
make lint             # Ruff static checks
make test             # unit tests and checks of the built database
make all              # catalog → fetch → build → translate → build → docs
make clean            # remove only generated working/temporary DuckDB files
```

Make selects the virtual-environment interpreter on both POSIX and Windows. Direct `python` examples assume an activated environment.

`make all` runs an initial build to discover required texts before translating and a final build to embed translations. When `labels.csv` already covers all required strings, translation makes no network requests.

For a completely offline rebuild of the delivered snapshot use `make build && make docs && make qc`. The versioned catalog, translations, raw workbooks and DuckDB file are sufficient; DuckDB is stored through Git LFS. No network is needed after the Git LFS objects have been retrieved. `PYTHONPATH=src python -m arm_tax_major catalog --offline` rebuilds the three manifests from the saved pages without contacting SRC.

## Source refresh

1. Run `make catalog`. Review diffs in `data/catalog/pages.json`, `sections.json` and `files.json`. A file that disappeared from the page is not dropped: it stays in `files.json` with `is_listed = false` and is reported by the `delisted_files` check.
2. Run `make fetch`. The command writes each file to `.part`, validates the XLSX/ZIP members, the XLS/OLE2 signature or the PDF header and end-of-file marker and renames it only after success. Existing files with retained URL/checksum metadata are reused. `PYTHONPATH=src python -m arm_tax_major fetch --refresh` requests every listed file again and replaces a file whose content changed under the same URL; the previous copy remains in the Git history.
3. Run `make build`. A new layout either raises a parser error or leaves a non-formula numeric cell unconsumed, causing a fatal QC error. Do not suppress that check. A file of a family without a parser does not fail the build: its sheets are loaded as `raw_only` and reported by the `unparsed_sheets` warning.
4. Inspect the diff and source workbook, then adapt the owning parser under `src/arm_tax_major/parsers/`.
5. Translate new labels with `make translate` or `make translate-local`, rebuild and regenerate docs.
6. Run `make lint`, `make test`, `make qc` and representative SQL queries against the resulting file.

`file_id` is derived from content ID plus source path. Do not replace it with row order or original filename: both are unstable. Keep original and recalculated editions separate and update the ranking in `v_file_edition` only when the publication rules change.

## Parser ownership

- `parsers/lists.py` — major, annual and serviced-taxpayer list rows; major payment cells.
- `parsers/mining.py` — mining exports and the two distinct mining worksheet sections.
- `parsers/registries.py` — registry attachment lists; columns are located by header text.
- `parsers/inspections.py` — inspection detail/summary and electronic-reporting statistics.
- `parsers/common.py` — shared labels, identifiers, dates, source notes and consumed-cell bookkeeping.
- `workbook.py` — streaming XLSX and legacy XLS readers: values, formulas, value types, number formats, merged ranges and sheet visibility.
- `build.py` — provenance verification, raw-cell loading, localization, atomic replacement and QC orchestration.

Every parser must return a `ParseResult` and mark all consumed numeric coordinates. Text used in a normalized categorical field should be excluded from `source_note` to avoid treating it as a heading. Taxpayer proper names must remain untranslated.

When adding a table, update `sql/schema.sql`, the relevant view in `sql/views.sql`, `sql/qc.sql`, translation discovery in `translations.py`, the generated-doc prefixes in `docs.py` and all three localized database guides. Add comments to the SQL catalog rather than documenting a column only in Markdown. A new publication family needs a marker in `catalog.infer_family`, names in `parsers/common.py` (`FAMILY_NAMES`) and localized descriptions in `docs.py`; until it has a parser its sheets stay `raw_only`.

## Translation memory

`data/translations/labels.csv` is the persistent source of translated strings. `data/translations/overrides.csv` has priority and fixes terminology. Its `reviewed` column is the only source of `translation.reviewed`: set it to `true` for a row only after a person has checked that row. All 216 current rows are `false`. To correct a generated translation, add an override instead of editing `labels.csv`.

Online translation first tries the public Google endpoint. HTTP 429 switches to MyMemory; MyMemory has an anonymous daily quota and can stop before completion. Progress is saved every 20 requests, so rerunning resumes from existing values.

### Optional local fallback

The local command uses `entai2965/nllb-200-distilled-600M-ctranslate2` through CTranslate2 INT8 on CPU. The model is research-licensed CC-BY-NC and is not included in the repository. It is needed only when free-text phrases are still untranslated: `make translate-local` first applies the rule-based steps (structured titles and notes, address transliteration) and loads the model only if something remains. Using or rebuilding an existing snapshot never needs it.

Install optional dependencies:

```bash
uv pip install --python .venv -e '.[dev,local]'
# or, without uv: python -m pip install -e '.[dev,local]'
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

- structured English/Russian document titles generated from verified family/year/month/edition metadata, and structured notes whose dates, order numbers and amounts are parsed from the Armenian text; wording a rule does not recognize gets no rule-based translation;
- deterministic address transliteration with generic-term translation and common-location names, avoiding NLLB hallucinations on standalone geography;
- overrides for countries, products, acronyms, legal forms and tax terminology. NLLB handles the remaining multiword phrases, and likely hallucination markers abort the run for review.

Methods are recorded separately for each language. The model can be deleted after completion; retain `labels.csv` and `overrides.csv`.

## Reference names and sectors

The files in `data/reference/` are refreshed by three commands that are not part of `make all`; a build only loads `taxpayer_names.csv` and `taxpayer_sectors.csv` and derives the display names with the hand-written `name_case.csv` and `display_names.csv`. Each command takes `--year` and `--top` (2025 and 0 by default). The taxpayers are taken in one order — the annual ranking of that year by payments, then every other ranked TIN by its latest period — and `--top` cuts that list; 0 takes every ranked taxpayer.

- `make register` asks the State Register of Legal Entities (<https://e-register.moj.am>) by TIN and saves the printed English and Russian names in `register_names.csv`; it also reads the Central Bank licence lists into `cba_licences.csv`. The site is asked for the first 300 taxpayers of the selection and, further down, only for a TIN that the snapshot extract cannot answer — one absent from it, or filed there under an Armenian name that SRC never published — so run `make snapshot` first. The register allows every path in `robots.txt` and its search shows no CAPTCHA. The collector sends two requests per TIN, one page every 2.5 seconds, with a neutral User-Agent, and never asks again for a TIN that is in the cache. A branch or an institution that prints the TIN of its company is skipped; a TIN shared by two legal entities stays `ambiguous`. `make register-live` refreshes every selected TIN, including cached and snapshot answers, and records the check date in the resulting `official` name note. The live common-information page supplies names but no current industry code; sector evidence continues to come from the dated snapshot, licences and other reviewed sources.
- `make snapshot SNAPSHOT=path/to/eregister.parquet` copies the records of the same taxpayers from an offline snapshot of the register into `register_snapshot.csv`: register id, names and the declared activity code. The snapshot itself stays outside the repository, and names of sole proprietors are not copied.
- `make reference` rewrites the two reference files from these caches. It adds `official` names — the record read on the site, or the snapshot record when the site was not asked and the snapshot's Armenian name is a spelling SRC published — and the `mining_register`, `licence_register`, `state_register` and `name_keyword` sectors, then regenerates `review_queue.csv`, `review_sample.csv` and `uncertain_rows.csv`. A row marked `reviewed` is never replaced, and a hand-written row gives way only to stronger evidence: an official name, or a register-based sector for an `unknown`.

The other rows are written by hand or drafted with a language model; do not use NLLB or an online translator for names. After a person has checked a row, set `reviewed` to `true` in the CSV file: no command sets the flag. `review_queue.csv` and `uncertain_rows.csv` carry the payment-priority rank, annual payment, evidence URL and review flag; the disagreement queue is ordered by that priority. When a new ranking brings a TIN that the files do not hold, `reference_name_coverage` and `reference_sector_coverage` warn: run the three commands, draft the missing rows, then run `make build && make test && make qc`.

## Documentation and release checks

`make docs` writes generated files only: `docs/{en,hy,ru}/inventory.md` and `docs/data_dictionary.md`. The guides and README files are maintained manually in all three languages. Update counts, latest periods, known source discrepancies and translation instructions when behavior changes. `.github/workflows/ci.yml` runs the lint, an offline rebuild, the tests and the quality checks on every push to `main` and every pull request.

Before handing off a refresh:

```bash
make lint
make test
make qc
duckdb data/arm_tax_major.duckdb -readonly -c \
  "SELECT reference_year, reference_month, count(*) FROM v_major_taxpayer_latest GROUP BY ALL ORDER BY 1, 2"
```

## Release packaging

Run `make release-pack` after a verified build. This creates `data/release/arm_tax_major.duckdb.zst` and `data/release/arm-tax-major-raw.zip`, verifies the decompressed database SHA-256 and every ZIP member, and writes `SHA256SUMS`. The ZStandard CLI is required.

Check `git status` for accidental files. Raw sources and DuckDB belong in version control, with `*.duckdb` handled by Git LFS; models, release staging files and environment directories remain ignored. Source catalogs, translations, SQL, parser code and guides belong in version control as before.
