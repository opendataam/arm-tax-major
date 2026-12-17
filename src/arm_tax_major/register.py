"""Names of legal entities as printed by the State Register of Legal Entities of Armenia.

The public company search of https://e-register.moj.am answers a query by TIN and prints the registered
name in the language of the interface. robots.txt allows every path and the search shows no CAPTCHA; the
collector still asks for one page every few seconds and keeps what it has read in a CSV cache, so a TIN
is requested once.

A snapshot of the whole register (a Parquet file of registration records kept outside this repository)
answers the same question offline and also carries the activity code a company declared. Only the
records of the selected taxpayers are copied from it into a CSV extract.
"""
import csv
import html
import logging
import re
from datetime import date

import duckdb

from . import config
from .http import Client
from .utils import clean_text

log = logging.getLogger(__name__)
BASE_URL = "https://e-register.moj.am"
CACHE_PATH = config.REFERENCE_DIR / "register_names.csv"
FIELDS = ("tin", "register_id", "listed_en", "listed_ru", "status", "fetched_on")
DELAY = 2.5
MAX_CANDIDATES = 5
# The annual ranking that leads the selection, and the size that selects every ranked taxpayer.
RANKING_YEAR = 2025
ALL_RANKED = 0
# The pilot: the register site was asked for each of these taxpayers. Further down the list it is asked only
# for a taxpayer that the snapshot extract does not hold.
LIVE_TOP = 300

RESULT = re.compile(r'<a href="/\w+/companies/(\d+)">\s*<h4>(.*?)</h4>', re.DOTALL)
TITLE = re.compile(r'company-title[^>]*>\s*<h4>(.*?)</h4>', re.DOTALL)
DETAIL = re.compile(r"<dd>\s*([^<]*?)\s*</dd>")
SNAPSHOT_PATH = config.REFERENCE_DIR / "register_snapshot.csv"
SNAPSHOT_FIELDS = ("tin", "register_id", "legal_form_hy", "name_hy", "name_en", "name_ru", "industry_code", "inactive",
                   "records", "snapshot_date")
# A branch ("BR") and an institution of a company are registered separately and print the TIN of the company.
SUBDIVISION = re.compile(r"\s(?:BR|INSTITUTION)(?:\s*\(The company name[^)]*\))?$")


def text(fragment: str) -> str | None:
    return clean_text(html.unescape(re.sub(r"<[^>]+>", " ", fragment)))


def parse_search(page: str) -> list[tuple[str, str]]:
    """Return (register id, printed name) of every company in a search result page."""
    return [(register_id, text(name)) for register_id, name in RESULT.findall(page)]


def parse_company(page: str) -> tuple[str | None, set[str]]:
    """Return the printed name of a company page and the values of its detail list (the TIN is one of them)."""
    title = TITLE.search(page)
    return (text(title.group(1)) if title else None), {value for value in DETAIL.findall(page) if value}


def selected_tins(connection, year: int = RANKING_YEAR, size: int = ALL_RANKED) -> list[str]:
    """The taxpayers of the major-taxpayer rankings, in a fixed order; ``size`` cuts the list, 0 keeps all of it.

    First comes the annual (January-December) ranking of ``year`` by total payments. Every other taxpayer that
    a preferred edition of a ranking has ever listed follows, by the latest period that lists it and its total there.
    """
    rows = connection.execute("""
        WITH annual AS (
            SELECT taxpayer_tin, total_1000_amd FROM v_major_taxpayer_latest
            WHERE reference_year = ? AND reference_month = 12
        ), last AS (
            SELECT taxpayer_tin, reference_year * 100 + reference_month AS period, total_1000_amd,
                   row_number() OVER (PARTITION BY taxpayer_tin ORDER BY reference_year DESC, reference_month DESC) AS position
            FROM v_major_taxpayer_latest
        )
        SELECT l.taxpayer_tin
        FROM last l LEFT JOIN annual a USING (taxpayer_tin)
        WHERE l.position = 1
        ORDER BY a.taxpayer_tin IS NULL, a.total_1000_amd DESC,
                 CASE WHEN a.taxpayer_tin IS NULL THEN l.period END DESC,
                 CASE WHEN a.taxpayer_tin IS NULL THEN l.total_1000_amd END DESC, l.taxpayer_tin
    """, [year]).fetchall()
    tins = [tin for (tin,) in rows]
    return tins[:size] if size else tins


def published_spellings(connection) -> dict[str, list[str]]:
    """Every Armenian spelling SRC published for a TIN."""
    spellings = {}
    for tin, name in connection.execute("SELECT taxpayer_tin, name_hy FROM dim_taxpayer_name ORDER BY 1, 2").fetchall():
        spellings.setdefault(tin, []).append(name)
    return spellings


def read_cache(path=None) -> dict[str, dict]:
    path = path or CACHE_PATH
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as stream:
        return {record["tin"]: record for record in csv.DictReader(stream)}


def write_cache(records: dict[str, dict], path=None) -> None:
    path = path or CACHE_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        for tin in sorted(records):
            writer.writerow({field: records[tin].get(field) or "" for field in FIELDS})


