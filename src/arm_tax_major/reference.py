"""Generated reference data keyed by TIN: English and Russian taxpayer names and NACE sectors.

SRC publishes neither. The two CSV files in data/reference/ are drafted from official registers where
they print a name, a licence or a declared activity code and from general knowledge elsewhere; every row
records how it was obtained and stays ``reviewed=false`` until a person checks it and edits the file.
"""
import csv
import logging
import random
import re
from difflib import SequenceMatcher

import duckdb

from . import config, display, licences, register
from .translations import contains_armenian
from .utils import clean_text

log = logging.getLogger(__name__)
NAMES_PATH = config.REFERENCE_DIR / "taxpayer_names.csv"
SECTORS_PATH = config.REFERENCE_DIR / "taxpayer_sectors.csv"
SECOND_PASS_PATH = config.REFERENCE_DIR / "second_pass.csv"
REVIEW_PATH = config.REFERENCE_DIR / "review_queue.csv"
SAMPLE_PATH = config.REFERENCE_DIR / "review_sample.csv"
UNCERTAIN_PATH = config.REFERENCE_DIR / "uncertain_rows.csv"

NAME_FIELDS = ("tin", "name_hy", "name_en", "name_ru", "method", "source_url", "reviewed", "note")
SECTOR_FIELDS = ("tin", "nace_section", "nace_division", "basis", "source_url", "confidence", "reviewed", "note")
REVIEW_FIELDS = ("rank", "total_1000_amd", "tin", "name_hy", "field", "value", "origin", "second_pass",
                 "second_pass_confidence", "kind", "source_url", "reviewed")
NAME_METHODS = ("official", "known_brand", "translated", "transliterated")
SECTOR_BASES = ("mining_register", "licence_register", "state_register", "name_keyword", "web_source", "model_knowledge", "unknown")
# A basis that claims a document must name it.
CITED_BASES = ("licence_register", "web_source")
CONFIDENCE = ("high", "medium", "low")
TRUE = ("1", "true", "yes")
SAMPLE_FIELDS = ("sample", "rank", "tin", "name_hy", "name_en", "name_ru", "method", "name_source_url", "name_note",
                 "nace_section", "nace_division", "basis", "confidence", "sector_source_url", "sector_note")
UNCERTAIN_FIELDS = ("rank", "total_1000_amd", "tin", "name_hy", "field", "value", "reason", "source_url", "reviewed")
# The hand check starts with the top of the selection and a fixed random draw from the rest of it.
SAMPLE_TOP = 100
SAMPLE_RANDOM = 100
SAMPLE_SEED = 2025
# What a drafted name row says in its note when the spelling could not be confirmed.
UNCONFIRMED = "spelling not confirmed"

