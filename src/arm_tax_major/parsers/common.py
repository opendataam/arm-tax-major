import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from ..utils import clean_text, stable_id

FAMILY_NAMES = {
    "major_taxpayers": ("Առաջին 1000 խոշոր հարկ վճարողներ", "First 1000 major taxpayers", "Первые 1000 крупнейших налогоплательщиков", "Quarterly year-to-date tax payments and taxpayer ranks."),
    "profit_tax": ("50 մլն դրամ և ավելի շահութահարկ վճարողներ", "Taxpayers paying AMD 50 million or more in profit tax", "Плательщики налога на прибыль на сумму 50 млн драмов и более", "Annual membership lists; individual tax amounts are not published."),
    "income_tax": ("10 մլն դրամ և ավելի եկամտային հարկ վճարողներ", "Tax agents paying AMD 10 million or more in income tax", "Налоговые агенты, уплатившие НДФЛ на сумму 10 млн драмов и более", "Annual membership lists of commercial tax agents; individual tax amounts are not published."),
    "tax_debt": ("Ապառքներ կուտակած հարկ վճարողներ", "Taxpayers with accumulated tax arrears", "Налогоплательщики с накопленной налоговой задолженностью", "Annual membership lists; individual debt amounts are not published."),
    "tax_losses": ("Հարկային վնասներ հայտարարագրած հարկ վճարողներ", "Taxpayers declaring tax losses", "Налогоплательщики, заявившие налоговые убытки", "Annual membership lists; individual loss amounts are not published."),
    "unregistered_employees": ("Չգրանցված աշխատողներ ունեցող հարկ վճարողներ", "Taxpayers with unregistered employees", "Налогоплательщики с незарегистрированными работниками", "Annual lists concerning failures to register employment or submit registration notices."),
    "taxpayer_register": ("Խոշոր և միջին հարկ վճարողների հաշվառման ցանկ", "Register of large and medium taxpayers", "Реестр крупных и средних налогоплательщиков", "Taxpayers serviced by the large and medium taxpayer tax inspectorate."),
    "mining_exports": ("Ընդերքօգտագործողների արտահանում", "Exports by subsoil users", "Экспорт недропользователей", "Annual product-level exports, quantities, customs values and destinations."),
    "mining_payments": ("Ընդերքօգտագործողների վճարումներ", "Payments by subsoil users", "Платежи недропользователей", "Annual taxpayer worksheets covering taxes, payments and state duties."),
    "inspections": ("Թեմատիկ ստուգումներ և ուսումնասիրություններ", "Thematic inspections and studies", "Тематические проверки и исследования", "Legacy quarterly summary and taxpayer-level inspection results."),
    "electronic_reporting": ("Էլեկտրոնային հաշվետվություն", "Electronic reporting", "Электронная отчётность", "One quarterly statistical note on electronic filing and taxes paid."),
    "microenterprise": ("Միկրոձեռնարկատիրության սուբյեկտ համարվելու հայտարարություն ներկայացրած հարկ վճարողներ", "Taxpayers that filed a microenterprise declaration", "Налогоплательщики, подавшие заявление о статусе субъекта микропредпринимательства", "Annual attachment lists of taxpayers that declared microenterprise status, with the start and end of the status."),
    "deregistration": ("Հաշվառումից հանման ենթակա հարկ վճարողներ", "Taxpayers subject to deregistration", "Налогоплательщики, подлежащие снятию с учёта", "Attachment lists of taxpayers the tax authority is to deregister, one list per reason."),
    "cash_register_deregistration": ("Հաշվառումից հանման ենթակա հսկիչ դրամարկղային մեքենաներ", "Cash registers subject to deregistration", "Контрольно-кассовые машины, подлежащие снятию с учёта", "Attachment list of non-compliant cash registers: one row per device."),
    "liquidated_taxpayers": ("Լուծարված (պետական հաշվառումից հանված) հարկ վճարողներ", "Liquidated (deregistered) taxpayers", "Ликвидированные (снятые с государственного учёта) налогоплательщики", "Attachment list of taxpayers liquidated under the 2017 law, with registration numbers and addresses."),
    "diplomatic_missions": ("Դիվանագիտական ներկայացուցչություններ", "Diplomatic missions", "Дипломатические представительства", "PDF lists of accredited diplomatic missions and their amendments; catalogued and downloaded, not parsed."),
    "other": ("Այլ", "Other", "Прочее", "Other linked taxpayer information publications."),
}

# Families whose worksheets follow the rank/TIN/name layout handled by parsers.lists.
LIST_FAMILIES = {
    "major_taxpayers", "profit_tax", "income_tax", "tax_debt", "tax_losses", "unregistered_employees", "taxpayer_register",
}
# Attachment lists whose columns are located by header text, handled by parsers.registries.
REGISTRY_FAMILIES = {"microenterprise", "deregistration", "cash_register_deregistration", "liquidated_taxpayers"}

UNITS = {
    "thousand_amd": ("հազար դրամ", "thousand AMD", "тысяча драмов"),
    "amd": ("դրամ", "AMD", "драм"),
    "million_amd": ("միլիոն դրամ", "million AMD", "миллион драмов"),
    "count": ("քանակ", "count", "количество"),
    "percent": ("տոկոս", "percent", "процент"),
}

