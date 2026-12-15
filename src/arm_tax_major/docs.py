import logging

import duckdb

from . import config

log = logging.getLogger(__name__)
PREFIXES = [
    ("meta_", "Metadata and provenance"), ("dim_", "Dimensions"), ("raw_", "Source cells and layout"),
    ("list_", "Taxpayer lists"), ("registry_", "Registry lists"), ("major_", "Major taxpayer payments"), ("mining_", "Mining reports"),
    ("inspection_", "Inspection data"), ("summary_", "Summary statistics"), ("source_", "Source notes"),
    ("reference_", "Generated reference data"), ("karg_", "Karg enrichment"),
    ("taxpayer_", "Taxpayer and industry"), ("translation", "Translations"), ("qc_", "Data quality"), ("v_", "Views"),
]
TEXT = {
    "en": {
        "title": "Source inventory", "generated": "Generated from DuckDB by `make docs`; do not edit manually.",
        "summary": "The snapshot contains **{files} files** ({size:.1f} MiB), **{sheets} worksheets** and **{cells:,} source cells**.",
        "headers": ["file", "family", "period", "status", "sheets", "cells", "size, KiB", "title"],
        "original": "original", "recalculated": "recalculated", "current": "current", "archive": "archive",
        "families": "Publication families", "family_headers": ["family", "files", "description"],
    },
    "hy": {
        "title": "Աղբյուրների ցանկ", "generated": "Ստեղծված է DuckDB-ից `make docs` հրամանով․ ձեռքով մի խմբագրեք։",
        "summary": "Պատկերացումը ներառում է **{files} ֆայլ** ({size:.1f} ՄԲ), **{sheets} աշխատաթերթ** և **{cells:,} աղբյուրային բջիջ**։",
        "headers": ["ֆայլ", "ընտանիք", "ժամանակաշրջան", "կարգավիճակ", "թերթեր", "բջիջներ", "չափ, ԿԲ", "անվանում"],
        "original": "սկզբնական", "recalculated": "վերահաշվարկված", "current": "ընթացիկ", "archive": "արխիվ",
        "families": "Հրապարակումների ընտանիքներ", "family_headers": ["ընտանիք", "ֆայլեր", "նկարագրություն"],
    },
    "ru": {
        "title": "Перечень источников", "generated": "Создано из DuckDB командой `make docs`; не редактировать вручную.",
        "summary": "Снимок содержит **{files} файлов** ({size:.1f} МиБ), **{sheets} листов** и **{cells:,} исходных ячеек**.",
        "headers": ["файл", "семейство", "период", "статус", "листов", "ячеек", "размер, КиБ", "название"],
        "original": "исходная", "recalculated": "пересчитанная", "current": "текущий", "archive": "архив",
        "families": "Семейства публикаций", "family_headers": ["семейство", "файлов", "описание"],
    },
}
FAMILY_DESCRIPTIONS = {
    "major_taxpayers": {"hy": "Եռամսյակային աճողական վճարումներ և դիրքեր", "ru": "Квартальные платежи нарастающим итогом и ранги"},
    "profit_tax": {"hy": "Շահութահարկի տարեկան շեմային ցանկեր", "ru": "Годовые пороговые списки налога на прибыль"},
    "income_tax": {"hy": "Եկամտային հարկի տարեկան շեմային ցանկեր", "ru": "Годовые пороговые списки НДФЛ"},
    "tax_debt": {"hy": "Հարկային ապառքների տարեկան ցանկեր", "ru": "Годовые списки налоговой задолженности"},
    "tax_losses": {"hy": "Հարկային վնասների տարեկան ցանկեր", "ru": "Годовые списки налоговых убытков"},
    "unregistered_employees": {"hy": "Չգրանցված աշխատողների վերաբերյալ ցանկեր", "ru": "Списки о незарегистрированных работниках"},
    "taxpayer_register": {"hy": "Խոշոր և միջին հարկ վճարողների հաշվառում", "ru": "Учёт крупных и средних налогоплательщиков"},
    "mining_exports": {"hy": "Ընդերքօգտագործողների ապրանքային արտահանում", "ru": "Товарный экспорт недропользователей"},
    "mining_payments": {"hy": "Հարկեր, վճարումներ և պետական տուրքեր", "ru": "Налоги, платежи и государственные пошлины"},
    "inspections": {"hy": "Ստուգումների ամփոփում և մանրամասն տվյալներ", "ru": "Сводка и детализация проверок"},
    "electronic_reporting": {"hy": "Էլեկտրոնային հաշվետվության վիճակագրություն", "ru": "Статистика электронной отчётности"},
    "microenterprise": {"hy": "Միկրոձեռնարկատիրության հայտարարություն ներկայացրածների տարեկան կցորդ-ցանկեր՝ կարգավիճակի սկզբով և ավարտով",
                        "ru": "Годовые списки-вложения подавших заявление о микропредпринимательстве, с началом и окончанием статуса"},
    "deregistration": {"hy": "Հաշվառումից հանման ենթակա հարկ վճարողների կցորդ-ցանկեր՝ մեկ ցանկ ամեն հիմքի համար",
                       "ru": "Списки-вложения налогоплательщиков, подлежащих снятию с учёта, по одному списку на основание"},
    "cash_register_deregistration": {"hy": "Պահանջներին չհամապատասխանող հսկիչ դրամարկղային մեքենաների կցորդ-ցանկ՝ մեկ տող ամեն սարքի համար",
                                     "ru": "Список-вложение не соответствующих требованиям контрольно-кассовых машин: одна строка на устройство"},
    "liquidated_taxpayers": {"hy": "2017 թվականի օրենքով լուծարված հարկ վճարողների կցորդ-ցանկ՝ գրանցման համարներով և հասցեներով",
                             "ru": "Список-вложение налогоплательщиков, ликвидированных по закону 2017 года, с номерами регистрации и адресами"},
    "diplomatic_missions": {"hy": "Հավատարմագրված դիվանագիտական ներկայացուցչությունների PDF ցանկեր և փոփոխություններ. կատալոգավորված են, չեն վերլուծվում",
                            "ru": "PDF-списки аккредитованных дипломатических представительств и изменения к ним; каталогизированы, не разбираются"},
}