# NACE Rev. 2 sections: first and last division, Armenian (Armstat), English and Russian titles.
SECTIONS = {
    "A": (1, 3, "Գյուղատնտեսություն, անտառային տնտեսություն և ձկնորսություն",
          "Agriculture, forestry and fishing", "Сельское хозяйство, лесное хозяйство и рыболовство"),
    "B": (5, 9, "Հանքագործական արդյունաբերություն և բացահանքերի շահագործում",
          "Mining and quarrying", "Горнодобывающая промышленность и разработка карьеров"),
    "C": (10, 33, "Մշակող արդյունաբերություն", "Manufacturing", "Обрабатывающая промышленность"),
    "D": (35, 35, "Էլեկտրականության, գազի, գոլորշու և լավորակ օդի մատակարարում",
          "Electricity, gas, steam and air conditioning supply",
          "Снабжение электроэнергией, газом, паром и кондиционированным воздухом"),
    "E": (36, 39, "Ջրամատակարարում, կոյուղի, թափոնների կառավարում և վերամշակում",
          "Water supply; sewerage, waste management and remediation activities",
          "Водоснабжение; канализация, управление отходами и ликвидация загрязнений"),
    "F": (41, 43, "Շինարարություն", "Construction", "Строительство"),
    "G": (45, 47, "Մեծածախ և մանրածախ առևտուր, ավտոմեքենաների և մոտոցիկլների նորոգում",
          "Wholesale and retail trade; repair of motor vehicles and motorcycles",
          "Оптовая и розничная торговля; ремонт автомобилей и мотоциклов"),
    "H": (49, 53, "Փոխադրումներ և պահեստային տնտեսություն", "Transportation and storage", "Транспорт и складское хозяйство"),
    "I": (55, 56, "Կացության և հանրային սննդի կազմակերպում", "Accommodation and food service activities",
          "Услуги по проживанию и питанию"),
    "J": (58, 63, "Տեղեկատվություն և կապ", "Information and communication", "Информация и связь"),
    "K": (64, 66, "Ֆինանսական և ապահովագրական գործունեություն", "Financial and insurance activities",
          "Финансовая и страховая деятельность"),
    "L": (68, 68, "Անշարժ գույքի հետ կապված գործունեություն", "Real estate activities", "Операции с недвижимым имуществом"),
    "M": (69, 75, "Մասնագիտական, գիտական և տեխնիկական գործունեություն",
          "Professional, scientific and technical activities", "Профессиональная, научная и техническая деятельность"),
    "N": (77, 82, "Վարչարարական և օժանդակ գործունեություն", "Administrative and support service activities",
          "Административная и вспомогательная деятельность"),
    "O": (84, 84, "Պետական կառավարում և պաշտպանություն, պարտադիր սոցիալական ապահովություն",
          "Public administration and defence; compulsory social security",
          "Государственное управление и оборона; обязательное социальное обеспечение"),
    "P": (85, 85, "Կրթություն", "Education", "Образование"),
    "Q": (86, 88, "Առողջապահություն և բնակչության սոցիալական սպասարկում", "Human health and social work activities",
          "Здравоохранение и социальное обслуживание населения"),
    "R": (90, 93, "Մշակույթ, զվարճություններ և հանգիստ", "Arts, entertainment and recreation", "Искусство, развлечения и отдых"),
    "S": (94, 96, "Սպասարկման այլ ծառայություններ", "Other service activities", "Прочие виды услуг"),
    "T": (97, 98, "Տնային տնտեսությունների գործունեություն որպես գործատու",
          "Activities of households as employers", "Деятельность домашних хозяйств как работодателей"),
    "U": (99, 99, "Արտատարածքային կազմակերպությունների և մարմինների գործունեություն",
          "Activities of extraterritorial organisations and bodies", "Деятельность экстерриториальных организаций и органов"),
}

# Activity words in the Armenian name: (pattern, section, division, confidence). The first match wins, so
# the specific phrases come first. A word that often belongs to a brand ("ՏՐԵՅԴ", "ԳՐՈՒՊ") is not a rule,
# nor is a word with two readings: "ՖԱՐՄ" is both a pharmacy and a farm, "ԿՈՄԲԻՆԱՏ" is a mine and a bakery.
KEYWORD_RULES = [
    (r"համալսարան", "P", "85", "high"),
    (r"բժշկական կենտրոն|հիվանդանոց|վիրաբուժության ինստիտուտ|ուռուցքաբանության", "Q", "86", "high"),
    (r"կոնյակի գործարան|գինու գործարան|գարեջուր|հանքային ջրերի գործարան|բրենդի կոմպանի", "C", "11", "high"),
    (r"ցեմենտ", "C", "23", "medium"),
    (r"կարի ֆաբրիկա", "C", "14", "high"),
    (r"թռչնաֆաբրիկա", "A", "01", "high"),
    (r"մոլիբդենային կոմբինատ|լեռնահարստացման կոմբինատ", "B", "07", "high"),
    (r"մայնինգ", "B", "", "medium"),
    (r"էլեկտրակայան|ջերմաէլեկտրակենտրոն|էլեկտրական ցանցեր|էլեկտրացանցեր|հիդրո կասկադ", "D", "35", "high"),
    (r"երկաթուղի|ավտոբուս", "H", "49", "high"),
    (r"օդանավակայան", "H", "52", "high"),
    (r"հեռուստաընկերություն", "J", "60", "high"),
    (r"բանկ(?!ետ)", "K", "64", "high"),
    (r"լիզինգ|վարկային կազմակերպություն|\bուվկ\b", "K", "64", "high"),
    (r"տոբակո|տաբակ|սիգարոն", "C", "12", "medium"),
    (r"մոթորս|մոտորս", "G", "45", "medium"),
    (r"ռիթեյլ", "G", "47", "medium"),
    (r"քոնսթրաքշն|շինարարություն|շինմոնտաժ", "F", "", "medium"),
]
KEYWORD_RULES = [(re.compile(pattern), section, division, confidence) for pattern, section, division, confidence in KEYWORD_RULES]

