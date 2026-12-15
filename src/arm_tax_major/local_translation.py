import calendar
import logging
import re
from pathlib import Path

import duckdb

from . import config
from .address_translation import translate_address
from .structured_translation import structured_text_translation
from .translations import LABELS_PATH, read_csv, write_labels
from .utils import clean_text, stable_id

log = logging.getLogger(__name__)
MONTHS_RU = [None, "январь", "февраль", "март", "апрель", "май", "июнь", "июль", "август", "сентябрь", "октябрь", "ноябрь", "декабрь"]
BAD_OUTPUT = ("What is the meaning", "How can we", "What can we learn", "I'm not sure")


DIPLOMATIC_LIST_EN = ("diplomatic missions and consular posts accredited in the Republic of Armenia "
                      "and of international organizations equated to them")
DIPLOMATIC_LIST_RU = ("аккредитованных в Республике Армения дипломатических представительств и консульских учреждений, "
                      "а также приравненных к ним международных организаций")


def diplomatic_title(title: str, year: int) -> tuple[str | None, str | None]:
    """Translate the three title shapes used for the diplomatic-mission PDF lists and their amendments."""
    as_of = re.match(r"(\d{2}\.\d{2}\.(?:19|20)\d{2})թ\. դրությամբ", title)
    if as_of:
        return (f"List of {DIPLOMATIC_LIST_EN} as of {as_of.group(1)}",
                f"Список {DIPLOMATIC_LIST_RU} по состоянию на {as_of.group(1)}")
    amendment = re.match(r"Փոփոխություն(?:-(\d+))?՝", title)
    if amendment:
        number = f" {amendment.group(1)}" if amendment.group(1) else ""
        return (f"Amendment{number} to the {year} list of {DIPLOMATIC_LIST_EN}",
                f"Изменение{number} в список {DIPLOMATIC_LIST_RU} на {year} год")
    return None, None


def structured_titles(connection) -> dict[str, dict]:
    files = connection.execute("""
        SELECT family, title_hy, reference_year, reference_month, is_recalculated, original_filename FROM meta_file
    """).fetchall()
    result = {}
    for family, title, year, month, recalculated, filename in files:
        if not title or not year:
            continue
        en = ru = None
        if family == "major_taxpayers" and month:
            en = f"List of taxes paid by the first 1000 major taxpayers in January–{calendar.month_name[month]} {year}"
            ru = f"Список налогов, уплаченных первыми 1000 крупнейшими налогоплательщиками за январь–{MONTHS_RU[month]} {year} года"
            if recalculated:
                en += " (recalculated edition)"
                ru += " (пересчитанная редакция)"
        elif family == "profit_tax":
            en = f"List of taxpayers that paid AMD 50 million or more in profit tax to the RA state budget in {year}"
            ru = f"Список налогоплательщиков, уплативших в госбюджет РА налог на прибыль в размере 50 млн драмов и более в {year} году"
        elif family == "income_tax":
            en = f"List of commercial tax agents that paid AMD 10 million or more in personal income tax to the RA state budget in {year}"
            ru = f"Список коммерческих налоговых агентов, уплативших в госбюджет РА НДФЛ в размере 10 млн драмов и более в {year} году"
        elif family == "tax_debt":
            en = f"List of taxpayers with accumulated tax arrears in {year}"
            ru = f"Список налогоплательщиков с накопленной налоговой задолженностью в {year} году"
        elif family == "tax_losses":
            en = f"List of taxpayers that declared tax losses for {year}"
            ru = f"Список налогоплательщиков, заявивших налоговые убытки за {year} год"
        elif family == "unregistered_employees":
            en = f"List of taxpayers that failed to register employment or submit registration notices as required in {year}"
            ru = f"Список налогоплательщиков, не зарегистрировавших приём работников или не подавших уведомления в {year} году"
        elif family == "taxpayer_register":
            en = f"Taxpayers serviced by the SRC large and medium taxpayer tax inspectorate in {year}"
            ru = f"Налогоплательщики, обслуживаемые налоговой инспекцией крупных и средних налогоплательщиков КГД в {year} году"
        elif family == "mining_exports":
            en = f"Goods exported in {year} by subsoil-using taxpayers licensed to extract metallic minerals"
            ru = f"Товары, экспортированные в {year} году недропользователями с лицензией на добычу металлических полезных ископаемых"
        elif family == "mining_payments":
            en = f"Taxes and payments paid in {year} by subsoil-using taxpayers licensed to extract metallic minerals"
            ru = f"Налоги и платежи, уплаченные в {year} году недропользователями с лицензией на добычу металлических полезных ископаемых"
        elif family == "electronic_reporting":
            en = "Information note on electronic report filers in Q3 2018"
            ru = "Справка о подающих отчётность в электронной форме в III квартале 2018 года"
        elif family == "microenterprise":
            en = f"List of taxpayers that filed a declaration to be treated as a microenterprise entity for {year}"
            ru = f"Список налогоплательщиков, подавших заявление о признании субъектом микропредпринимательства на {year} год"
        elif family == "liquidated_taxpayers":
            en = (f"List of taxpayers liquidated (removed from state registration) under the {year} RA law on liquidating "
                  "organizations that failed to file tax reports and deregistering individual entrepreneurs")
            ru = (f"Список налогоплательщиков, ликвидированных (снятых с государственного учёта) по закону РА {year} года "
                  "о ликвидации организаций, не представивших налоговую отчётность, и снятии с учёта индивидуальных предпринимателей")
        elif family == "diplomatic_missions":
            en, ru = diplomatic_title(title, year)
        elif family == "inspections":
            quarter = 2 if "_II_" in filename else 1
            en = f"Information note on thematic inspections, studies and operational investigative measures completed in Q{quarter} {year}"
            ru = f"Справка о тематических проверках, исследованиях и оперативно-розыскных мероприятиях, завершённых в {quarter} квартале {year} года"
        if en and ru:
            result[title] = {"en": en, "ru": ru}
    return result


