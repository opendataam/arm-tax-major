import json
import logging
from collections import defaultdict
from itertools import islice

import duckdb

from . import config, reference
from .address_translation import translate_address
from .parsers import parse_sheet
from .parsers.common import FAMILY_NAMES, MAJOR_METRICS, UNITS
from .translations import localize, translated, translation_map
from .utils import clean_text, read_json, sha256_file
from .workbook import open_workbook, range_bounds

log = logging.getLogger(__name__)
WORKBOOK_EXTENSIONS = {"xlsx", "xlsm", "xls"}


def insert(connection, table: str, records, batch_size: int = 5000) -> int:
    columns = [row[0] for row in connection.execute(f"DESCRIBE {table}").fetchall()]
    iterator = iter(records)
    total = 0
    while True:
        batch = list(islice(iterator, batch_size))
        if not batch:
            break
        values = [record.get(column) for record in batch for column in columns]
        row_placeholders = "(" + ", ".join("?" for _ in columns) + ")"
        placeholders = ", ".join(row_placeholders for _ in batch)
        connection.execute(f"INSERT INTO {table} VALUES {placeholders}", values)
        total += len(batch)
    return total


def boolean(value) -> bool:
    return value is True or str(value).casefold() in ("1", "true", "yes")


def load_static_dimensions(connection) -> None:
    insert(connection, "meta_language", [
        {"lang": "hy", "site_code": "am", "name_en": "Armenian", "name_native": "Հայերեն"},
        {"lang": "en", "site_code": "en", "name_en": "English", "name_native": "English"},
        {"lang": "ru", "site_code": "ru", "name_en": "Russian", "name_native": "Русский"},
    ])
    insert(connection, "dim_family", [
        {"family": family, "name_hy": names[0], "name_en": names[1], "name_ru": names[2], "description_en": names[3]}
        for family, names in FAMILY_NAMES.items()
    ])
    insert(connection, "dim_unit", [
        {"unit_code": code, "name_hy": names[0], "name_en": names[1], "name_ru": names[2]}
        for code, names in UNITS.items()
    ])
    insert(connection, "dim_major_metric", [
        {"metric_code": names[0], "source_col": col, "name_hy": names[1], "name_en": names[2],
         "name_ru": names[3], "unit_code": "thousand_amd"}
        for col, names in MAJOR_METRICS.items()
    ])


def load_reference(connection) -> None:
    """Load the NACE sections and the generated names and sectors; the files are validated while they are read."""
    sectors, names, labels = reference.database_records()
    insert(connection, "dim_sector", sectors)
    insert(connection, "reference_taxpayer_name", names)
    insert(connection, "reference_taxpayer_sector", labels)


def load_metadata(connection, translations) -> list[dict]:
    for table, filename in (("meta_page", "pages.json"), ("meta_section", "sections.json"), ("meta_file", "files.json")):
        records = read_json(config.CATALOG_DIR / filename, [])
        localize(records, translations)
        insert(connection, table, records)
    files = read_json(config.CATALOG_DIR / "files.json", [])
    return sorted(files, key=lambda record: (
        record.get("reference_year") or 0, record.get("reference_month") or 0, record["family"], record["file_id"],
    ))


def raw_record(file_id: str, sheet_index: int, cell) -> dict:
    numeric = isinstance(cell.value, (int, float)) and not isinstance(cell.value, bool)
    return {
        "file_id": file_id, "sheet_index": sheet_index, "row_num": cell.row, "col_num": cell.col,
        "cell_ref": cell.ref, "cell_type": cell.cell_type,
        "value_text": cell.value if isinstance(cell.value, str) else None,
        "value_number": float(cell.value) if numeric else None,
        "value_bool": cell.value if isinstance(cell.value, bool) else None,
        "formula": cell.formula, "number_format": cell.number_format,
    }


def transliterate_addresses(records: list[dict], cache: dict) -> None:
    """Fill address_en and address_ru by rule.

    The registry lists hold tens of thousands of addresses; the transliteration is deterministic,
    so it is computed at build time instead of being stored in the translation memory.
    """
    for record in records:
        source = record.get("address_hy")
        if not source:
            continue
        if source not in cache:
            cache[source] = {lang: translate_address(source, lang) or None for lang in ("en", "ru")}
        record["address_en"], record["address_ru"] = cache[source]["en"], cache[source]["ru"]