# Activity codes of the State Register that say nothing: the register assigns "other personal services" and
# "other retail sale in non-specialised stores" to a company that declared no activity of its own, and
# "extraterritorial organisations" to the branch of a foreign company.
PLACEHOLDER_CODES = ("96.09.0", "47.19.0", "99.00.0")
# "Non-specialised wholesale trade" is declared by companies of every kind and supports a label only weakly.
VAGUE_CODES = ("46.90.0",)

# What the Central Bank licence lists say about the activity.
LICENCE_SECTORS = {
    "bank": ("K", "64"), "credit_organization": ("K", "64"), "insurance_company": ("K", "65"),
    "investment_company": ("K", "66"), "payment_organization": ("K", "66"), "fund_manager": ("K", "66"),
}

UNAVAILABLE = re.compile(r"\s*\((?:The company name is not available in the current language|"
                         r"Название компании недоступно на текущем языке)\.?\)\s*$")
QUOTES = str.maketrans("", "", "\"«»“”„‟՚՛ՙ")
LEGAL_FORMS = {"llc", "ltd", "cjsc", "ojsc", "jsc", "sp", "snco", "cnco", "fund", "fcbr",
               "ооо", "зао", "оао", "ао", "ип", "гнко", "мно", "фонд"}
# Printed in place of a name: a state body or a foreign branch whose name was not registered in the language.
# The register types the Russian code of a branch with a Latin K.
FORMS_WITHOUT_NAME = LEGAL_FORMS | {"state body", "государственный орган", "икот", "иkот"}
LEGAL_FORM = re.compile(r"(?:^|\s)([A-Za-z]{2,5}|[А-Яа-я]{2,4})$")
# Legal forms of the register snapshot as the register site prints them after an English and a Russian name.
SNAPSHOT_FORMS = {"ՍՊԸ": ("LLC", "ООО"), "ՓԲԸ": ("CJSC", "ЗАО"), "ԲԲԸ": ("OJSC", "ОАО"), "ՀՄԴ": ("Fund", "Фонд"),
                  "ՊՈԱԿ": ("SNCO", "ГНКО"), "ՀՈԱԿ": ("CNCO", "МНО")}
# How a registered name states its legal form when it does not use the abbreviation.
STATED_FORMS = {
    "LLC": "limited liability company", "CJSC": "closed joint[- ]stock company", "OJSC": "open joint[- ]stock company",
    "Fund": "foundation|fund", "SNCO": "state non-?commercial organi[sz]ation", "CNCO": "community non-?commercial organi[sz]ation",
    "ООО": "общество с ограниченной ответственностью", "ЗАО": "закрытое акционерное общество",
    "ОАО": "открытое акционерное общество", "Фонд": "фонд", "ГНКО": "государственная некоммерческая организация|гно",
    "МНО": "общинная некоммерческая организация",
}
ARMENIAN_FORMS = re.compile(r"\b(?:սպը|փբը|բբը|պոակ|հոակ|հիմնադրամ|հկ)\b")
CYRILLIC = re.compile(r"[А-Яа-яЁё]")


def fold(value: str) -> str:
    """Lower-case an Armenian name and spell the ev ligature as two letters, as the address transliterator does."""
    return (clean_text(value) or "").casefold().replace("և", "եվ").replace("եւ", "եվ")


def boolean(value) -> bool:
    return str(value or "").strip().casefold() in TRUE