def lookup(client, tin: str) -> dict:
    """Ask the register for one TIN: the English name from the search result, the Russian name from the company page.

    The company page prints the TIN, which confirms that the search hit is the taxpayer and not a company
    that merely mentions the same digits. Branches and institutions share the TIN of their company and are
    left out by the legal form the search result prints; two remaining entities with one TIN stay ambiguous.
    """
    record = {"tin": tin, "register_id": "", "listed_en": "", "listed_ru": "", "fetched_on": date.today().isoformat()}
    results = parse_search(client.get(f"{BASE_URL}/en/search/companies", params={"query": tin}).text)
    if not results:
        return {**record, "status": "not_found"}
    results = [(register_id, name) for register_id, name in results if not SUBDIVISION.search(name or "")]
    if not results:
        return {**record, "status": "ambiguous"}
    matches = []
    for register_id, name_en in results[:MAX_CANDIDATES]:
        name_ru, details = parse_company(client.get(f"{BASE_URL}/ru/companies/{register_id}").text)
        if tin in details:
            matches.append((register_id, name_en, name_ru))
    if len(matches) != 1:
        return {**record, "status": "ambiguous" if matches or len(results) > MAX_CANDIDATES else "tin_mismatch"}
    register_id, name_en, name_ru = matches[0]
    return {**record, "register_id": register_id, "listed_en": name_en or "", "listed_ru": name_ru or "", "status": "found"}


def read_snapshot(path=None) -> dict[str, dict]:
    path = path or SNAPSHOT_PATH
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as stream:
        return {record["tin"]: record for record in csv.DictReader(stream)}


def snapshot_records(connection, source, tins: list[str]) -> list[dict]:
    """One record per TIN from a snapshot of the register: the latest registration record of the company itself.

    The snapshot holds every registration record, several per company and separate ones for its branches.
    Branches (company types 060 and 065) and institutions are left out, an active entity is preferred to a
    closed one, and the record with the highest number is the latest. The name of a sole proprietor is the
    name of a person and is not copied.
    """
    rows = connection.execute("""
        WITH records AS (
            SELECT taxid, CAST(id AS BIGINT) AS record_id, "name-am" AS name_hy, "company-type" AS legal_form_hy,
                   "company-type-id" AS type_id, "industry-code" AS industry_code,
                   extra_json_data.name_en AS name_en, extra_json_data.name_ru AS name_ru,
                   extra_json_data.zcode AS register_id, extra_json_data.inactive AS inactive, horodatage
            FROM read_parquet(?) WHERE taxid IN (SELECT unnest(?))
        ), ranked AS (
            SELECT *, count(*) OVER (PARTITION BY taxid) AS records,
                   row_number() OVER (
                       PARTITION BY taxid
                       ORDER BY (type_id NOT IN ('060', '065') AND coalesce(legal_form_hy, '') <> 'ՀԻՄՆԱՐԿ') DESC,
                                (inactive = '0') DESC, record_id DESC
                   ) AS position
            FROM records
        )
        SELECT taxid, register_id, legal_form_hy, name_hy, name_en, name_ru, industry_code, inactive, records,
               substr(horodatage, 1, 10), type_id
        FROM ranked WHERE position = 1 ORDER BY taxid
    """, [str(source), tins]).fetchall()
    records = []
    for tin, register_id, legal_form, name_hy, name_en, name_ru, code, inactive, count, day, type_id in rows:
        person = type_id == "010"
        records.append({
            "tin": tin, "register_id": "" if person or register_id is None else str(register_id),
            "legal_form_hy": clean_text(legal_form) or "", "name_hy": "" if person else clean_text(name_hy) or "",
            "name_en": "" if person else clean_text(name_en) or "", "name_ru": "" if person else clean_text(name_ru) or "",
            "industry_code": clean_text(code) or "", "inactive": "true" if inactive == "1" else "false",
            "records": count, "snapshot_date": day or "",
        })
    return records


def extract_snapshot(source, year: int = RANKING_YEAR, size: int = ALL_RANKED) -> None:
    """Copy the records of the selected taxpayers from a Parquet snapshot of the register into the CSV extract."""
    connection = duckdb.connect(str(config.DUCKDB_PATH), read_only=True)
    tins = selected_tins(connection, year, size)
    connection.close()
    records = snapshot_records(duckdb.connect(), source, tins)
    SNAPSHOT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with SNAPSHOT_PATH.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=SNAPSHOT_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    log.info("Register snapshot: %d of %d selected taxpayers found, %d with a declared activity code",
             len(records), len(tins), sum(1 for record in records if record["industry_code"]))


def fetch_names(year: int = RANKING_YEAR, size: int = ALL_RANKED, client=None, live_all: bool = False) -> None:
    """Ask the register site for names, optionally refreshing every selected TIN instead of using cached evidence.

    The snapshot cannot answer for a TIN it lacks and for a TIN it holds under an Armenian name that SRC never
    published, which points to a rename or to another entity of the same TIN.
    """
    from .reference import same_armenian_name
    connection = duckdb.connect(str(config.DUCKDB_PATH), read_only=True)
    tins = selected_tins(connection, year, size)
    spellings = published_spellings(connection)
    connection.close()
    records, snapshot = read_cache(), read_snapshot()

    def answered(tin: str) -> bool:
        archived = snapshot.get(tin)
        if not archived:
            return False
        return not archived["name_hy"] or any(same_armenian_name(archived["name_hy"], name) for name in spellings.get(tin, []))

    pending = list(tins) if live_all else [
        tin for index, tin in enumerate(tins) if tin not in records and (index < LIVE_TOP or not answered(tin))
    ]
    log.info("State register: %d taxpayers selected, %d answered by the cache or the snapshot, %d to request%s",
             len(tins), 0 if live_all else len(tins) - len(pending), len(pending), " (live-all refresh)" if live_all else "")
    client = client or Client(delay=DELAY, user_agent=config.NEUTRAL_USER_AGENT)
    try:
        for index, tin in enumerate(pending, 1):
            records[tin] = lookup(client, tin)
            if index % 10 == 0 or index == len(pending):
                write_cache(records)
                log.info("State register: %d/%d", index, len(pending))
    finally:
        write_cache(records)