MAJOR_METRICS = {
    5: ("total", "Վճարված հարկերի և վճարների ընդհանուր գումար", "Total taxes and payments", "Всего налогов и платежей"),
    6: ("tax_authority", "Հարկային մարմնի մասով պետական բյուջեի եկամուտներ", "State budget revenue administered by the tax authority", "Доходы госбюджета по налоговому органу"),
    7: ("customs", "Մաքսային մարմնի մասով պետական բյուջեի եկամուտներ", "State budget revenue administered by the customs authority", "Доходы госбюджета по таможенному органу"),
    8: ("profit_tax", "Շահութահարկ", "Profit tax", "Налог на прибыль"),
    9: ("income_tax", "Եկամտային հարկ", "Income tax", "Налог на доходы физических лиц"),
    10: ("vat", "Ավելացված արժեքի հարկ", "Value added tax", "Налог на добавленную стоимость"),
    11: ("excise_tax", "Ակցիզային հարկ", "Excise tax", "Акцизный налог"),
    12: ("other_taxes", "Այլ հարկեր և վճարներ", "Other taxes and payments", "Прочие налоги и платежи"),
    13: ("vat_excise_refund", "Միասնական հաշվից վերադարձված ԱԱՀ և ակցիզային հարկ", "VAT and excise tax refunded from the unified account", "НДС и акцизный налог, возвращённые с единого счёта"),
}


@dataclass
class ParseResult:
    sheet_type: str
    target_table: str | None
    parse_status: str = "parsed"
    entries: list = field(default_factory=list)
    registry_entries: list = field(default_factory=list)
    major_payments: list = field(default_factory=list)
    exports: list = field(default_factory=list)
    export_countries: list = field(default_factory=list)
    mining_reports: list = field(default_factory=list)
    mining_tax_payments: list = field(default_factory=list)
    mining_state_duties: list = field(default_factory=list)
    inspection_events: list = field(default_factory=list)
    summary_observations: list = field(default_factory=list)
    notes: list = field(default_factory=list)
    locations: list = field(default_factory=list)
    consumed_numeric: set = field(default_factory=set)

    @property
    def parsed_rows(self) -> int:
        return sum(len(getattr(self, name)) for name in (
            "entries", "registry_entries", "exports", "mining_reports", "mining_tax_payments", "mining_state_duties",
            "inspection_events", "summary_observations",
        ))


def is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def as_int(value):
    if is_number(value) and float(value).is_integer():
        return int(value)
    if isinstance(value, str) and re.fullmatch(r"\d+(?:\.0+)?", value.strip()):
        return int(float(value))
    return None


def clean_tin(value) -> str | None:
    if is_number(value) and float(value).is_integer():
        value = str(int(value))
    text = clean_text(value)
    if not text or not re.fullmatch(r"\d{1,8}", text):
        return None
    return text.zfill(8)


def clean_code(value) -> str | None:
    if is_number(value) and float(value).is_integer():
        return str(int(value))
    return clean_text(value)


def excel_date(value):
    if is_number(value):
        if not 20000 <= value <= 80000:
            return None
        return (datetime(1899, 12, 30) + timedelta(days=float(value))).date()
    text = clean_text(value)
    if not text:
        return None
    match = re.fullmatch(r"(\d{1,2})[./-](\d{1,2})[./-]((?:19|20)\d{2})(?:\D.*)?", text)
    if match:
        day, month, year = map(int, match.groups())
        try:
            return datetime(year, month, day).date()
        except ValueError:
            return None
    return None


def location(result: ParseResult, value) -> str | None:
    name = clean_text(value)
    if not name:
        return None
    location_id = stable_id("location", name)
    result.locations.append({"location_id": location_id, "name_hy": name})
    return location_id


def entry_id(file_id: str, sheet_index: int, row_num: int) -> str:
    return stable_id("entry", f"{file_id}:{sheet_index}:{row_num}")


def consume(result: ParseResult, rows, row_num: int, col_num: int) -> None:
    if is_number(rows.get(row_num, {}).get(col_num)):
        result.consumed_numeric.add((row_num, col_num))


def consume_column_numbers(result: ParseResult, rows) -> None:
    for row_num, values in rows.items():
        first = [as_int(values.get(col)) for col in range(1, 5)]
        if first[:3] == [1, 2, 3] or first == [1, 2, 3, 4]:
            for col_num, value in values.items():
                if is_number(value):
                    result.consumed_numeric.add((row_num, col_num))


def contains_armenian(value) -> bool:
    return bool(value and re.search(r"[\u0531-\u0587]", str(value)))


def collect_notes(result: ParseResult, file_id: str, sheet_index: int, rows, excluded=None) -> None:
    excluded = excluded or set()
    for row_num, values in rows.items():
        for col_num, value in values.items():
            text = clean_text(value)
            if not isinstance(value, str) or not contains_armenian(text) or (row_num, col_num) in excluded:
                continue
            note_type = "header" if row_num <= min((r for r, _ in excluded), default=0) else "note"
            result.notes.append({
                "file_id": file_id,
                "sheet_index": sheet_index,
                "row_num": row_num,
                "col_num": col_num,
                "note_type": note_type,
                "note_hy": text,
            })
