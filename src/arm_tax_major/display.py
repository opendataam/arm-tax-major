"""English and Russian taxpayer names as a screen shows them.

``name_en`` and ``name_ru`` of the reference file keep the wording of their source: the State Register prints
nearly every name in capitals and adds the legal form even to a name that states it already ("CINEMA FOUNDATION
OF ARMENIA Fund"). This module derives a second, readable form and never changes the first. It rewrites case,
repeated legal forms and stray marks; it does not translate and does not correct a spelling.

Two CSV files in data/reference/ hold what no rule can know:

- ``name_case.csv``: words whose case is not a plain capital first letter: abbreviations (``JTI``), brands
  (``GmbH``, ``DataArt``) and common words that stay in lower case (``of``, ``комбинат``);
- ``display_names.csv``: whole names written by hand for one TIN, with the reason.
"""
import csv
import re

from . import config
from .utils import clean_text

CASE_PATH = config.REFERENCE_DIR / "name_case.csv"
OVERRIDES_PATH = config.REFERENCE_DIR / "display_names.csv"
CASE_FIELDS = ("language", "word", "written")
OVERRIDE_FIELDS = ("tin", "display_en", "display_ru", "reason")
LANGUAGES = ("en", "ru")

# Legal forms printed after a name: (printed form, what is shown, how a name states the same form itself).
# The register prints "STATE BODY" and "FCBR" (branch of a foreign company) as forms; neither tells a reader
# anything that the name does not say.
FORMS = {
    "en": [
        ("LLC", "LLC", r"LLC|LIMITED LIABILITY COMPANY"),
        ("CJSC", "CJSC", r"CJSC|CLOSED JOINT[- ]STOCK COMPANY"),
        ("OJSC", "OJSC", r"OJSC|OPEN JOINT[- ]STOCK COMPANY"),
        ("SNCO", "SNCO", r"SNCO|STATE NON-?COMMERCIAL ORGANI[SZ]ATION"),
        ("CNCO", "CNCO", r"CNCO|COMMUNITY NON-?COMMERCIAL ORGANI[SZ]ATION"),
        ("FUND", "Fund", r"FOUNDATION|FUND"),
        ("STATE BODY", "", r"STATE BODY"),
        ("FCBR", "", r"FCBR"),
    ],
    "ru": [
        ("ООО", "ООО", r"ООО|ОБЩЕСТВО С ОГРАНИЧЕННОЙ ОТВЕТСТВЕННОСТЬЮ"),
        ("ЗАО", "ЗАО", r"ЗАО|ЗАКРЫТОЕ АКЦИОНЕРНОЕ ОБЩЕСТВО"),
        ("ОАО", "ОАО", r"ОАО|ОТКРЫТОЕ АКЦИОНЕРНОЕ ОБЩЕСТВО"),
        ("ГНКО", "ГНКО", r"ГНКО|ГНО|ГОСУДАРСТВЕННАЯ НЕКОММЕРЧЕСКАЯ ОРГАНИЗАЦИЯ"),
        ("МНО", "МНО", r"МНО|ОБЩИННАЯ НЕКОММЕРЧЕСКАЯ ОРГАНИЗАЦИЯ"),
        ("ФОНД", "фонд", r"ФОНД"),
        ("ГОСУДАРСТВЕННЫЙ ОРГАН", "", r"ГОСУДАРСТВЕННЫЙ ОРГАН"),
        ("ИКОТ", "", r"ИКОТ"),
    ],
}
# A foundation says so in its name, wherever the word stands; the word is part of the name and stays there.
NAME_WORDS = ("FUND", "ФОНД")
WORD = re.compile(r"[^\W\d_]+(?:'[^\W\d_]+)*")
VOWELS = {"en": set("AEIOUY"), "ru": set("АЕЁИОУЫЭЮЯ")}
# Latin letters typed inside a Cyrillic word look the same and break search.
LOOKALIKES = str.maketrans("ABCEHKMOPTXaceopxy", "АВСЕНКМОРТХасеорху")
CYRILLIC = re.compile(r"[А-Яа-яЁё]")


def mend(name: str, language: str) -> str:
    """Repair marks and look-alike letters that the register's own typing left in a name."""
    name = name.replace("․", ".").replace("`", "'").replace("’", "'")
    name = re.sub(r"<<|>>|''+", "", name)
    if language == "ru":
        name = WORD.sub(lambda match: match.group().translate(LOOKALIKES) if CYRILLIC.search(match.group()) else match.group(), name)
    return clean_text(name) or ""