def set_translation(record: dict, lang: str, target: str, method: str) -> None:
    record[lang] = clean_text(target)
    methods = {part for part in record.get("method", "").split("+") if part and not part.endswith(f"_{lang}")}
    methods.add(f"{method}_{lang}")
    record["method"] = "+".join(sorted(methods))
    record["reviewed"] = "false"


def clean_nllb_output(source: str, target: str) -> str:
    target = clean_text(target.replace("̶", ""))
    if not target:
        raise ValueError(f"NLLB returned an empty translation for {source!r}")
    if any(marker in target for marker in BAD_OUTPUT):
        raise ValueError(f"NLLB returned a likely hallucination for {source!r}: {target!r}")
    if "ԵԱՏՄ" in source:
        target = re.sub(r"\bEEA\b", "EAEU", target)
    if "ՀՀ ՊԵԿ" in source:
        target = re.sub(r"\bPRC\b", "RA SRC", target)
    return target


def translate_local(model_dir: str | Path) -> None:
    """Refresh structured titles/notes and address transliteration, then translate what is left with NLLB.

    The first part is deterministic and needs no model; the optional dependencies are imported only
    when some text still has no translation.
    """
    model_dir = Path(model_dir)
    connection = duckdb.connect(str(config.DUCKDB_PATH), read_only=True)
    locations = {row[0] for row in connection.execute("SELECT name_hy FROM dim_location").fetchall()}
    titles = structured_titles(connection)
    connection.close()
    records = read_csv(LABELS_PATH)
    overrides = read_csv(config.TRANSLATIONS_DIR / "overrides.csv")
    from .translations import required_texts
    texts = required_texts()
    for source_text in texts:
        records.setdefault(source_text, {
            "text_id": stable_id("translation", source_text), "hy": source_text,
            "en": "", "ru": "", "method": "", "reviewed": "false",
        })
    for source_text, target in titles.items():
        if source_text in records and source_text not in overrides:
            for lang in ("en", "ru"):
                set_translation(records[source_text], lang, target[lang], "structured_title")
    structured_notes = {}
    for source_text in texts:
        target = structured_text_translation(source_text)
        if target and source_text not in overrides:
            structured_notes[source_text] = target
            for lang in ("en", "ru"):
                set_translation(records[source_text], lang, target[lang], "structured_note")
    for source_text in locations:
        if source_text in records and source_text not in overrides:
            for lang in ("en", "ru"):
                if not records[source_text].get(lang) or "address_transliteration" in records[source_text].get("method", ""):
                    set_translation(records[source_text], lang, translate_address(source_text, lang), "address_transliteration")
    write_labels(records)

    pending = [text for text in texts if text not in locations and text not in overrides and
               (not records[text].get("en") or not records[text].get("ru"))]
    log.info("Local translation: %d NLLB texts, %d addresses, %d structured titles, %d structured notes",
             len(pending), len(locations), len(titles), len(structured_notes))
    if not pending:
        return
    try:
        import ctranslate2
        import sentencepiece as spm
    except ImportError as error:
        raise RuntimeError(
            f"{len(pending)} texts still need machine translation. Install the optional local translation "
            "dependencies with `uv pip install -e '.[local]'`, or run `make translate`."
        ) from error
    if not (model_dir / "model.bin").exists():
        raise FileNotFoundError(f"NLLB model not found in {model_dir}; see docs/en/maintenance.md")
    sp = spm.SentencePieceProcessor(model_file=str(model_dir / "sentencepiece.bpe.model"))
    translator = ctranslate2.Translator(str(model_dir), device="cpu", compute_type="int8")
    pending.sort(key=lambda value: (len(value), value))
    for lang, language_code in (("en", "eng_Latn"), ("ru", "rus_Cyrl")):
        selected = [text for text in pending if not records[text].get(lang)]
        for offset in range(0, len(selected), 32):
            batch = selected[offset:offset + 32]
            source = [["hye_Armn"] + sp.encode(text, out_type=str) + ["</s>"] for text in batch]
            results = translator.translate_batch(
                source, target_prefix=[[language_code]] * len(batch), beam_size=4,
                max_batch_size=2024, batch_type="tokens",
            )
            for source_text, result in zip(batch, results):
                tokens = result.hypotheses[0]
                if tokens and tokens[0] == language_code:
                    tokens = tokens[1:]
                target = clean_nllb_output(source_text, sp.decode(tokens))
                set_translation(records[source_text], lang, target, "nllb600m")
            write_labels(records)
            log.info("NLLB %s: %d/%d", lang, min(offset + 32, len(selected)), len(selected))
    write_labels(records)
