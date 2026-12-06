import csv
import html
import logging
import re

import duckdb

from . import config
from .http import Client
from .utils import clean_text, stable_id

log = logging.getLogger(__name__)
LABELS_PATH = config.TRANSLATIONS_DIR / "labels.csv"
OVERRIDES_PATH = config.TRANSLATIONS_DIR / "overrides.csv"
FIELDS = ("text_id", "hy", "en", "ru", "method", "reviewed")
ENDPOINT = "https://translate.googleapis.com/translate_a/single"
MYMEMORY_ENDPOINT = "https://api.mymemory.translated.net/get"


def contains_armenian(value) -> bool:
    return bool(value and re.search(r"[\u0531-\u0587]", value))


def read_csv(path) -> dict[str, dict]:
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as stream:
        return {record["hy"]: record for record in csv.DictReader(stream) if record.get("hy")}


def translation_map() -> dict[str, dict]:
    records = read_csv(LABELS_PATH)
    for source_text, override in read_csv(OVERRIDES_PATH).items():
        # An override has priority, but it counts as reviewed only when a person has said so in its own row.
        reviewed = (override.get("reviewed") or "").strip().casefold() in ("1", "true", "yes")
        records[source_text] = {
            "text_id": stable_id("translation", source_text), "hy": source_text,
            "en": override.get("en"), "ru": override.get("ru"),
            "method": "manual_override", "reviewed": "true" if reviewed else "false",
        }
    return records


def translated(records, source_text, lang: str):
    if source_text is None or lang == "hy":
        return source_text
    if not contains_armenian(source_text):
        return source_text
    record = records.get(source_text)
    return (record.get(lang) or None) if record else None


def localize(records: list[dict], translations: dict) -> None:
    for record in records:
        for key, value in list(record.items()):
            if not key.endswith("_hy") or key == "taxpayer_name_hy":
                continue
            base = key[:-3]
            for lang in ("en", "ru"):
                target = f"{base}_{lang}"
                if not record.get(target):
                    record[target] = translated(translations, value, lang)


def required_texts(db_path=None) -> list[str]:
    db_path = db_path or config.DUCKDB_PATH
    connection = duckdb.connect(str(db_path), read_only=True)
    queries = [
        "SELECT title_hy FROM meta_file",
        "SELECT title_hy FROM meta_section",
        "SELECT s.title_hy FROM meta_sheet s JOIN meta_file f USING (file_id) WHERE f.family <> 'mining_payments'",
        "SELECT name_hy FROM dim_location",
        "SELECT tax_office_hy FROM list_entry UNION ALL SELECT taxpayer_status_hy FROM list_entry UNION ALL SELECT legal_form_hy FROM list_entry",
        "SELECT legal_form_hy FROM registry_entry",
        "SELECT product_hy FROM mining_export UNION ALL SELECT unit_hy FROM mining_export UNION ALL SELECT notes_hy FROM mining_export",
        "SELECT country_hy FROM mining_export_country",
        "SELECT tax_name_hy FROM mining_tax_payment UNION ALL SELECT notes_hy FROM mining_tax_payment",
        "SELECT duty_name_hy FROM mining_state_duty UNION ALL SELECT notes_hy FROM mining_state_duty",
        "SELECT event_type_hy FROM inspection_event UNION ALL SELECT legal_form_hy FROM inspection_event UNION ALL SELECT tax_regime_hy FROM inspection_event",
        "SELECT category_hy FROM summary_observation UNION ALL SELECT group_hy FROM summary_observation UNION ALL SELECT measure_hy FROM summary_observation",
        "SELECT note_hy FROM source_note",
    ]
    texts = set()
    for query in queries:
        texts.update(row[0] for row in connection.execute(query).fetchall())
    connection.close()
    return sorted({clean_text(text) for text in texts if contains_armenian(text)})


def write_labels(records: dict[str, dict]) -> None:
    LABELS_PATH.parent.mkdir(parents=True, exist_ok=True)
    with LABELS_PATH.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        for source_text in sorted(records):
            record = records[source_text]
            writer.writerow({field: record.get(field, "") for field in FIELDS})


def decode_response(payload) -> str:
    return clean_text(html.unescape("".join(segment[0] for segment in payload[0] if segment and segment[0])))


def translate_mymemory(client: Client, source_text: str, lang: str) -> str:
    response = client.get(MYMEMORY_ENDPOINT, params={"q": source_text, "langpair": f"hy|{lang}"})
    payload = response.json()
    if payload.get("responseStatus") != 200:
        raise RuntimeError(f"MyMemory translation failed: {payload.get('responseDetails')}")
    target = clean_text(html.unescape(payload.get("responseData", {}).get("translatedText", "")))
    if not target or payload.get("quotaFinished"):
        raise RuntimeError(f"MyMemory returned no usable {lang} translation for {source_text!r}")
    return target


def translate(offline: bool = False) -> None:
    texts = required_texts()
    existing = read_csv(LABELS_PATH)
    overrides = read_csv(OVERRIDES_PATH)
    records = {}
    pending = []
    for source_text in texts:
        record = existing.get(source_text, {
            "text_id": stable_id("translation", source_text), "hy": source_text,
            "en": "", "ru": "", "method": "", "reviewed": "false",
        })
        record["hy"] = source_text
        record["text_id"] = stable_id("translation", source_text)
        records[source_text] = record
        for lang in ("en", "ru"):
            if not record.get(lang) and source_text not in overrides:
                pending.append((source_text, lang))
    log.info("Translation memory: %d texts, %d missing translations", len(records), len(pending))
    if offline:
        write_labels(records)
        return
    client = Client(delay=0.35)
    google_available = True
    try:
        for index, (source_text, lang) in enumerate(pending, 1):
            provider = "google"
            target = None
            if google_available:
                try:
                    response = client.get(ENDPOINT, params={"client": "gtx", "sl": "hy", "tl": lang, "dt": "t", "q": source_text})
                    target = decode_response(response.json())
                except RuntimeError as error:
                    response = getattr(error.__cause__, "response", None)
                    if response is None or response.status_code != 429:
                        raise
                    google_available = False
                    log.warning("Google Translate is rate-limited (HTTP 429); using MyMemory for remaining translations")
            if target is None:
                provider = "mymemory"
                target = translate_mymemory(client, source_text, lang)
            if not target:
                raise ValueError(f"Empty {lang} translation for {source_text!r}")
            record = records[source_text]
            record[lang] = target
            methods = {part for part in record.get("method", "").split("+") if part}
            methods.add(f"{provider}_{lang}")
            record["method"] = "+".join(sorted(methods))
            if index % 20 == 0 or index == len(pending):
                write_labels(records)
                log.info("Translated %d/%d missing strings", index, len(pending))
    finally:
        write_labels(records)