def official_name(listed: str | None) -> str | None:
    """Clean a name as a register prints it; None when the register has no name in that language.

    The State Register prints the Armenian name with a remark when no English or Russian name was
    registered, and an empty pair of quotation marks for a few companies. Quotation marks are dropped,
    spelling, capitalisation and the legal form are kept as printed.
    """
    value = clean_text(UNAVAILABLE.sub("", listed or ""))
    if not value or contains_armenian(value):
        return None
    value = clean_text(value.translate(QUOTES))
    if not value or value.casefold() in FORMS_WITHOUT_NAME:
        return None
    return value


def legal_form(listed: str | None) -> str | None:
    """The legal form a register prints after the name ("LLC", "ЗАО"), also when the name itself is missing."""
    match = LEGAL_FORM.search(clean_text(UNAVAILABLE.sub("", listed or "")) or "")
    return match.group(1) if match and match.group(1).casefold() in LEGAL_FORMS else None


def with_form(name: str, form: str) -> str:
    """Put a legal form after a name unless the name states it already, as an abbreviation or spelled out."""
    if not form:
        return name
    stated = rf"(?:^|\W)(?:{re.escape(form)}|{STATED_FORMS.get(form, re.escape(form))})(?:\W|$)"
    return name if re.search(stated, name, re.IGNORECASE) else f"{name} {form}"


def same_armenian_name(first: str | None, second: str | None) -> bool:
    """Whether two Armenian spellings name the same thing once quotation marks, legal form and punctuation are dropped."""
    def key(value):
        return re.sub(r"[^\w]+", "", ARMENIAN_FORMS.sub(" ", fold(value or "").translate(QUOTES)))
    return bool(key(first)) and key(first) == key(second)


def name_key(value: str | None) -> str:
    """Reduce a name to what matters when two passes are compared: letters and digits without legal form."""
    words = re.sub(r"[^\w&]+", " ", (value or "").casefold().replace("ё", "е")).replace("&", " and ").split()
    return "".join(word for word in words if word not in LEGAL_FORMS)


def difference(first: str | None, second: str | None) -> str | None:
    """Say how two renderings of one name differ, or None when they agree after normalisation."""
    one, two = name_key(first), name_key(second)
    if one == two:
        return None
    if bool(re.search(r"[а-я]", one)) != bool(re.search(r"[а-я]", two)):
        return "script"
    return "spelling" if SequenceMatcher(None, one, two).ratio() >= 0.8 else "different"


def sector_by_keyword(name_hy: str | None) -> tuple[str, str, str] | None:
    text = fold(name_hy or "")
    for pattern, section, division, confidence in KEYWORD_RULES:
        if pattern.search(text):
            return section, division, confidence
    return None


def declared_sector(record: dict | None) -> tuple[str, str, str] | None:
    """Section, division and code of the activity a company declared in the State Register; None for a placeholder.

    The national classifier follows NACE Rev. 2 down to the class and adds one digit, so the first two
    digits of a code are the NACE division.
    """
    code = (record or {}).get("industry_code") or ""
    if not re.match(r"[0-9]{2}(?:\.|$)", code) or code in PLACEHOLDER_CODES:
        return None
    for section, (first, last, *_) in SECTIONS.items():
        if first <= int(code[:2]) <= last:
            return section, code[:2], code
    return None


def read_rows(path, fields) -> list[dict]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        missing = set(fields) - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"{path.name} lacks the columns {sorted(missing)}")
        rows = [{field: clean_text(record.get(field)) or "" for field in fields} for record in reader]
    seen = set()
    for number, row in enumerate(rows, 2):
        if not re.fullmatch(r"[0-9]{8}", row["tin"]):
            raise ValueError(f"{path.name}:{number}: TIN {row['tin']!r} is not eight digits")
        if row["tin"] in seen:
            raise ValueError(f"{path.name}:{number}: TIN {row['tin']} is listed twice")
        seen.add(row["tin"])
    return rows


def write_rows(path, fields, rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row.get(field) or "" for field in fields})


