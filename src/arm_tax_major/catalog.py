import json
import logging
import re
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


def page_url(lang: str) -> str:
    return f"{config.BASE_URL}/{config.LANGS[lang]}/getMenusContents/{config.MENU_ID}"


def extract_menus(page_text: str) -> dict:
    marker = "window.menus = "
    start = page_text.find(marker)
    if start < 0:
        raise ValueError("window.menus was not found on the SRC page")
    value, _ = json.JSONDecoder().raw_decode(page_text[start + len(marker):])
    return value


def walk_contents(menu: dict):
    for item in menu.get("content") or []:
        yield menu, item
    for child in menu.get("child_menus") or []:
        yield from walk_contents(child)


def infer_family(title: str, filename: str) -> str:
    marker = f"{title} {filename}".casefold()
    if "1000" in marker or "khv_hark" in marker:
        return "major_taxpayers"
    if "666nhvl3" in marker:
        return "mining_payments"
    if "666ntex" in marker:
        return "mining_exports"
    if "ashkhchgr" in marker or "ashkhyndchgrhv" in marker or "_cha_" in marker:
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
    match = re.search(r"(?:19|20)\d{2}", title) or re.search(r"(?:19|20)\d{2}", filename)
    year = int(match.group()) if match else None
    end_month = None
    if family == "major_taxpayers":
        months = [number for name, number in MONTHS_HY.items() if name in title]
        if months:
            end_month = max(months)
    elif family not in {"taxpayer_register", "electronic_reporting", "inspections"}:
        end_month = 12
    return year, end_month


def crawl(client: Client | None = None) -> dict:
    client = client or Client()
    fetched_at = utc_now()
    pages = []
    sections: dict[int, dict] = {}
    files: dict[str, dict] = {}

    for lang, site_lang in config.LANGS.items():
        url = page_url(lang)
        response = client.get(url)
        raw = response.content
        path = config.PAGES_DIR / f"{lang}.html"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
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
            "fetched_at": fetched_at,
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
            if not description:
                continue
            tree = html.fromstring(description)
            for order, anchor in enumerate(tree.xpath("//a[@href]"), 1):
                source_path = urlparse(urljoin(config.BASE_URL, anchor.get("href"))).path
                filename = unquote(source_path.rsplit("/", 1)[-1])
                extension = filename.rsplit(".", 1)[-1].casefold() if "." in filename else ""
                if extension not in DOWNLOAD_EXTENSIONS:
                    continue
                file_id = stable_id(f"{item['id']}", source_path)
                record = files.setdefault(file_id, {
                    "file_id": file_id,
                    "content_id": item["id"],
                    "source_order": order,
                    "source_langs": [],
                    "url": urljoin(config.BASE_URL, anchor.get("href")),
                    "source_path": source_path,
                    "original_filename": filename,
                    "ext": extension,
                    "is_archive": section["is_archive"],
                    "local_path": f"data/raw/files/{file_id}.{extension}",
                })
                record["source_langs"].append(lang)
                title = clean_text(anchor.text_content())
                if title and not record.get(f"title_{lang}"):
                    record[f"title_{lang}"] = title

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

    write_json(config.CATALOG_DIR / "pages.json", pages)
    write_json(config.CATALOG_DIR / "sections.json", [sections[key] for key in sorted(sections)])
    write_json(config.CATALOG_DIR / "files.json", [files[key] for key in sorted(files)])
    log.info("Catalogued %d pages, %d sections and %d files", len(pages), len(sections), len(files))
    return {"pages": pages, "sections": list(sections.values()), "files": list(files.values())}
