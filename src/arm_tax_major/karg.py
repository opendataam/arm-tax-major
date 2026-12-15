import hashlib
import json
import logging
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone

import duckdb
import requests
from lxml import etree, html

from . import config
from .utils import clean_text, read_json, utc_now, write_json

log = logging.getLogger(__name__)
CATALOG_PATH = config.CATALOG_DIR / "karg_companies.json"
BASE_URL = "https://karg.am/company"
LANGUAGES = {
    "en": {"name": "Name", "tin": "TIN", "nace": "NACE Code"},
    "ru": {"name": "Название", "tin": "ИНН", "nace": "Код NACE"},
    "hy": {"name": "Անվանում", "tin": "ՀՎՀՀ", "nace": "NACE ծածկագիր"},
}
NACE_PATTERN = re.compile(r"[A-Z]\d{2}(?:[. ]\d{1,2}){0,2}")


def merged_nace_codes(record: dict) -> list[str]:
    codes = [record["nace_code"]] if record.get("nace_code") else []
    for key in ("nace_codes_en", "nace_codes_ru", "nace_codes_hy", "nace_codes"):
        codes.extend(record.get(key) or [])
    return list(dict.fromkeys(codes))


def database_record(record: dict) -> dict:
    codes = merged_nace_codes(record)
    return {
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
    }


class RateLimiter:
    def __init__(self, rate: float):
        self.interval = 1.0 / rate
        self.lock = threading.Lock()
        self.next_start = 0.0

    def wait(self) -> None:
        with self.lock:
            now = time.monotonic()
            delay = max(0.0, self.next_start - now)
            self.next_start = max(now, self.next_start) + self.interval
        if delay:
            time.sleep(delay)

    def backoff(self, seconds: float) -> None:
        with self.lock:
            self.next_start = max(self.next_start, time.monotonic() + seconds)


def normalize_nace(raw_nace: str | None):
    codes = [code.replace(" ", ".") for code in NACE_PATTERN.findall(raw_nace or "")]
    nace_name = NACE_PATTERN.sub("", raw_nace or "")
    nace_name = clean_text(nace_name.lstrip("—-:;,. "))
    return codes, nace_name


def parse_company_page(content: bytes, lang: str, expected_tin: str) -> dict:
    tree = html.fromstring(content.decode("utf-8"))
    fields = {}
    for node in tree.xpath("//dt"):
        value_node = node.getnext()
        if value_node is not None:
            fields[clean_text(node.text_content())] = clean_text(value_node.text_content())
    labels = LANGUAGES[lang]
    if fields.get(labels["tin"]) != expected_tin:
        raise ValueError(f"Company TIN mismatch or page not found for {expected_tin} ({lang})")
    name = fields.get(labels["name"])
    if not name:
        raise ValueError(f"Company name not found for {expected_tin} ({lang})")
    raw_nace = fields.get(labels["nace"])
    codes, nace_name = normalize_nace(raw_nace)
    return {"name": name, "nace_raw": raw_nace, "nace_codes": codes, "nace_name": nace_name}


def target_tins() -> list[str]:
    connection = duckdb.connect(str(config.DUCKDB_PATH), read_only=True)
    rows = connection.execute("SELECT DISTINCT taxpayer_tin FROM list_entry WHERE family = 'major_taxpayers' ORDER BY 1").fetchall()
    connection.close()
    return [row[0] for row in rows]