def read_names(path=None) -> list[dict]:
    path = path or NAMES_PATH
    rows = read_rows(path, NAME_FIELDS)
    for number, row in enumerate(rows, 2):
        where = f"{path.name}:{number}"
        if row["method"] not in NAME_METHODS:
            raise ValueError(f"{where}: unknown method {row['method']!r}")
        if not row["name_en"] or not row["name_ru"]:
            raise ValueError(f"{where}: a row needs both an English and a Russian name")
        if row["method"] == "official" and not row["source_url"]:
            raise ValueError(f"{where}: an official name needs the URL of the page that prints it")
    return rows


def read_sectors(path=None) -> list[dict]:
    path = path or SECTORS_PATH
    rows = read_rows(path, SECTOR_FIELDS)
    for number, row in enumerate(rows, 2):
        where = f"{path.name}:{number}"
        section, division, basis = row["nace_section"], row["nace_division"], row["basis"]
        if basis not in SECTOR_BASES:
            raise ValueError(f"{where}: unknown basis {basis!r}")
        if basis == "unknown":
            if section or division or row["confidence"]:
                raise ValueError(f"{where}: an unknown sector carries no section, division or confidence")
            continue
        if section not in SECTIONS:
            raise ValueError(f"{where}: {section!r} is not a NACE Rev. 2 section")
        first, last = SECTIONS[section][:2]
        if division and not (re.fullmatch(r"[0-9]{2}", division) and first <= int(division) <= last):
            raise ValueError(f"{where}: division {division!r} does not belong to section {section}")
        if row["confidence"] not in CONFIDENCE:
            raise ValueError(f"{where}: unknown confidence {row['confidence']!r}")
        if basis in CITED_BASES and not row["source_url"]:
            raise ValueError(f"{where}: basis {basis} needs the URL of its source")
    return rows


def database_records() -> tuple[list[dict], list[dict], list[dict]]:
    """Rows of dim_sector, reference_taxpayer_name and reference_taxpayer_sector for the build."""
    sectors = [
        {"nace_section": section, "first_division": first, "last_division": last, "name_hy": hy, "name_en": en, "name_ru": ru}
        for section, (first, last, hy, en, ru) in SECTIONS.items()
    ]
    case, overrides = display.read_case(), display.read_overrides()
    names = [{**row, "taxpayer_tin": row["tin"], "source_url": row["source_url"] or None, "name_hy": row["name_hy"] or None,
              "note": row["note"] or None, "reviewed": boolean(row["reviewed"]), **display.display_names(row, case, overrides)}
             for row in read_names()]
    labels = [{"taxpayer_tin": row["tin"], "nace_section": row["nace_section"] or None,
               "nace_division": row["nace_division"] or None, "basis": row["basis"],
               "source_url": row["source_url"] or None, "confidence": row["confidence"] or None,
               "reviewed": boolean(row["reviewed"]), "note": row["note"] or None} for row in read_sectors()]
    return sectors, names, labels


def selected_taxpayers(connection, year: int, size: int) -> list[dict]:
    """The selected taxpayers with their canonical name, in the order of the selection."""
    tins = register.selected_tins(connection, year, size)
    names = dict(connection.execute("SELECT taxpayer_tin, name_hy FROM dim_taxpayer").fetchall())
    mining = {tin for (tin,) in connection.execute("SELECT DISTINCT taxpayer_tin FROM mining_report").fetchall()}
    spellings = register.published_spellings(connection)
    amounts = dict(connection.execute("""
        SELECT taxpayer_tin, total_1000_amd FROM v_major_taxpayer_latest WHERE reference_year = ? AND reference_month = 12
    """, [year]).fetchall())
    return [{"tin": tin, "name_hy": names[tin], "mining": tin in mining, "spellings": spellings.get(tin, [names[tin]]),
             "total_1000_amd": amounts.get(tin)} for tin in tins]