def split_form(name: str, language: str) -> tuple[str, str]:
    """Separate the legal form at the end of a name and drop a second statement of the same form."""
    for printed, shown, stated in FORMS[language]:
        match = re.search(rf"(?i)^(.*\S)\s+{printed}$", name)
        if not match:
            continue
        rest = match.group(1)
        if printed in NAME_WORDS:
            return rest, "" if re.search(rf"(?i)(?:^|\W)(?:{stated})(?:\W|$)", rest) else shown
        bare = clean_text(re.sub(rf"(?i)^(?:{stated})\s+|\s+(?:{stated})$", "", rest)) or rest
        inside = re.search(rf"(?i)(?:^|\W)(?:{stated})(?:\W|$)", bare)
        return bare, "" if inside else shown
    return name, ""


def recase(name: str, language: str, case: dict) -> str:
    """Write a name printed in capitals the way a text would."""
    first = WORD.search(name)

    def written(match) -> str:
        word = match.group()
        known = case.get((language, word.upper()))
        before, after = name[:match.start()], name[match.end():]
        joined = not after.strip() or before.endswith("-") or after.startswith("-")
        if known and known.islower() and (len(word) < 3 and joined or len(word) == 1 and after.startswith(".")):
            known = None                    # "В и В", "Га-На", "И. Иванов": a letter or a syllable, not a small word
        if len(word) == 1:
            value = known or word
        elif known:
            value = known
        elif not any(letter in VOWELS[language] for letter in word.upper()):
            value = word                    # no vowels: an abbreviation
        else:
            value = word[0].upper() + word[1:].lower()
        return value[0].upper() + value[1:] if first and match.start() == first.start() else value

    text = WORD.sub(written, name)
    return re.sub(r"\bС (?=ограниченной)", "с ", text) if language == "ru" else text


def in_capitals(name: str, method: str) -> bool:
    """Whether the capitals of a name come from the printing and not from the name.

    The register prints everything in capitals. In a name written for this project capitals are deliberate
    (``ATV``, ``Z&A``) unless the name has a long word.
    """
    if any(letter.islower() for letter in name):
        return False
    return method == "official" or any(len(word) >= 7 for word in WORD.findall(name)) or (
        len(WORD.findall(name)) > 1 and any(len(word) >= 5 for word in WORD.findall(name)))


def display_name(name: str, language: str, method: str, case: dict) -> str:
    text, form = split_form(mend(name, language), language)
    if in_capitals(text, method):
        text = recase(text, language, case)
    return f"{text} {form}".strip()


def read_case(path=None) -> dict[tuple[str, str], str]:
    path = path or CASE_PATH
    case = {}
    with path.open(encoding="utf-8", newline="") as stream:
        for number, row in enumerate(csv.DictReader(stream), 2):
            key = (row["language"], row["word"])
            if row["language"] not in LANGUAGES or row["word"] != row["word"].upper() or row["written"].upper() != row["word"]:
                raise ValueError(f"{path.name}:{number}: {row} is not a word in capitals and the same word as written")
            if key in case:
                raise ValueError(f"{path.name}:{number}: {row['word']} is listed twice")
            case[key] = row["written"]
    return case


def read_overrides(path=None) -> dict[str, dict]:
    path = path or OVERRIDES_PATH
    rows = {}
    with path.open(encoding="utf-8", newline="") as stream:
        for number, row in enumerate(csv.DictReader(stream), 2):
            if not re.fullmatch(r"[0-9]{8}", row["tin"]) or row["tin"] in rows:
                raise ValueError(f"{path.name}:{number}: TIN {row['tin']!r} is malformed or listed twice")
            if not (row["display_en"] or row["display_ru"]) or not row["reason"]:
                raise ValueError(f"{path.name}:{number}: a row needs a name and the reason it is written by hand")
            rows[row["tin"]] = row
    return rows


def display_names(row: dict, case: dict, overrides: dict) -> dict:
    """``display_en`` and ``display_ru`` of a names row; a name written by hand comes before the rule."""
    own = overrides.get(row["tin"], {})
    return {f"display_{language}": own.get(f"display_{language}") or display_name(row[f"name_{language}"], language, row["method"], case)
            for language in LANGUAGES}