def catalog_issues(connection, require_complete: bool = False) -> list[str]:
    records = read_json(CATALOG_PATH, [])
    if not records:
        return ["Karg catalogue is missing or empty"] if require_complete else []
    issues = []
    catalogued = [record["taxpayer_tin"] for record in records]
    if len(catalogued) != len(set(catalogued)):
        issues.append("Karg catalogue contains duplicate TINs")
    by_tin = {record["taxpayer_tin"]: database_record(record) for record in records}
    targets = {row[0] for row in connection.execute(
        "SELECT DISTINCT taxpayer_tin FROM list_entry WHERE family = 'major_taxpayers'"
    ).fetchall()}
    missing = targets - set(by_tin)
    if missing:
        issues.append(f"Karg catalogue misses {len(missing)} major-taxpayer TINs")
    incomplete = [tin for tin in targets & set(by_tin)
                  if not by_tin[tin]["name_en"] or not by_tin[tin]["name_ru"] or by_tin[tin]["status"] in {"partial", "error"}]
    if incomplete:
        issues.append(f"Karg catalogue has {len(incomplete)} incomplete major-taxpayer records")
    try:
        columns = [row[0] for row in connection.execute("DESCRIBE karg_company").fetchall()]
        stored = {}
        for values in connection.execute("SELECT * FROM karg_company").fetchall():
            row = dict(zip(columns, values))
            stored[row["taxpayer_tin"]] = {
                key: value.astimezone(timezone.utc).isoformat() if isinstance(value, datetime) else value
                for key, value in row.items()
            }
    except duckdb.CatalogException:
        return issues + ["DuckDB has no karg_company table; rebuild the database"]
    if set(stored) != set(by_tin):
        issues.append(f"DuckDB Karg TIN set differs from the catalogue ({len(stored)} stored, {len(by_tin)} catalogued)")
    changed = [tin for tin in set(stored) & set(by_tin) if stored[tin] != by_tin[tin]]
    if changed:
        issues.append(f"DuckDB Karg rows differ from the catalogue for {len(changed)} TINs; rebuild the database")
    return issues


def validate_database(path=config.DUCKDB_PATH, require_complete: bool = True) -> None:
    connection = duckdb.connect(str(path), read_only=True)
    try:
        issues = catalog_issues(connection, require_complete=require_complete)
    finally:
        connection.close()
    if issues:
        raise RuntimeError("Karg release validation failed: " + "; ".join(issues))


def save_records(records: dict[str, dict]) -> None:
    temporary = CATALOG_PATH.with_suffix(".tmp")
    write_json(temporary, [records[tin] for tin in sorted(records)])
    temporary.replace(CATALOG_PATH)


def upgrade_record(record: dict) -> dict:
    for lang in LANGUAGES:
        if record.get(f"nace_raw_{lang}"):
            codes, name = normalize_nace(record[f"nace_raw_{lang}"])
            record[f"nace_codes_{lang}"] = codes
            record[f"nace_name_{lang}"] = name
    codes = merged_nace_codes(record)
    record["nace_codes"] = codes
    record["nace_code"] = codes[0] if codes else None
    return record


def fetch_company(tin: str, get_session, limiter: RateLimiter, fetched_at: str) -> dict:
    session = get_session()
    record = {"taxpayer_tin": tin, "fetched_at": fetched_at, "status": "enriched", "errors": {}}
    for lang in ("en", "ru"):
        url = f"{BASE_URL}/{tin}?lang={lang}"
        error = None
        for attempt in range(4):
            try:
                limiter.wait()
                response = session.get(url, timeout=20)
                if response.status_code == 429:
                    limiter.backoff(30)
                    raise requests.HTTPError("HTTP 429", response=response)
                if response.status_code >= 500:
                    raise requests.HTTPError(f"HTTP {response.status_code}", response=response)
                if response.status_code != 200:
                    raise ValueError(f"HTTP {response.status_code}")
                parsed = parse_company_page(response.content, lang, tin)
                record[f"name_{lang}"] = parsed["name"]
                record[f"nace_raw_{lang}"] = parsed["nace_raw"]
                record[f"nace_name_{lang}"] = parsed["nace_name"]
                record[f"nace_codes_{lang}"] = parsed["nace_codes"]
                record[f"source_url_{lang}"] = url
                record[f"{lang}_sha256"] = hashlib.sha256(response.content).hexdigest()
                error = None
                break
            except (requests.RequestException, etree.Error, ValueError) as exc:
                error = f"{type(exc).__name__}: {exc}"
                if attempt < 3:
                    time.sleep(2 * (attempt + 1))
        if error:
            record["errors"][lang] = error
    codes = merged_nace_codes(record)
    record["nace_codes"] = codes
    record["nace_code"] = codes[0] if codes else None
    if record["errors"]:
        record["status"] = "partial" if any(record.get(f"name_{lang}") for lang in LANGUAGES) else "error"
    elif not record["nace_code"]:
        record["status"] = "names_only"
    return record