def official_row(taxpayer: dict, record: dict | None, archived: dict | None = None) -> dict | None:
    """A names row backed by the State Register, when it prints the name in both languages.

    The page of the register read for this TIN is the fresher source. The snapshot of the register stands
    in only for a TIN that was never requested, and only when its Armenian name is one that SRC published
    for the TIN: a renamed company or an institution that shares the TIN of its founder would otherwise lend
    its name. The snapshot keeps the legal form apart from the name; it is added the way the register site prints it,
    unless the registered name states the form itself.
    """
    row = {"tin": taxpayer["tin"], "name_hy": taxpayer["name_hy"], "method": "official", "reviewed": "false", "note": ""}
    if record:
        name_en, name_ru = official_name(record.get("listed_en")), official_name(record.get("listed_ru"))
        if record.get("status") != "found" or not name_en or not name_ru:
            return None
        if record.get("fetched_on"):
            row["note"] = f"name as printed by the register site on {record['fetched_on']}"
    elif archived and archived.get("register_id"):
        name_en, name_ru = official_name(archived.get("name_en")), official_name(archived.get("name_ru"))
        published = taxpayer.get("spellings") or [taxpayer["name_hy"]]
        if not name_en or not name_ru or not any(same_armenian_name(archived.get("name_hy"), name) for name in published):
            return None
        form_en, form_ru = SNAPSHOT_FORMS.get(archived.get("legal_form_hy") or "", ("", ""))
        name_en, name_ru = with_form(name_en, form_en), with_form(name_ru, form_ru)
        record = archived
        row["note"] = f"name and legal form as registered on {archived['snapshot_date']} (register snapshot)"
    else:
        return None
    if CYRILLIC.search(name_en):
        return None                                 # the register holds a Russian name in the English field
    return {**row, "name_en": name_en, "name_ru": name_ru, "source_url": f"{register.BASE_URL}/en/companies/{record['register_id']}"}


def rule_sector(taxpayer: dict, licensed: dict, snapshot: dict | None = None) -> dict | None:
    """A sector row that follows from a register or from an activity word in the name, strongest evidence first.

    The activity code of the State Register is what the company declared when it registered: it is often a
    placeholder and sometimes out of date, so an unambiguous activity word in the name outranks it and a
    code standing alone gets no more than medium confidence.
    """
    row = {"tin": taxpayer["tin"], "source_url": "", "reviewed": "false", "note": ""}
    if taxpayer["mining"]:
        # SRC publishes these reports for holders of a permit to extract metallic minerals, hence division 07.
        return {**row, "nace_section": "B", "nace_division": "07", "basis": "mining_register", "confidence": "high",
                "note": "holds a permit to extract metallic minerals: files the mining payments report of SRC (mining_report)"}
    licence = licensed.get(taxpayer["tin"])
    if licence:
        section, division = LICENCE_SECTORS[licence["licence_type"]]
        return {**row, "nace_section": section, "nace_division": division, "basis": "licence_register",
                "confidence": "high", "source_url": licence["source_url"],
                "note": f"Central Bank list: {licence['licence_type']} {licence['name_en']}"}
    keyword = sector_by_keyword(taxpayer["name_hy"])
    archived = (snapshot or {}).get(taxpayer["tin"])
    declared = declared_sector(archived)
    if declared and not (keyword and keyword[2] == "high"):
        section, division, code = declared
        agrees = bool(keyword) and keyword[0] == section
        return {**row, "nace_section": section, "nace_division": division, "basis": "state_register",
                "confidence": "high" if agrees else "low" if code in VAGUE_CODES else "medium",
                "note": f"activity code {code} declared in the State Register (snapshot of {archived['snapshot_date']})"
                        + ("; the name carries the same activity" if agrees else "")}
    if keyword:
        section, division, confidence = keyword
        return {**row, "nace_section": section, "nace_division": division, "basis": "name_keyword", "confidence": confidence}
    return None


def keep(existing: dict | None, generated: dict | None, weak: tuple) -> dict | None:
    """Decide between the row already in a file and a freshly generated one.

    A reviewed row is never replaced. A hand-written row gives way only to stronger evidence: every
    generated names row is official, and a register-based sector replaces nothing but an ``unknown``.
    Live register evidence replaces a snapshot and the newer live check wins; a snapshot never replaces a live name.
    An activity word in the name fills a gap and never overrides a row somebody wrote, an ``unknown`` included.
    """
    if existing and generated and generated.get("basis") == "name_keyword":
        return existing
    if existing and (boolean(existing["reviewed"]) or not generated):
        return existing
    if existing and generated and existing.get("method") == generated.get("method") == "official":
        old_note, new_note = existing.get("note") or "", generated.get("note") or ""
        old_live, new_live = "register site on" in old_note, "register site on" in new_note
        if old_live != new_live:
            return generated if new_live else existing
        old_date = re.search(r"\d{4}-\d{2}-\d{2}", old_note)
        new_date = re.search(r"\d{4}-\d{2}-\d{2}", new_note)
        if new_date and (not old_date or new_date.group() >= old_date.group()):
            return generated
        return existing
    if existing and existing.get(weak[0]) not in weak[1]:
        return existing
    return generated or existing