def insert_result(connection, result, translations, addresses: dict) -> None:
    transliterate_addresses(result.registry_entries, addresses)
    targets = (
        ("entries", "list_entry"), ("major_payments", "major_payment"),
        ("registry_entries", "registry_entry"),
        ("exports", "mining_export"), ("export_countries", "mining_export_country"),
        ("mining_reports", "mining_report"), ("mining_tax_payments", "mining_tax_payment"),
        ("mining_state_duties", "mining_state_duty"), ("inspection_events", "inspection_event"),
        ("summary_observations", "summary_observation"), ("notes", "source_note"),
    )
    for attribute, table in targets:
        records = getattr(result, attribute)
        localize(records, translations)
        insert(connection, table, records)


def process_file(connection, file: dict, translations, locations: dict, addresses: dict) -> None:
    path = config.ROOT / file["local_path"]
    if not path.exists():
        raise FileNotFoundError(path)
    if file.get("size_bytes") and path.stat().st_size != file["size_bytes"]:
        raise ValueError(f"Size changed for {path}")
    if file.get("sha256") and sha256_file(path) != file["sha256"]:
        raise ValueError(f"SHA-256 changed for {path}")
    if file["ext"] not in WORKBOOK_EXTENSIONS:
        return  # documents such as PDF are catalogued and checksummed, not parsed
    with open_workbook(path) as workbook:
        for sheet in workbook.sheets:
            rows = defaultdict(dict)
            numeric = {}
            formula_coords = set()
            raw_batch = []
            n_cells = 0
            for cell in workbook.iter_cells(sheet):
                n_cells += 1
                if cell.formula:
                    formula_coords.add((cell.row, cell.col))
                raw_batch.append(raw_record(file["file_id"], sheet["index"], cell))
                if len(raw_batch) >= 10000:
                    insert(connection, "raw_cell", raw_batch)
                    raw_batch.clear()
                if cell.value is not None:
                    rows[cell.row][cell.col] = cell.value
                    if isinstance(cell.value, (int, float)) and not isinstance(cell.value, bool):
                        numeric[cell.row, cell.col] = float(cell.value)
            if raw_batch:
                insert(connection, "raw_cell", raw_batch)
            insert(connection, "raw_merged_range", [
                dict(zip(("first_row", "first_col", "last_row", "last_col"), range_bounds(ref)),
                     file_id=file["file_id"], sheet_index=sheet["index"], range_ref=ref)
                for ref in dict.fromkeys(sheet.get("merged_ranges") or [])
            ])
            result = parse_sheet(file, sheet, rows)
            insert_result(connection, result, translations, addresses)
            for record in result.locations:
                locations[record["location_id"]] = record
            unmapped = [
                {"file_id": file["file_id"], "sheet_index": sheet["index"], "row_num": row, "col_num": col,
                 "value": value, "reason": "auxiliary_formula" if (row, col) in formula_coords else f"not_consumed_by_{file['family']}_parser"}
                for (row, col), value in numeric.items()
                if result.parse_status == "parsed" and (row, col) not in result.consumed_numeric
            ]
            insert(connection, "qc_unmapped_numeric_cell", unmapped)
            title_hy = None if file["family"] == "mining_payments" else clean_text(sheet["name"])
            insert(connection, "meta_sheet", [{
                "file_id": file["file_id"], "sheet_index": sheet["index"], "sheet_name": sheet["name"],
                "sheet_state": sheet["state"], "sheet_type": result.sheet_type, "title_hy": title_hy,
                "title_en": translated(translations, title_hy, "en"), "title_ru": translated(translations, title_hy, "ru"),
                "source_rows": len(rows), "n_cells": n_cells, "numeric_cells": len(numeric),
                "parsed_rows": result.parsed_rows, "target_table": result.target_table, "parse_status": result.parse_status,
            }])