def md(value) -> str:
    return "" if value is None else str(value).replace("|", "\\|").replace("\n", " ")


def row(values) -> str:
    return "| " + " | ".join(md(value) for value in values) + " |"


def write_inventory(connection) -> None:
    files = connection.execute("""
        SELECT file_id, family, family_hy, family_en, family_ru, reference_year, reference_month,
               is_archive, is_recalculated, n_sheets, n_cells, size_bytes, title_hy, title_en, title_ru, url
        FROM v_sources ORDER BY reference_year, reference_month NULLS LAST, family, file_id
    """).fetchall()
    total_cells = sum(record[10] or 0 for record in files)
    total_sheets = sum(record[9] or 0 for record in files)
    size = sum(record[11] or 0 for record in files) / 1024 / 1024
    family_counts = dict(connection.execute("SELECT family, count(*) FROM meta_file GROUP BY family").fetchall())
    families = connection.execute("SELECT family, name_hy, name_en, name_ru, description_en FROM dim_family ORDER BY family").fetchall()
    for lang, text in TEXT.items():
        lines = [f"# {text['title']}", "", text["generated"], "",
                 text["summary"].format(files=len(files), size=size, sheets=total_sheets, cells=total_cells), "",
                 f"## {text['families']}", "", row(text["family_headers"]), "|---|---|---|"]
        for family, hy, en, ru, description in families:
            if not family_counts.get(family):
                continue
            name = {"hy": hy, "en": en, "ru": ru}[lang]
            description = FAMILY_DESCRIPTIONS.get(family, {}).get(lang, description)
            lines.append(row([name, family_counts[family], description]))
        lines.extend(["", row(text["headers"]), "|" + "---|" * len(text["headers"])])
        for record in files:
            file_id, family, hy, en, ru, year, month, archive, recalculated, sheets, cells, size_bytes, title_hy, title_en, title_ru, url = record
            family_name = {"hy": hy, "en": en, "ru": ru}[lang]
            title = {"hy": title_hy, "en": title_en, "ru": title_ru}[lang] or title_hy
            period = f"{year}-{month:02d}" if month else str(year or "")
            status = f"{text['archive'] if archive else text['current']}; {text['recalculated'] if recalculated else text['original']}"
            lines.append(row([f"[{file_id}]({url})", family_name, period, status, sheets, cells,
                              round((size_bytes or 0) / 1024), title]))
        path = config.DOCS_DIR / lang / "inventory.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_dictionary(connection) -> None:
    objects = connection.execute("""
        SELECT table_name, 'table', comment FROM duckdb_tables() WHERE schema_name = 'main'
        UNION ALL
        SELECT view_name, 'view', comment FROM duckdb_views() WHERE schema_name = 'main' AND NOT internal
        ORDER BY 1
    """).fetchall()
    columns = connection.execute("""
        SELECT table_name, column_name, data_type, comment
        FROM duckdb_columns() WHERE schema_name = 'main' ORDER BY table_name, column_index
    """).fetchall()
    by_table = {}
    for table, name, data_type, comment in columns:
        by_table.setdefault(table, []).append((name, data_type, comment))
    lines = ["# Data dictionary", "",
             "Generated from DuckDB catalog comments by `make docs`; do not edit manually. Localized schema overviews are in [English](en/database.md), [Armenian](hy/database.md) and [Russian](ru/database.md).", ""]
    for prefix, title in PREFIXES:
        selected = [record for record in objects if record[0].startswith(prefix)]
        if not selected:
            continue
        lines.extend([f"## {title}", ""])
        for name, kind, comment in selected:
            count = connection.execute(f'SELECT count(*) FROM "{name}"').fetchone()[0]
            lines.extend([f"### `{name}` ({kind}, {count:,} rows)", "", md(comment) or "No description.", "",
                          "| column | type | description |", "|---|---|---|"])
            for column, data_type, column_comment in by_table.get(name, []):
                lines.append(row([f"`{column}`", data_type, column_comment]))
            lines.append("")
    path = config.DOCS_DIR / "data_dictionary.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def generate() -> None:
    if not config.DUCKDB_PATH.exists():
        raise FileNotFoundError("Build the database first")
    connection = duckdb.connect(str(config.DUCKDB_PATH), read_only=True)
    write_inventory(connection)
    write_dictionary(connection)
    connection.close()
    log.info("Generated the data dictionary and source inventories in three languages")