def update(year: int = register.RANKING_YEAR, size: int = register.ALL_RANKED) -> None:
    """Refresh the two reference files from the register caches without touching reviewed or hand-written rows."""
    connection = duckdb.connect(str(config.DUCKDB_PATH), read_only=True)
    taxpayers = selected_taxpayers(connection, year, size)
    connection.close()
    cache = register.read_cache()
    snapshot = register.read_snapshot()
    licensed = licences.by_tin(licences.read_cache())
    names = {row["tin"]: row for row in read_names()}
    sectors = {row["tin"]: row for row in read_sectors()}
    for taxpayer in taxpayers:
        tin = taxpayer["tin"]
        name = keep(names.get(tin), official_row(taxpayer, cache.get(tin), snapshot.get(tin)), ("method", NAME_METHODS[1:]))
        if name:
            names[tin] = name
        sector = keep(sectors.get(tin), rule_sector(taxpayer, licensed, snapshot), ("basis", ("unknown",)))
        if sector:
            sectors[tin] = sector
    write_rows(NAMES_PATH, NAME_FIELDS, [names[tin] for tin in sorted(names)])
    write_rows(SECTORS_PATH, SECTOR_FIELDS, [sectors[tin] for tin in sorted(sectors)])
    missing = [taxpayer["tin"] for taxpayer in taxpayers if taxpayer["tin"] not in names]
    unlabelled = [taxpayer["tin"] for taxpayer in taxpayers if taxpayer["tin"] not in sectors]
    log.info("Reference files: %d names (%d selected taxpayers without one), %d sectors (%d without one)",
             len(names), len(missing), len(sectors), len(unlabelled))
    write_review(taxpayers)
    write_rows(SAMPLE_PATH, SAMPLE_FIELDS, sample_rows(taxpayers, names, sectors))
    uncertain = uncertain_rows(taxpayers, names, sectors)
    write_rows(UNCERTAIN_PATH, UNCERTAIN_FIELDS, uncertain)
    log.info("Uncertain rows: %d names and sectors that their own row marks as doubtful", len(uncertain))


def sample_rows(taxpayers: list[dict], names: dict, sectors: dict) -> list[dict]:
    """The rows a person is asked to check first: the top of the ranking and a fixed random draw from the rest."""
    rest = range(SAMPLE_TOP, len(taxpayers))
    drawn = set(random.Random(SAMPLE_SEED).sample(rest, min(SAMPLE_RANDOM, len(rest))))
    rows = []
    for index, taxpayer in enumerate(taxpayers):
        if index >= SAMPLE_TOP and index not in drawn:
            continue
        name, sector = names.get(taxpayer["tin"], {}), sectors.get(taxpayer["tin"], {})
        rows.append({"sample": "top" if index < SAMPLE_TOP else "random", "rank": index + 1, "tin": taxpayer["tin"],
                     "name_hy": taxpayer["name_hy"], "name_en": name.get("name_en", ""), "name_ru": name.get("name_ru", ""),
                     "method": name.get("method", ""), "name_source_url": name.get("source_url", ""),
                     "name_note": name.get("note", ""), "nace_section": sector.get("nace_section", ""),
                     "nace_division": sector.get("nace_division", ""), "basis": sector.get("basis", ""),
                     "confidence": sector.get("confidence", ""), "sector_source_url": sector.get("source_url", ""),
                     "sector_note": sector.get("note", "")})
    return rows


