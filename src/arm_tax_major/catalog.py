import json
import logging
import re
from datetime import datetime, timezone
from urllib.parse import unquote, urljoin, urlparse

from lxml import html

from . import config
from .http import Client
from .utils import clean_text, read_json, sha256_bytes, stable_id, utc_now, write_json

log = logging.getLogger(__name__)

MONTHS_HY = {
    "հունվար": 1,
    "փետրվար": 2,
    "մարտ": 3,
    "ապրիլ": 4,
    "մայիս": 5,
    "հունիս": 6,
    "հուլիս": 7,
    "օգոստոս": 8,
    "սեպտեմբեր": 9,
    "հոկտեմբեր": 10,
    "նոյեմբեր": 11,
    "դեկտեմբեր": 12,
}
DOWNLOAD_EXTENSIONS = {"xls", "xlsx", "xlsm", "csv", "pdf", "doc", "docx", "zip"}
# SRC stores uploads as "<name>_<uniqid>.<ext>"; the first eight hex digits of the uniqid are the upload time in Unix seconds.
UPLOAD_SUFFIX = re.compile(r"_([0-9a-f]{8})[0-9a-f]{5}(?=\.[^.]+$)")
YEAR = re.compile(r"(?<!\d)(?:19|20)\d{2}(?!\d)")
# Families published once per period, so two files for the same period are editions of each other.
UNDATED_FAMILIES = {
    "taxpayer_register", "electronic_reporting", "inspections", "microenterprise", "deregistration",
    "cash_register_deregistration", "liquidated_taxpayers", "diplomatic_missions", "other",
}


def page_url(lang: str) -> str:
    return f"{config.BASE_URL}/{config.LANGS[lang]}/getMenusContents/{config.MENU_ID}"


def extract_menus(page_text: str) -> dict:
    marker = "window.menus = "
    start = page_text.find(marker)
    if start < 0:
        raise ValueError("window.menus was not found on the SRC page")
    value, _ = json.JSONDecoder().raw_decode(page_text[start + len(marker):])
    return value


def strip_upload_suffix(filename: str) -> str:
    return UPLOAD_SUFFIX.sub("", filename)


def upload_time(filename: str) -> str | None:
    match = UPLOAD_SUFFIX.search(filename)
    if not match:
        return None
    return datetime.fromtimestamp(int(match.group(1), 16), timezone.utc).isoformat()


def walk_contents(menu: dict):
    for item in menu.get("content") or []:
        yield menu, item
    for child in menu.get("child_menus") or []:
        yield from walk_contents(child)


def infer_family(title: str, filename: str) -> str:
    marker = f"{title} {strip_upload_suffix(filename)}".casefold()
    if "microent" in marker:
        return "microenterprise"
    if "divanaget" in marker:
        return "diplomatic_missions"
    if "lutcarvatc" in marker:
        return "liquidated_taxpayers"
    if "hdmner" in marker:
        return "cash_register_deregistration"
    if "hash_hanm" in marker:
        return "deregistration"
    if "1000" in marker or "khv_hark" in marker:
        return "major_taxpayers"
    if "666nhvl3" in marker:
        return "mining_payments"
    if "666ntex" in marker:
        return "mining_exports"
    if "ashkhchgr" in marker or "ashkhyndchgrhv" in marker or re.search(r"_cha[_.]", marker):
        return "unregistered_employees"
    if "vnas" in marker:
        return "tax_losses"
    if "aparq" in marker:
        return "tax_debt"
    if "shahutahark" in marker:
        return "profit_tax"
    if "ekamtajinhark" in marker:
        return "income_tax"
    if "elreturns" in marker:
        return "electronic_reporting"
    if "tematik" in marker:
        return "inspections"
    if "khv" in marker:
        return "taxpayer_register"
    return "other"


def infer_period(title: str, filename: str, family: str) -> tuple[int | None, int | None]:
    match = YEAR.search(title) or YEAR.search(strip_upload_suffix(filename))
    year = int(match.group()) if match else None
    end_month = None
    if family == "major_taxpayers":
        months = [number for name, number in MONTHS_HY.items() if name in title]
        if months:
            end_month = max(months)
    elif family not in UNDATED_FAMILIES:
        end_month = 12
    return year, end_month


def description_links(description: str):
    """Yield (order, href, title, heading) for every anchor, with the period heading printed above it."""
    tree = html.fromstring(description)
    heading = None
    order = 0
    for element in tree.iter():
        if not isinstance(element.tag, str):
            continue
        if element.tag == "strong" and not element.xpath("ancestor::a or descendant::a"):
            text = clean_text(element.text_content())
            if text and YEAR.search(text):
                heading = text
        elif element.tag == "a" and element.get("href"):
            order += 1
            yield order, element.get("href"), clean_text(element.text_content()), heading


def attachment_links(item: dict, site_lang: str):
    """Yield (order, href, title, attachment) for the structured files[] block of a content record."""
    for order, attachment in enumerate(item.get("files") or [], 1):
        href = attachment.get(f"file_path_{site_lang}")
        if href:
            yield order, href, clean_text(attachment.get(f"title_{site_lang}")), attachment


