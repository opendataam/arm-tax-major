"""Licence lists of the Central Bank of Armenia: who is a bank, a credit organisation, an insurer.

The English pages of https://www.cba.am print one block per licensed organisation; most blocks carry
the taxpayer number as "TPIN". The lists are read once and kept in a CSV snapshot. A licence is evidence
of the activity only where the page prints the TPIN, so an organisation is matched by number, not by name.
"""
import csv
import html
import logging
import re
from datetime import date

from . import config
from .http import Client
from .utils import clean_text

log = logging.getLogger(__name__)
BASE_URL = "https://www.cba.am/en"
CACHE_PATH = config.REFERENCE_DIR / "cba_licences.csv"
FIELDS = ("licence_type", "name_en", "tin", "source_url", "fetched_on")
DELAY = 2.0
PAGES = {
    "bank": "licensed-banks/",
    "credit_organization": "licensed-credit-organizations/",
    "insurance_company": "licensed-insurance-companies/",
    "investment_company": "licensed-investment-companies/",
    "payment_organization": "payment-organizations/",
    "fund_manager": "licensed-investment-and-pension-fund-managers/",
}
CONTENT = re.compile(r'<div class="static-content">(.*?)</main>', re.DOTALL)
BREAK = re.compile(r"<br\s*/?>|</p>|</div>|</li>|</h\d>|</tr>")
HEAD = re.compile(r"^(Organization Head|Head of Department|Chief, executive officer|Executive officer|Executive director)\b", re.IGNORECASE)
TPIN = re.compile(r"TPIN:?\s*([0-9]{8})\b")


def lines(page: str) -> list[str]:
    content = CONTENT.search(page)
    body = re.sub(r"<script.*?</script>|<style.*?</style>", "", content.group(1) if content else page, flags=re.DOTALL)
    text = html.unescape(re.sub(r"<[^>]+>", "", BREAK.sub("\n", body))).replace("\u200b", "")
    return [line for line in (clean_text(part) for part in text.split("\n")) if line]


def parse_list(page: str) -> list[tuple[str, str]]:
    """Return (name, TIN or '') of every organisation block: the name is the line above the line naming its head."""
    rows = lines(page)
    heads = [index for index, line in enumerate(rows) if HEAD.match(line) and index > 0]
    result = []
    for position, index in enumerate(heads):
        end = heads[position + 1] - 1 if position + 1 < len(heads) else len(rows)
        tin = next((match.group(1) for match in map(TPIN.search, rows[index:end]) if match), "")
        result.append((rows[index - 1], tin))
    return result


def read_cache(path=None) -> list[dict]:
    path = path or CACHE_PATH
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def by_tin(records: list[dict]) -> dict[str, dict]:
    """Licence records keyed by TIN. A number the lists print for two different organisations proves nothing and is left out."""
    grouped = {}
    for record in records:
        if record.get("tin"):
            grouped.setdefault(record["tin"], []).append(record)
    return {tin: rows[0] for tin, rows in grouped.items() if len({row["name_en"] for row in rows}) == 1}


def fetch_lists(client=None) -> None:
    client = client or Client(delay=DELAY, user_agent=config.NEUTRAL_USER_AGENT)
    records = []
    for licence_type, path in PAGES.items():
        url = f"{BASE_URL}/{path}"
        found = parse_list(client.get(url).text)
        if not found:
            raise RuntimeError(f"No organisation was recognised on {url}; the page layout has probably changed")
        records.extend({"licence_type": licence_type, "name_en": name, "tin": tin, "source_url": url,
                        "fetched_on": date.today().isoformat()} for name, tin in found)
        log.info("Central Bank: %d %s records, %d with a TIN", len(found), licence_type, sum(1 for _, tin in found if tin))
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with CACHE_PATH.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