def enrich_nace_labels(records: dict[str, dict], session: requests.Session, limiter: RateLimiter, fetched_at: str) -> None:
    groups = {}
    for record in records.values():
        if record.get("nace_code"):
            groups.setdefault(record["nace_code"], []).append(record)
    for completed, (code, group) in enumerate(sorted(groups.items()), 1):
        label = next((record["nace_name_hy"] for record in group if record.get("nace_name_hy")), None)
        source_url = next((record["nace_hy_source_url"] for record in group if record.get("nace_hy_source_url")), None)
        if not label:
            tin = group[0]["taxpayer_tin"]
            url = f"{BASE_URL}/{tin}?lang=hy"
            error = None
            for attempt in range(4):
                try:
                    limiter.wait()
                    response = session.get(url, timeout=20)
                    if response.status_code == 429:
                        limiter.backoff(60)
                        raise requests.HTTPError("HTTP 429", response=response)
                    if response.status_code >= 500:
                        raise requests.HTTPError(f"HTTP {response.status_code}", response=response)
                    if response.status_code != 200:
                        raise ValueError(f"HTTP {response.status_code}")
                    parsed = parse_company_page(response.content, "hy", tin)
                    label = parsed["nace_name"]
                    group[0]["name_hy"] = parsed["name"]
                    group[0]["source_url_hy"] = url
                    group[0]["hy_sha256"] = hashlib.sha256(response.content).hexdigest()
                    source_url = url
                    error = None
                    break
                except (requests.RequestException, etree.Error, ValueError) as exc:
                    error = f"{type(exc).__name__}: {exc}"
                    if attempt < 3:
                        time.sleep(2 * (attempt + 1))
            if error:
                group[0]["nace_hy_error"] = error
        for record in group:
            if label:
                record["nace_name_hy"] = label
            if source_url:
                record["nace_hy_source_url"] = source_url
        if completed % 20 == 0 or completed == len(groups):
            save_records(records)
            log.info("Karg NACE HY labels: %d/%d codes", completed, len(groups))


def collect(limit: int | None = None, rate: float = 1.0, workers: int = 2) -> list[dict]:
    if rate <= 0:
        raise ValueError("rate must be greater than zero")
    if workers < 1:
        raise ValueError("workers must be at least one")
    if limit is not None and limit < 1:
        raise ValueError("limit must be at least one")
    existing = read_json(CATALOG_PATH, [])
    records = {record["taxpayer_tin"]: upgrade_record(record) for record in existing}
    tins = target_tins()
    if limit is not None:
        tins = tins[:limit]
    pending = [tin for tin in tins if records.get(tin, {}).get("status") not in {"enriched", "names_only"}]
    log.info("Karg enrichment: %d target taxpayers, %d already complete, %d pending", len(tins), len(tins) - len(pending), len(pending))
    if not pending:
        limiter = RateLimiter(rate)
        session = requests.Session()
        session.headers["User-Agent"] = "arm-tax-major-enricher/0.2 (open data research; github.com/opendataam/arm-tax-major)"
        enrich_nace_labels(records, session, limiter, utc_now())
        save_records(records)
        return [records[tin] for tin in tins]
    limiter = RateLimiter(rate)
    local = threading.local()
    fetched_at = utc_now()

    def get_session():
        if not hasattr(local, "session"):
            local.session = requests.Session()
            local.session.headers["User-Agent"] = "arm-tax-major-enricher/0.2 (open data research; github.com/opendataam/arm-tax-major)"
        return local.session

    completed = 0
    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {executor.submit(fetch_company, tin, get_session, limiter, fetched_at): tin for tin in pending}
        try:
            for future in as_completed(futures):
                tin = futures[future]
                try:
                    records[tin] = future.result()
                except (requests.RequestException, etree.Error, ValueError, RuntimeError) as error:
                    records[tin] = {"taxpayer_tin": tin, "fetched_at": fetched_at, "status": "error", "errors": {"all": str(error)}}
                completed += 1
                if completed % 20 == 0 or completed == len(pending):
                    save_records(records)
                    counts = {}
                    for record in records.values():
                        counts[record["status"]] = counts.get(record["status"], 0) + 1
                    log.info("Karg enrichment: %d/%d fetched; status counts %s", completed, len(pending), counts)
        finally:
            for future in futures:
                future.cancel()
            save_records(records)
    enrich_nace_labels(records, get_session(), limiter, fetched_at)
    save_records(records)
    return [records[tin] for tin in tins]