def crawl(client: Client | None = None, offline: bool = False) -> dict:
    """Rebuild the manifests from SRC, or from the saved page snapshots when offline."""
    fetched_at = utc_now()
    old_pages = {record["lang"]: record for record in read_json(config.CATALOG_DIR / "pages.json", [])}
    pages = []
    sections: dict[int, dict] = {}
    files: dict[str, dict] = {}

    def register(item: dict, section: dict, lang: str, kind: str, order: int, href: str, title: str | None) -> dict | None:
        url = urljoin(config.BASE_URL, href)
        source_path = urlparse(url).path
        filename = unquote(source_path.rsplit("/", 1)[-1])
        extension = filename.rsplit(".", 1)[-1].casefold() if "." in filename else ""
        if extension not in DOWNLOAD_EXTENSIONS:
            return None
        file_id = stable_id(f"{item['id']}", source_path)
        record = files.setdefault(file_id, {
            "file_id": file_id,
            "content_id": item["id"],
            "source_kind": kind,
            "source_order": order,
            "source_langs": [],
            "url": url,
            "source_path": source_path,
            "original_filename": filename,
            "ext": extension,
            "is_archive": section["is_archive"],
            "uploaded_at": upload_time(filename),
            "local_path": f"data/raw/files/{file_id}.{extension}",
        })
        if lang not in record["source_langs"]:
            record["source_langs"].append(lang)
        if title and not record.get(f"title_{lang}"):
            record[f"title_{lang}"] = title
        return record

    for lang, site_lang in config.LANGS.items():
        url = page_url(lang)
        path = config.PAGES_DIR / f"{lang}.html"
        if offline:
            if not path.exists():
                raise FileNotFoundError(f"{path} is missing; run the catalog command online first")
            raw = path.read_bytes()
            page_fetched_at = old_pages.get(lang, {}).get("fetched_at") or fetched_at
        else:
            client = client or Client()
            raw = client.get(url).content
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            page_fetched_at = fetched_at
        text = raw.decode("utf-8", errors="replace")
        root = extract_menus(text)
        write_json(config.RAW_DIR / "pages" / f"{lang}_menus.json", root)
        pages.append({
            "lang": lang,
            "menu_id": config.MENU_ID,
            "url": url,
            "title_hy": root.get("title_am"),
            "title_en": root.get("title_en"),
            "title_ru": root.get("title_ru"),
            "fetched_at": page_fetched_at,
            "sha256": sha256_bytes(raw),
        })
        for menu, item in walk_contents(root):
            section = sections.setdefault(item["id"], {
                "content_id": item["id"],
                "menu_id": item["menu_id"],
                "parent_menu_id": menu.get("parent_id") if menu.get("id") == config.MENU_ID else menu.get("id"),
                "title_hy": item.get("head_title_am"),
                "title_en": item.get("head_title_en"),
                "title_ru": item.get("head_title_ru"),
                "is_archive": "արխիվ" in (item.get("head_title_am") or ""),
                "created_at": item.get("created_at"),
                "updated_at": item.get("updated_at"),
            })
            description = item.get(f"desc_{site_lang}")
            for order, href, title, heading in description_links(description) if description else ():
                record = register(item, section, lang, "description_link", order, href, title)
                if record is not None and heading and not record.get("page_heading"):
                    record["page_heading"] = heading
                    record["listed_year"] = int(YEAR.search(heading).group())
            for order, href, title, attachment in attachment_links(item, site_lang):
                record = register(item, section, lang, "attachment", order, href, title)
                if record is not None and not record["uploaded_at"]:
                    record["uploaded_at"] = attachment.get("updated_at") or attachment.get("created_at")

    for record in files.values():
        record["source_langs"] = ",".join(record.pop("source_langs"))
        title = record.get("title_hy") or record.get("title_ru") or record.get("title_en") or ""
        record["family"] = infer_family(title, record["original_filename"])
        record["reference_year"], record["reference_month"] = infer_period(title, record["original_filename"], record["family"])
        marker = f"{title} {record['original_filename']}".casefold()
        record["is_recalculated"] = "n928" in marker or "n2157" in marker or "khmbagrvac" in marker

    old_files = {record["file_id"]: record for record in read_json(config.CATALOG_DIR / "files.json", [])}
    for file_id, record in files.items():
        old = old_files.get(file_id, {})
        if old.get("url") == record["url"]:
            for key in ("size_bytes", "sha256", "downloaded_at"):
                if key in old:
                    record[key] = old[key]
        record["is_listed"] = True
        record["delisted_at"] = None
    # A link that SRC has removed keeps its record for as long as the downloaded file is still here,
    # so the data it carried does not silently drop out of the next build.
    for file_id, old in old_files.items():
        if file_id not in files and (config.ROOT / old["local_path"]).exists():
            files[file_id] = {**old, "is_listed": False, "delisted_at": old.get("delisted_at") or fetched_at}
            log.warning("%s is no longer listed by SRC; its record is kept as delisted", file_id)

    write_json(config.CATALOG_DIR / "pages.json", pages)
    write_json(config.CATALOG_DIR / "sections.json", [sections[key] for key in sorted(sections)])
    write_json(config.CATALOG_DIR / "files.json", [files[key] for key in sorted(files)])
    log.info("Catalogued %d pages, %d sections and %d files", len(pages), len(sections), len(files))
    return {"pages": pages, "sections": list(sections.values()), "files": list(files.values())}