def load_enrichment(connection) -> None:
    records = read_json(config.CATALOG_DIR / "karg_companies.json", [])
    source_records = []
    industries = []
    nace = {}
    for record in records:
        codes = record.get("nace_codes") or ([record["nace_code"]] if record.get("nace_code") else [])
        source_records.append({
            "taxpayer_tin": record["taxpayer_tin"],
            "name_hy": record.get("name_hy"),
            "name_en": record.get("name_en"),
            "name_ru": record.get("name_ru"),
            "nace_code": record.get("nace_code"),
            "nace_name_hy": record.get("nace_name_hy"),
            "nace_name_en": record.get("nace_name_en"),
            "nace_name_ru": record.get("nace_name_ru"),
            "nace_codes_json": json.dumps(codes, ensure_ascii=False),
            "source_url_hy": record.get("source_url_hy"),
            "nace_hy_source_url": record.get("nace_hy_source_url"),
            "source_url_en": record.get("source_url_en"),
            "source_url_ru": record.get("source_url_ru"),
            "fetched_at": record["fetched_at"],
            "hy_sha256": record.get("hy_sha256"),
            "en_sha256": record.get("en_sha256"),
            "ru_sha256": record.get("ru_sha256"),
            "status": record["status"],
            "errors_json": json.dumps(record.get("errors") or {}, ensure_ascii=False),
        })
        for code in codes:
            if code not in nace:
                nace[code] = {
                    "nace_code": code,
                    "section_code": code[0],
                    "name_hy": record.get("nace_name_hy"),
                    "name_en": record.get("nace_name_en"),
                    "name_ru": record.get("nace_name_ru"),
                }
            else:
                for lang in ("hy", "en", "ru"):
                    if not nace[code][f"name_{lang}"] and record.get(f"nace_name_{lang}"):
                        nace[code][f"name_{lang}"] = record[f"nace_name_{lang}"]
            industries.append({
                "taxpayer_tin": record["taxpayer_tin"],
                "nace_code": code,
                "is_primary": code == record.get("nace_code"),
                "source_url": record.get("source_url_en") or record.get("source_url_ru") or record.get("source_url_hy"),
            })
    insert(connection, "karg_company", source_records)
    insert(connection, "dim_nace", nace.values())
    insert(connection, "taxpayer_industry", industries)
    log.info("Loaded %d Karg company records and %d NACE codes", len(source_records), len(nace))


def build() -> None:
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    temporary = config.DATA_DIR / "arm_tax_major.building.duckdb"
    temporary.unlink(missing_ok=True)
    connection = duckdb.connect(str(temporary))
    translations = translation_map()
    locations = {}
    addresses = {}
    try:
        connection.execute("PRAGMA disable_progress_bar")
        connection.execute((config.SQL_DIR / "schema.sql").read_text(encoding="utf-8"))
        load_static_dimensions(connection)
        files = load_metadata(connection, translations)
        if not files:
            raise RuntimeError("The source catalogue is empty")
        for index, file in enumerate(files, 1):
            process_file(connection, file, translations, locations, addresses)
            log.info("[%d/%d] parsed %s", index, len(files), file["file_id"])
        localized_locations = list(locations.values())
        localize(localized_locations, translations)
        insert(connection, "dim_location", localized_locations)
        insert(connection, "translation", [
            {"text_id": record["text_id"], "hy": source_text, "en": record.get("en") or None,
             "ru": record.get("ru") or None, "method": record.get("method") or None,
             "reviewed": boolean(record.get("reviewed"))}
            for source_text, record in sorted(translations.items())
        ])
        load_reference(connection)
        load_enrichment(connection)
        connection.execute((config.SQL_DIR / "views.sql").read_text(encoding="utf-8"))
        connection.execute((config.SQL_DIR / "taxpayers.sql").read_text(encoding="utf-8"))
        connection.execute((config.SQL_DIR / "qc.sql").read_text(encoding="utf-8"))
        counts = dict(connection.execute("SELECT check_name, details FROM qc_summary").fetchall())
        errors = connection.execute("SELECT check_name, details FROM qc_summary WHERE status = 'ERROR'").fetchall()
        connection.close()
        if errors:
            raise RuntimeError(f"Database quality checks failed: {errors}")
        temporary.replace(config.DUCKDB_PATH)
        log.info("Built %s: %s, %s, %s", config.DUCKDB_PATH, counts.get("raw_cells"),
                 counts.get("list_entries"), counts.get("source_sheets"))
    except Exception:
        connection.close()
        temporary.unlink(missing_ok=True)
        raise


def print_qc() -> None:
    if not config.DUCKDB_PATH.exists():
        raise FileNotFoundError("Build the database first")
    connection = duckdb.connect(str(config.DUCKDB_PATH), read_only=True)
    rows = connection.execute("SELECT check_name, status, details FROM qc_summary ORDER BY check_name").fetchall()
    connection.close()
    for name, status, details in rows:
        print(f"{status:5} {name:28} {details}")
    if any(status == "ERROR" for _, status, _ in rows):
        raise RuntimeError("Database has failed quality checks")