def uncertain_rows(taxpayers: list[dict], names: dict, sectors: dict) -> list[dict]:
    """Names and sectors that their own row marks as doubtful, in the order of the ranking."""
    rows = []
    for rank, taxpayer in enumerate(taxpayers, 1):
        row = {"rank": rank, "total_1000_amd": taxpayer.get("total_1000_amd") or "", "tin": taxpayer["tin"],
               "name_hy": taxpayer["name_hy"]}
        name, sector = names.get(taxpayer["tin"]), sectors.get(taxpayer["tin"])
        if name and UNCONFIRMED in (name.get("note") or ""):
            rows.append({**row, "field": "name", "value": f"{name['name_en']} | {name['name_ru']}", "reason": name["note"],
                         "source_url": name.get("source_url", ""), "reviewed": name.get("reviewed", "false")})
        if sector and sector["basis"] == "unknown":
            rows.append({**row, "field": "sector", "value": "unknown", "reason": sector.get("note") or "",
                         "source_url": sector.get("source_url", ""), "reviewed": sector.get("reviewed", "false")})
        elif sector and sector["confidence"] == "low":
            rows.append({**row, "field": "sector", "value": (sector["nace_section"] + " " + sector["nace_division"]).strip(),
                         "reason": f"low confidence ({sector['basis']}): {sector.get('note') or ''}".rstrip(": "),
                         "source_url": sector.get("source_url", ""), "reviewed": sector.get("reviewed", "false")})
    return rows


def review_rows(names: list[dict], sectors: list[dict], second_pass: list[dict], taxpayers: list[dict] | None = None) -> list[dict]:
    """Every disagreement, ordered by the selected taxpayers' payment priority."""
    second = {row["tin"]: row for row in second_pass}
    hy = {row["tin"]: row["name_hy"] for row in names}
    priorities = {row["tin"]: (index, row.get("total_1000_amd") or "") for index, row in enumerate(taxpayers or [], 1)}

    def details(row):
        rank, amount = priorities.get(row["tin"], (0, None))
        return {"rank": rank, "total_1000_amd": amount, "source_url": row.get("source_url", ""),
                "reviewed": row.get("reviewed", "false")}

    rows = []
    for row in names:
        other = second.get(row["tin"])
        for field in ("name_en", "name_ru") if other else ():
            if not other[field]:
                continue                            # the second pass was not asked for a name the register prints
            kind = difference(row[field], other[field])
            if kind:
                rows.append({"tin": row["tin"], "name_hy": row["name_hy"], "field": field, "value": row[field],
                             "origin": row["method"], "second_pass": other[field],
                             "second_pass_confidence": other.get("name_confidence", ""), "kind": kind, **details(row)})
    for row in sectors:
        other = second.get(row["tin"])
        if not other:
            continue
        mine, theirs = row["nace_section"] or "unknown", other["nace_section"] or "unknown"
        if mine == theirs and (not row["nace_division"] or not other["nace_division"] or row["nace_division"] == other["nace_division"]):
            continue
        kind = "one_unknown" if "unknown" in (mine, theirs) else "different" if mine != theirs else "division"
        rows.append({"tin": row["tin"], "name_hy": hy.get(row["tin"], ""), "field": "nace",
                     "value": (mine + " " + row["nace_division"]).strip(), "origin": row["basis"],
                     "second_pass": (theirs + " " + other["nace_division"]).strip(),
                     "second_pass_confidence": other.get("sector_confidence", ""), "kind": kind, **details(row)})
    field_order = {"name_en": 0, "name_ru": 1, "nace": 2}
    rows.sort(key=lambda row: (row["rank"] or len(priorities) + 1, row["tin"], field_order[row["field"]]))
    return rows


def write_review(taxpayers: list[dict]) -> None:
    if not SECOND_PASS_PATH.exists():
        return
    with SECOND_PASS_PATH.open(encoding="utf-8", newline="") as stream:
        second_pass = list(csv.DictReader(stream))
    rows = review_rows(read_names(), read_sectors(), second_pass, taxpayers)
    write_rows(REVIEW_PATH, REVIEW_FIELDS, rows)
    log.info("Review queue: %d disagreements between the reference files and the second pass", len(rows))
