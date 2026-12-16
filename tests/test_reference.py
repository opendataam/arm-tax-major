import csv
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import duckdb

from arm_tax_major import licences, reference, register

SEARCH_PAGE = """
<section class="standard-viewport-section" aria-label="Company search results">
  <h2>Search results ({count})</h2>
  {articles}
</section>
"""
ARTICLE = """
  <article class="application-view-article company-search-result">
    <a href="/en/companies/{register_id}">
    <h4>{name}</h4>
    </a>
  </article>
"""
COMPANY_PAGE = """
<div class="border company-title">
  <h4>{name}</h4>
  <dl class="detail-list"><dt>Статус компании</dt><dd>В реестре отсутствуют сведения о ликвидации.</dd></dl>
</div>
<dl class="detail-list">
  <dt>Номер регистрации</dt>
  <dd>269.110.01588</dd>
  <dt>ИНН</dt>
  <dd>{tin}</dd>
  <dt>Адрес</dt>
  <dd>
    ՀՐԱՆՏ ՎԱՐԴԱՆՅԱՆ, 22, ԵՐԵՎԱՆ
  </dd>
</dl>
"""
LICENCE_PAGE = """
<main><div class="static-content"><h2>Banks</h2>
<div><p><a href="https://example.am"><strong>"ACBA BANK" OJSC</strong><br /></a><strong>Organization Head:&nbsp;</strong>A. B.<br />
<strong>Contact:&nbsp;</strong>Phone: 565 858, TPIN: 02520007<br /><strong>Bank Code:&nbsp;</strong>22000</p></div>
<div><p><strong>"Fast Bank" CJSC</strong><br /><strong>Organization Head:&nbsp;</strong>C. D.<br />
<strong>Contact:&nbsp;</strong>Phone: 510 000<br /><strong>Bank Code:&nbsp;</strong>25600</p></div>
<div><p><strong>"UniBank" OJSC&#8203;</strong><br /><strong>Organization Head:&nbsp;</strong>E. F.<br />
<strong>Contact:&nbsp;</strong>TPIN: 02559077</p></div>
</div></main>
"""


class FakeResponse:
    def __init__(self, text):
        self.text = text


class FakeRegister:
    """Answer search and company requests from a dictionary and remember what was asked."""

    def __init__(self, searches: dict, companies: dict):
        self.searches, self.companies, self.requested = searches, companies, []

    def get(self, url, params=None):
        self.requested.append(url)
        if "/search/" in url:
            hits = self.searches.get(params["query"], [])
            articles = "".join(ARTICLE.format(register_id=register_id, name=name) for register_id, name in hits)
            return FakeResponse(SEARCH_PAGE.format(count=len(hits), articles=articles))
        name, tin = self.companies[url.rsplit("/", 1)[1]]
        return FakeResponse(COMPANY_PAGE.format(name=name, tin=tin))


class RegisterTest(unittest.TestCase):
    def test_search_and_company_pages(self):
        page = SEARCH_PAGE.format(count=1, articles=ARTICLE.format(register_id="37340274", name="&quot;GRAND TOBACCO&quot; LLC"))
        self.assertEqual(register.parse_search(page), [("37340274", '"GRAND TOBACCO" LLC')])
        self.assertEqual(register.parse_search(SEARCH_PAGE.format(count=0, articles="")), [])
        name, details = register.parse_company(COMPANY_PAGE.format(name="&quot;ГРАНД ТОБАКО&quot; ООО", tin="02216066"))
        self.assertEqual(name, '"ГРАНД ТОБАКО" ООО')
        self.assertIn("02216066", details)

    def test_lookup_reads_both_languages_and_checks_the_tin(self):
        client = FakeRegister({"02216066": [("37340274", '"GRAND TOBACCO" LLC')]}, {"37340274": ('"ГРАНД ТОБАКО" ООО', "02216066")})
        record = register.lookup(client, "02216066")
        self.assertEqual((record["status"], record["register_id"], record["listed_en"], record["listed_ru"]),
                         ("found", "37340274", '"GRAND TOBACCO" LLC', '"ГРАНД ТОБАКО" ООО'))
        self.assertEqual(client.requested, [f"{register.BASE_URL}/en/search/companies", f"{register.BASE_URL}/ru/companies/37340274"])

    def test_lookup_rejects_a_hit_with_another_tin(self):
        client = FakeRegister({"02216066": [("1", "OTHER LLC")]}, {"1": ("ДРУГОЕ ООО", "09999999")})
        self.assertEqual(register.lookup(client, "02216066")["status"], "tin_mismatch")
        self.assertEqual(register.lookup(FakeRegister({}, {}), "02216066")["status"], "not_found")

    def test_lookup_does_not_choose_between_two_entities_of_one_tin(self):
        client = FakeRegister({"02251606": [("1", "«Ֆասթ Բանկ» ՓԲԸ"), ("2", "«FAST KREDIT KAPITAL» UNIVERSAL VARKAYIN KAZMAKERPUTYUN CJSC")]},
                              {"1": ("«Ֆասթ Բանկ» ՓԲԸ", "02251606"), "2": ("«ФАСТ КРЕДИТ КАПИТАЛ» ЗАО", "02251606")})
        record = register.lookup(client, "02251606")
        self.assertEqual((record["status"], record["listed_en"]), ("ambiguous", ""))

    def ranking(self):
        connection = duckdb.connect()
        connection.execute("CREATE TABLE v_major_taxpayer_latest (taxpayer_tin VARCHAR, reference_year INTEGER, reference_month INTEGER, total_1000_amd DOUBLE)")
        connection.execute("CREATE TABLE dim_taxpayer_name (taxpayer_tin VARCHAR, name_hy VARCHAR)")
        connection.execute("""INSERT INTO v_major_taxpayer_latest VALUES
            ('00000001', 2025, 12, 50), ('00000002', 2025, 12, 90), ('00000002', 2026, 9, 5), ('00000003', 2026, 9, 70),
            ('00000004', 2024, 12, 999), ('00000005', 2026, 9, 80), ('00000005', 2019, 3, 1)""")
        connection.execute("""INSERT INTO dim_taxpayer_name VALUES ('00000001', '«ՄԵԿ»'), ('00000002', '«ԵՐԿՈՒ»'), ('00000003', '«ԵՐԵՔ»'),
            ('00000004', '«ՉՈՐՍ»'), ('00000005', '«ՀԻՆԳ»')""")
        return connection

    def test_selection_starts_with_the_annual_ranking(self):
        connection = self.ranking()
        # The annual ranking of the year by total, then the others by the latest period that lists them and the total there.
        self.assertEqual(register.selected_tins(connection, 2025), ["00000002", "00000001", "00000005", "00000003", "00000004"])
        self.assertEqual(register.selected_tins(connection, 2025, 2), ["00000002", "00000001"])
        self.assertEqual(register.published_spellings(connection)["00000003"], ["«ԵՐԵՔ»"])

    def test_register_site_is_asked_only_where_the_snapshot_cannot_answer(self):
        snapshot = {"00000001": {"name_hy": "«ՄԵԿ»"}, "00000005": {"name_hy": "«ՀԻՆԳ»"}, "00000003": {"name_hy": "«ԱՅԼ ԱՆՈՒՆ»"}}
        client = FakeRegister({}, {})
        with mock.patch.object(register.duckdb, "connect", return_value=self.ranking()), mock.patch.object(register, "LIVE_TOP", 1), \
                mock.patch.object(register, "read_cache", return_value={}), mock.patch.object(register, "read_snapshot", return_value=snapshot), \
                mock.patch.object(register, "write_cache") as written:
            register.fetch_names(2025, client=client)
        # 00000002 leads the selection; 00000003 is held under a name SRC never published; 00000004 is not in the snapshot.
        self.assertEqual(sorted(written.call_args.args[0]), ["00000002", "00000003", "00000004"])

    def test_live_all_refreshes_cached_and_snapshot_answers(self):
        with mock.patch.object(register.duckdb, "connect", return_value=self.ranking()), \
                mock.patch.object(register, "read_cache", return_value={"00000001": {"tin": "00000001"}}), \
                mock.patch.object(register, "read_snapshot", return_value={"00000001": {"name_hy": "«ՄԵԿ»"}}), \
                mock.patch.object(register, "lookup", side_effect=lambda client, tin: {"tin": tin, "status": "not_found"}) as lookup, \
                mock.patch.object(register, "write_cache"):
            register.fetch_names(2025, client=FakeRegister({}, {}), live_all=True)
        self.assertEqual(lookup.call_count, 5)

    def test_lookup_skips_branches_and_institutions_of_the_company(self):
        unavailable = " (The company name is not available in the current language.)"
        client = FakeRegister(
            {"00046317": [("1", '"GAZPROM ARMENIA"CLOSED TYPE JOINT-STOCK COMPANY INSTITUTION'), ("2", "GAZPROM ARMENIA CJSC"),
                          ("3", "«ԳԱԶՊՐՈՄ ԱՐՄԵՆԻԱ» ՓԲԸ-Ն ՇԻՐԱԿԻ ՄԱՍՆԱՃՅՈՒՂ BR" + unavailable), ("4", "KOTAYQI MASNACHYUGH BR")]},
            {"2": ("ГАЗПРОМ АРМЕНИЯ ЗАО", "00046317")})
        record = register.lookup(client, "00046317")
        self.assertEqual((record["status"], record["register_id"], record["listed_ru"]), ("found", "2", "ГАЗПРОМ АРМЕНИЯ ЗАО"))
        self.assertEqual(len(client.requested), 2)
        only_branches = FakeRegister({"00046317": [("4", "KOTAYQI MASNACHYUGH BR")]}, {})
        self.assertEqual(register.lookup(only_branches, "00046317")["status"], "ambiguous")

    def test_snapshot_keeps_the_latest_record_of_the_company_itself(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "eregister.parquet"
            connection = duckdb.connect()
            connection.execute("""
                CREATE TABLE records AS SELECT * FROM (VALUES
                    ('1', '02216066', '«ԳՐԱՆԴ ՏՈԲԱԿՈ» ՀԱՅ-ԿԱՆԱԴԱԿԱՆ Հ/Ձ', 'ՍՊԸ', '110', '96.09.0', '2023-11-22T10:00:00',
                     {'name_en': '"OLD"', 'name_ru': '"СТАРОЕ"', 'zcode': 37340274, 'inactive': '0'}),
                    ('7', '02216066', '«ԳՐԱՆԴ ՏՈԲԱԿՈ»', 'ՍՊԸ', '110', '12.00.0', '2023-11-22T10:00:00',
                     {'name_en': '"GRAND TOBACCO"', 'name_ru': '"ГРАНД ТОБАКО"', 'zcode': 37340274, 'inactive': '0'}),
                    ('9', '02216066', '«ԳՐԱՆԴ ՏՈԲԱԿՈ» ՍՊԸ ՄԱՍՆԱՃՅՈՒՂ', 'ԱՍ', '065', '47.19.0', '2023-11-22T10:00:00',
                     {'name_en': '', 'name_ru': '', 'zcode': 5, 'inactive': '0'}),
                    ('3', '02251606', '«ՖԱՍԹ ԲԱՆԿ» ՓԲԸ', NULL, '888', '64.19.1', '2023-11-22T10:00:00',
                     {'name_en': '«ՖԱՍԹ ԲԱՆԿ» ՓԲԸ', 'name_ru': '«ՖԱՍԹ ԲԱՆԿ» ՓԲԸ', 'zcode': 56984993, 'inactive': '0'}),
                    ('8', '02251606', '«Ֆասթ Կրեդիտ Կապիտալ» ՈՒՎԿ ՓԲԸ', NULL, '888', '64.3', '2023-11-22T10:00:00',
                     {'name_en': '', 'name_ru': '', 'zcode': 41377520, 'inactive': '1'}),
                    ('4', '72966983', 'ԱՆՈՒՆ ԱԶԳԱՆՈՒՆ', 'Ա/Ձ', '010', '47.19.0', '2023-11-22T10:00:00',
                     {'name_en': 'NAME', 'name_ru': 'ИМЯ', 'zcode': 77, 'inactive': '0'}),
                    ('5', '09999999', '«ԱՅԼ»', 'ՍՊԸ', '110', '62.01.0', '2023-11-22T10:00:00',
                     {'name_en': '', 'name_ru': '', 'zcode': 1, 'inactive': '0'})
                ) AS t(id, taxid, "name-am", "company-type", "company-type-id", "industry-code", horodatage, extra_json_data)
            """)
            connection.execute(f"COPY records TO '{source}' (FORMAT parquet)")
            records = {record["tin"]: record for record in
                       register.snapshot_records(connection, source, ["02216066", "02251606", "72966983", "00000000"])}
        self.assertEqual(set(records), {"02216066", "02251606", "72966983"})
        company = records["02216066"]
        self.assertEqual((company["register_id"], company["name_en"], company["industry_code"], company["records"], company["snapshot_date"]),
                         ("37340274", '"GRAND TOBACCO"', "12.00.0", 3, "2023-11-22"))
        # The closed credit organisation has the later record, the active bank is kept.
        self.assertEqual((records["02251606"]["industry_code"], records["02251606"]["inactive"]), ("64.19.1", "false"))
        # The name of a sole proprietor is the name of a person and is not copied.
        person = records["72966983"]
        self.assertEqual((person["name_hy"], person["name_en"], person["name_ru"], person["register_id"], person["industry_code"]),
                         ("", "", "", "", "47.19.0"))

    def test_cache_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "register_names.csv"
            records = {"02216066": {"tin": "02216066", "register_id": "37340274", "listed_en": '"GRAND TOBACCO" LLC',
                                    "listed_ru": '"ГРАНД ТОБАКО" ООО', "status": "found", "fetched_on": "2026-12-06"}}
            register.write_cache(records, path)
            self.assertEqual(register.read_cache(path), records)


class LicenceTest(unittest.TestCase):
    def test_list_blocks_give_name_and_tin(self):
        self.assertEqual(licences.parse_list(LICENCE_PAGE),
                         [('"ACBA BANK" OJSC', "02520007"), ('"Fast Bank" CJSC', ""), ('"UniBank" OJSC', "02559077")])

    def test_a_tin_printed_for_two_organisations_is_not_evidence(self):
        records = [
            {"licence_type": "insurance_company", "name_en": "ARMENIA INSURANCE", "tin": "02706942"},
            {"licence_type": "insurance_company", "name_en": "REGO INSURANCE", "tin": "02706942"},
            {"licence_type": "bank", "name_en": "ACBA BANK", "tin": "02520007"},
            {"licence_type": "bank", "name_en": "Fast Bank", "tin": ""},
        ]
        self.assertEqual(list(licences.by_tin(records)), ["02520007"])


class NameTest(unittest.TestCase):
    def test_official_name_keeps_spelling_and_drops_quotation_marks(self):
        self.assertEqual(reference.official_name('"CPS ENERGY GROUP" LLC'), "CPS ENERGY GROUP LLC")
        self.assertEqual(reference.official_name("«МОБАЙЛ СЕНТР АРТ» ООО"), "МОБАЙЛ СЕНТР АРТ ООО")
        self.assertEqual(reference.official_name("JTI ARMENIA CJSC"), "JTI ARMENIA CJSC")

    def test_a_name_missing_in_the_language_is_not_official(self):
        for listed in ("«ՖԼԵՇ» LLC (The company name is not available in the current language.)",
                       "«ՖԼԵՇ» ООО (Название компании недоступно на текущем языке.)",
                       "«Արդշինբանկ» ԲԲԸ OJSC", '"" LLC', "", None):
            with self.subTest(listed=listed):
                self.assertIsNone(reference.official_name(listed))

    def test_legal_form_survives_a_missing_name(self):
        self.assertEqual(reference.legal_form("«ՖԼԵՇ» LLC (The company name is not available in the current language.)"), "LLC")
        self.assertEqual(reference.legal_form("«ՖԼԵՇ» ООО (Название компании недоступно на текущем языке.)"), "ООО")
        self.assertEqual(reference.legal_form('"GRAND TOBACCO" LLC'), "LLC")
        self.assertIsNone(reference.legal_form("«ԻՆԵԿՈԲԱՆԿ» ՓԲԸ"))
        self.assertIsNone(reference.legal_form("COCA-COLA HBC ARMENIA"))

    def test_passes_are_compared_without_case_punctuation_and_legal_form(self):
        self.assertIsNone(reference.difference("SOFT CONSTRUCT CJSC", "SoftConstruct"))
        self.assertIsNone(reference.difference('"D&H GROUP" LLC', "D and H Group"))
        self.assertIsNone(reference.difference("ЗЕЛЁНЫЙ ООО", "Зеленый"))
        self.assertEqual(reference.difference("MOBILE CENTRE ART LLC", "Mobile Center Art"), "spelling")
        self.assertEqual(reference.difference("ДЖЕЙ ТИ АЙ АРМЕНИЯ ЗАО", "JTI Армения"), "different")
        self.assertEqual(reference.difference("ИМВБАМ ООО", "IMVBAM"), "script")
        self.assertEqual(reference.difference("CITY LLC", "Yerevan City"), "different")

    def test_official_row_needs_both_languages(self):
        taxpayer = {"tin": "02216066", "name_hy": "«ԳՐԱՆԴ ՏՈԲԱԿՈ»", "mining": False}
        record = {"status": "found", "register_id": "37340274", "listed_en": '"GRAND TOBACCO" LLC', "listed_ru": '"ГРАНД ТОБАКО" ООО',
                  "fetched_on": "2026-12-16"}
        row = reference.official_row(taxpayer, record)
        self.assertEqual((row["name_en"], row["name_ru"], row["method"], row["reviewed"]),
                         ("GRAND TOBACCO LLC", "ГРАНД ТОБАКО ООО", "official", "false"))
        self.assertEqual(row["source_url"], "https://e-register.moj.am/en/companies/37340274")
        self.assertIn("2026-12-16", row["note"])
        self.assertIsNone(reference.official_row(taxpayer, {**record, "listed_ru": "«ԳՐԱՆԴ ՏՈԲԱԿՈ» ООО"}))
        self.assertIsNone(reference.official_row(taxpayer, {**record, "status": "ambiguous"}))
        self.assertIsNone(reference.official_row(taxpayer, None))

    def test_snapshot_names_stand_in_only_for_a_tin_that_was_never_requested(self):
        taxpayer = {"tin": "02216066", "name_hy": "«ԳՐԱՆԴ ՏՈԲԱԿՈ»", "mining": False}
        archived = {"register_id": "37340274", "name_hy": "«ԳՐԱՆԴ ՏՈԲԱԿՈ»", "legal_form_hy": "ՍՊԸ", "name_en": '"GRAND TOBACCO"',
                    "name_ru": '"ГРАНД ТОБАКО"', "snapshot_date": "2023-11-22"}
        row = reference.official_row(taxpayer, None, archived)
        self.assertEqual((row["name_en"], row["name_ru"], row["method"]), ("GRAND TOBACCO LLC", "ГРАНД ТОБАКО ООО", "official"))
        self.assertEqual(reference.official_row(taxpayer, None, {**archived, "legal_form_hy": "ՀԿ"})["name_en"], "GRAND TOBACCO")
        self.assertEqual(row["source_url"], "https://e-register.moj.am/en/companies/37340274")
        self.assertIn("2023-11-22", row["note"])
        # The page read today prints no Russian name: the older record does not overrule it.
        fresh = {"status": "found", "register_id": "37340274", "listed_en": '"GRAND TOBACCO" LLC', "listed_ru": "«ԳՐԱՆԴ ՏՈԲԱԿՈ» ООО"}
        self.assertIsNone(reference.official_row(taxpayer, fresh, archived))
        self.assertIsNone(reference.official_row(taxpayer, None, {**archived, "name_ru": "«ԳՐԱՆԴ ՏՈԲԱԿՈ»"}))
        self.assertIsNone(reference.official_row(taxpayer, None, {**archived, "register_id": ""}))

    def test_snapshot_name_must_be_one_that_src_published(self):
        archived = {"register_id": "1", "name_hy": "«ԻՆՏԵՐԱ ԳՐՈՒՊ»", "legal_form_hy": "ՍՊԸ", "name_en": '"INTERA GROUP"',
                    "name_ru": '"ИНТЕРА ГРУП"', "snapshot_date": "2023-11-22"}
        renamed = {"tin": "02854809", "name_hy": "«ՇԱՐՄԱԽ»", "mining": False, "spellings": ["«ՇԱՐՄԱԽ»", "ՇԱՐՄԱԽ ՍՊԸ"]}
        self.assertIsNone(reference.official_row(renamed, None, archived))
        earlier = {**renamed, "spellings": ["«ՇԱՐՄԱԽ»", "ԻՆՏԵՐԱ ԳՐՈՒՊ ՍՊԸ"]}
        self.assertEqual(reference.official_row(earlier, None, archived)["name_en"], "INTERA GROUP LLC")
        self.assertTrue(reference.same_armenian_name("«ԳՐԱՆԴ ՏՈԲԱԿՈ» ՍՊԸ", "գրանդ տոբակո"))
        self.assertFalse(reference.same_armenian_name("", ""))

    def test_legal_form_is_not_repeated(self):
        self.assertEqual(reference.with_form("NAT FOOD", "LLC"), "NAT FOOD LLC")
        self.assertEqual(reference.with_form("A.V.A.S. LLC", "LLC"), "A.V.A.S. LLC")
        self.assertEqual(reference.with_form("ООО А.В.А.С.", "ООО"), "ООО А.В.А.С.")
        self.assertEqual(reference.with_form("Z GROUP LIMITED LIABILITY COMPANY", "LLC"), "Z GROUP LIMITED LIABILITY COMPANY")
        self.assertEqual(reference.with_form("AYB LEARNING HUB FOUNDATION", "Fund"), "AYB LEARNING HUB FOUNDATION")
        self.assertEqual(reference.with_form("ФОНД ЦЕНТР НАУЧНЫХ ИННОВАЦИЙ", "Фонд"), "ФОНД ЦЕНТР НАУЧНЫХ ИННОВАЦИЙ")
        self.assertEqual(reference.with_form("ГНО ЦЕНТР МОНИТОРИНГА", "ГНКО"), "ГНО ЦЕНТР МОНИТОРИНГА")
        # The form of the owner inside the name is not the form of the company itself.
        self.assertEqual(reference.with_form("AEG SERVICE OF GAZPROM ARMENIA CLOSED JOINT STOCK COMPANY", "LLC"),
                         "AEG SERVICE OF GAZPROM ARMENIA CLOSED JOINT STOCK COMPANY LLC")
        self.assertEqual(reference.with_form("Branch of Renco", ""), "Branch of Renco")

    def test_a_russian_name_in_the_english_field_is_not_official(self):
        taxpayer = {"tin": "01326176", "name_hy": "«ԱՐԲԱՏ ՎՈՒԴ»", "mining": False}
        archived = {"register_id": "1", "name_hy": "«ԱՐԲԱՏ ՎՈՒԴ»", "legal_form_hy": "ՍՊԸ", "name_en": '"ARBAT ВООD"',
                    "name_ru": '"АРБАТ ВУД"', "snapshot_date": "2023-11-22"}
        self.assertIsNone(reference.official_row(taxpayer, None, archived))
        self.assertEqual(reference.official_row(taxpayer, None, {**archived, "name_en": '"ARBAT WOOD"'})["name_en"], "ARBAT WOOD LLC")


class SectorTest(unittest.TestCase):
    def test_activity_words(self):
        cases = {
            "«ԵՐԵՎԱՆԻ ՊԵՏԱԿԱՆ ՀԱՄԱԼՍԱՐԱՆ»": ("P", "85", "high"),
            "«ՆԱԻՐԻ» ԲԺՇԿԱԿԱՆ ԿԵՆՏՐՈՆ": ("Q", "86", "high"),
            "«ԵՐԵՎԱՆԻ ԿՈՆՅԱԿԻ ԳՈՐԾԱՐԱՆ»": ("C", "11", "high"),
            "«ՀԱՅԿԱԿԱՆ ԱՏՈՄԱՅԻՆ ԷԼԵԿՏՐԱԿԱՅԱՆ»": ("D", "35", "high"),
            "«ՀԱՐԱՎԿՈՎԿԱՍՅԱՆ ԵՐԿԱԹՈՒՂԻ»": ("H", "49", "high"),
            "ԿՈՆՎԵՐՍ ԲԱՆԿ": ("K", "64", "high"),
            "«ԱՊԱՌԱԺ ՄԱՅՆԻՆԳ»": ("B", "", "medium"),
            "«ԶԱՆԳԵԶՈՒՐԻ ՊՂՆՁԱՄՈԼԻԲԴԵՆԱՅԻՆ ԿՈՄԲԻՆԱՏ»": ("B", "07", "high"),
            "ԱՐԵԳԱԿ ՈՒՎԿ": ("K", "64", "high"),
        }
        for name, expected in cases.items():
            with self.subTest(name=name):
                self.assertEqual(reference.sector_by_keyword(name), expected)

    def test_brand_words_are_not_activity_words(self):
        # The last three carry a word with two readings: a pharmacy or a farm, a mine or a bakery, a bank or a banquet.
        for name in ("«ՍՈՖԹ ԿՈՆՍՏՐԱԿՏ»", "«ՄԵԳԱ ԹՐԵՅԴ»", "«ՋԵՐՄՈՒԿ ԳՐՈՒՊ»", "«ՍԻԹԻ»",
                     "«ՖԱՐՄ ՍԻՍԱՐ»", "«ՀԱՑԻ ԿՈՄԲԻՆԱՏ»", "«ԲԱՆԿԵՏ ՀՈԼ»"):
            with self.subTest(name=name):
                self.assertIsNone(reference.sector_by_keyword(name))

    def test_registers_outrank_the_name(self):
        licensed = {"02520007": {"licence_type": "bank", "name_en": '"ACBA BANK" OJSC', "source_url": "https://www.cba.am/en/licensed-banks/"}}
        mining = reference.rule_sector({"tin": "09400818", "name_hy": "«ԶԱՆԳԵԶՈՒՐԻ ՊՂՆՁԱՄՈԼԻԲԴԵՆԱՅԻՆ ԿՈՄԲԻՆԱՏ»", "mining": True}, licensed)
        self.assertEqual((mining["nace_section"], mining["basis"]), ("B", "mining_register"))
        bank = reference.rule_sector({"tin": "02520007", "name_hy": "ԱԿԲԱ ԲԱՆԿ", "mining": False}, licensed)
        self.assertEqual((bank["nace_section"], bank["nace_division"], bank["basis"], bank["source_url"]),
                         ("K", "64", "licence_register", "https://www.cba.am/en/licensed-banks/"))
        keyword = reference.rule_sector({"tin": "00000291", "name_hy": "ԿՈՆՎԵՐՍ ԲԱՆԿ", "mining": False}, {})
        self.assertEqual((keyword["basis"], keyword["reviewed"]), ("name_keyword", "false"))
        self.assertIsNone(reference.rule_sector({"tin": "01282006", "name_hy": "«ՍԻԹԻ»", "mining": False}, licensed))

    def test_declared_activity_code(self):
        self.assertEqual(reference.declared_sector({"industry_code": "46.35.0"}), ("G", "46", "46.35.0"))
        self.assertEqual(reference.declared_sector({"industry_code": "64.3"}), ("K", "64", "64.3"))
        # Placeholders of the register and a missing record are no evidence.
        for code in ("96.09.0", "47.19.0", "99.00.0", "", "abc"):
            with self.subTest(code=code):
                self.assertIsNone(reference.declared_sector({"industry_code": code}))
        self.assertIsNone(reference.declared_sector(None))

    def test_declared_code_ranks_between_the_licence_lists_and_a_weak_keyword(self):
        day = {"snapshot_date": "2023-11-22"}
        taxpayer = {"tin": "01043531", "name_hy": "«ՆԵՎԻՍ»", "mining": False}
        row = reference.rule_sector(taxpayer, {}, {"01043531": {"industry_code": "46.35.0", **day}})
        self.assertEqual((row["nace_section"], row["nace_division"], row["basis"], row["confidence"], row["reviewed"]),
                         ("G", "46", "state_register", "medium", "false"))
        self.assertIn("46.35.0", row["note"])
        self.assertIsNone(reference.rule_sector(taxpayer, {}, {"01043531": {"industry_code": "96.09.0", **day}}))
        vague = reference.rule_sector(taxpayer, {}, {"01043531": {"industry_code": "46.90.0", **day}})
        self.assertEqual(vague["confidence"], "low")
        # An unambiguous word in the name outranks a declared code that says something else.
        cascade = {"tin": "02619957", "name_hy": "«ՔՈՆԹՈՒՐԳԼՈԲԱԼ ՀԻԴՐՈ ԿԱՍԿԱԴ»", "mining": False}
        row = reference.rule_sector(cascade, {}, {"02619957": {"industry_code": "71.12.2", **day}})
        self.assertEqual((row["nace_section"], row["basis"]), ("D", "name_keyword"))
        # A weak word and the declared code that agree make a firm label.
        cement = {"tin": "04231806", "name_hy": "«ՇԻՆՑԵՄԵՆՏ»", "mining": False}
        row = reference.rule_sector(cement, {}, {"04231806": {"industry_code": "23.51.0", **day}})
        self.assertEqual((row["nace_section"], row["nace_division"], row["basis"], row["confidence"]), ("C", "23", "state_register", "high"))
        licensed = {"04231806": {"licence_type": "bank", "name_en": "X", "source_url": "https://www.cba.am/en/licensed-banks/"}}
        self.assertEqual(reference.rule_sector(cement, licensed, {"04231806": {"industry_code": "23.51.0", **day}})["basis"], "licence_register")

    def test_every_section_has_a_division_range_and_three_titles(self):
        self.assertEqual("".join(reference.SECTIONS), "ABCDEFGHIJKLMNOPQRSTU")
        previous = 0
        for section, (first, last, hy, en, ru) in reference.SECTIONS.items():
            with self.subTest(section=section):
                self.assertTrue(previous < first <= last)
                self.assertTrue(hy and en and ru)
                self.assertRegex(hy, "[Ա-֏]")
                self.assertNotRegex(en + ru, "[Ա-֏]")
                self.assertRegex(ru, "[а-я]")
                previous = last


class FileTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)

    def write(self, name: str, fields, rows: list[dict]) -> Path:
        path = self.directory / name
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        return path

    def name_row(self, **changes) -> dict:
        return {"tin": "02216066", "name_hy": "«ԳՐԱՆԴ ՏՈԲԱԿՈ»", "name_en": "GRAND TOBACCO LLC", "name_ru": "ГРАНД ТОБАКО ООО",
                "method": "official", "source_url": "https://e-register.moj.am/en/companies/37340274", "reviewed": "false",
                "note": "", **changes}

    def sector_row(self, **changes) -> dict:
        return {"tin": "02216066", "nace_section": "C", "nace_division": "12", "basis": "model_knowledge", "source_url": "",
                "confidence": "high", "reviewed": "false", "note": "", **changes}

    def test_valid_files_are_read(self):
        names = reference.read_names(self.write("names.csv", reference.NAME_FIELDS, [self.name_row()]))
        self.assertEqual(names[0]["name_en"], "GRAND TOBACCO LLC")
        sectors = reference.read_sectors(self.write("sectors.csv", reference.SECTOR_FIELDS, [
            self.sector_row(), self.sector_row(tin="01282006", nace_section="", nace_division="", basis="unknown", confidence=""),
        ]))
        self.assertEqual([row["basis"] for row in sectors], ["model_knowledge", "unknown"])
        self.assertEqual(reference.read_names(self.directory / "missing.csv"), [])

    def test_bad_name_rows_stop_the_build(self):
        cases = {
            "not eight digits": self.name_row(tin="2216066"),
            "unknown method": self.name_row(method="google"),
            "both an English and a Russian name": self.name_row(name_ru=""),
            "needs the URL": self.name_row(source_url=""),
        }
        for message, row in cases.items():
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                reference.read_names(self.write("names.csv", reference.NAME_FIELDS, [row]))
        with self.assertRaisesRegex(ValueError, "listed twice"):
            reference.read_names(self.write("names.csv", reference.NAME_FIELDS, [self.name_row(), self.name_row()]))

    def test_bad_sector_rows_stop_the_build(self):
        cases = {
            "unknown basis": self.sector_row(basis="tax_mix"),
            "not a NACE Rev. 2 section": self.sector_row(nace_section="X"),
            "does not belong to section C": self.sector_row(nace_division="64"),
            "unknown confidence": self.sector_row(confidence=""),
            "needs the URL": self.sector_row(basis="web_source"),
            "carries no section": self.sector_row(basis="unknown"),
        }
        for message, row in cases.items():
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                reference.read_sectors(self.write("sectors.csv", reference.SECTOR_FIELDS, [row]))

    def test_generated_rows_never_replace_reviewed_or_hand_written_ones(self):
        generated = self.name_row()
        reviewed = self.name_row(name_en="Grand Tobacco", reviewed="true")
        self.assertIs(reference.keep(reviewed, generated, ("method", reference.NAME_METHODS[1:])), reviewed)
        brand = self.name_row(name_en="Grand Tobacco", method="known_brand", source_url="")
        self.assertIs(reference.keep(brand, generated, ("method", reference.NAME_METHODS[1:])), generated)
        self.assertIs(reference.keep(brand, None, ("method", reference.NAME_METHODS[1:])), brand)
        self.assertIs(reference.keep(None, generated, ("method", reference.NAME_METHODS[1:])), generated)
        snapshot = self.name_row(note="name and legal form as registered on 2023-11-22 (register snapshot)")
        live = self.name_row(name_en="Grand Tobacco Current", note="name as printed by the register site on 2026-12-16")
        self.assertIs(reference.keep(snapshot, live, ("method", reference.NAME_METHODS[1:])), live)
        self.assertIs(reference.keep(live, snapshot, ("method", reference.NAME_METHODS[1:])), live)
        older_live = self.name_row(note="name as printed by the register site on 2026-12-01")
        self.assertIs(reference.keep(live, older_live, ("method", reference.NAME_METHODS[1:])), live)
        known = self.sector_row()
        licence = self.sector_row(basis="licence_register", source_url="https://www.cba.am/en/licensed-banks/")
        self.assertIs(reference.keep(known, licence, ("basis", ("unknown",))), known)
        unknown = self.sector_row(nace_section="", nace_division="", basis="unknown", confidence="")
        self.assertIs(reference.keep(unknown, licence, ("basis", ("unknown",))), licence)
        # An activity word fills a gap; it does not undo a deliberate "unknown".
        keyword = self.sector_row(basis="name_keyword", confidence="medium")
        self.assertIs(reference.keep(unknown, keyword, ("basis", ("unknown",))), unknown)
        self.assertIs(reference.keep(None, keyword, ("basis", ("unknown",))), keyword)

    def test_update_writes_only_unreviewed_rows(self):
        taxpayers = [{"tin": "02216066", "name_hy": "«ԳՐԱՆԴ ՏՈԲԱԿՈ»", "mining": False},
                     {"tin": "09400818", "name_hy": "«ԶԱՆԳԵԶՈՒՐԻ ՊՂՆՁԱՄՈԼԻԲԴԵՆԱՅԻՆ ԿՈՄԲԻՆԱՏ»", "mining": True}]
        cache = {"02216066": {"status": "found", "register_id": "37340274", "listed_en": '"GRAND TOBACCO" LLC', "listed_ru": '"ГРАНД ТОБАКО" ООО'},
                 "09400818": {"status": "found", "register_id": "1", "listed_en": "«ԶՊՄԿ» CJSC", "listed_ru": "«ԶՊՄԿ» ЗАО"}}
        names_path, sectors_path = self.directory / "taxpayer_names.csv", self.directory / "taxpayer_sectors.csv"
        with mock.patch.object(reference, "NAMES_PATH", names_path), mock.patch.object(reference, "SECTORS_PATH", sectors_path), \
                mock.patch.object(reference, "SECOND_PASS_PATH", self.directory / "second_pass.csv"), \
                mock.patch.object(reference, "REVIEW_PATH", self.directory / "review_queue.csv"), \
                mock.patch.object(reference, "SAMPLE_PATH", self.directory / "review_sample.csv"), \
                mock.patch.object(reference, "UNCERTAIN_PATH", self.directory / "uncertain_rows.csv"), \
                mock.patch.object(reference, "selected_taxpayers", return_value=taxpayers), \
                mock.patch.object(reference.register, "read_cache", return_value=cache), \
                mock.patch.object(reference.register, "read_snapshot", return_value={}), \
                mock.patch.object(reference.licences, "read_cache", return_value=[]), \
                mock.patch.object(reference.duckdb, "connect"):
            reference.update()
            names, sectors = reference.read_names(), reference.read_sectors()
        self.assertEqual([(row["tin"], row["method"], row["reviewed"]) for row in names], [("02216066", "official", "false")])
        self.assertEqual([(row["tin"], row["nace_section"], row["basis"], row["reviewed"]) for row in sectors],
                         [("02216066", "C", "name_keyword", "false"), ("09400818", "B", "mining_register", "false")])

    def test_review_queue_lists_every_disagreement(self):
        names = [self.name_row(), self.name_row(tin="01850138", name_en="MOBILE CENTRE ART LLC", name_ru="МОБАЙЛ СЕНТР АРТ ООО")]
        sectors = [self.sector_row(), self.sector_row(tin="01850138", nace_section="G", nace_division="47"),
                   self.sector_row(tin="01282006", nace_section="", nace_division="", basis="unknown", confidence="")]
        second = [
            {"tin": "02216066", "name_en": "Grand Tobacco", "name_ru": "Гранд Тобако", "name_confidence": "high",
             "nace_section": "C", "nace_division": "", "sector_confidence": "high"},
            {"tin": "01850138", "name_en": "Mobile Center Art", "name_ru": "Мобайл Центр Арт", "name_confidence": "medium",
             "nace_section": "G", "nace_division": "46", "sector_confidence": "low"},
            {"tin": "01282006", "name_en": "City", "name_ru": "Сити", "name_confidence": "high",
             "nace_section": "G", "nace_division": "47", "sector_confidence": "high"},
        ]
        rows = reference.review_rows(names, sectors, second)
        self.assertEqual([(row["tin"], row["field"], row["kind"]) for row in rows], [
            ("01282006", "nace", "one_unknown"), ("01850138", "name_en", "spelling"),
            ("01850138", "name_ru", "spelling"), ("01850138", "nace", "division"),
        ])
        name_en = next(row for row in rows if row["tin"] == "01850138" and row["field"] == "name_en")
        self.assertEqual(name_en["second_pass"], "Mobile Center Art")
        # The second pass is not asked for a name the register prints: an empty name is no disagreement.
        silent = [{**second[1], "name_en": "", "name_ru": ""}]
        self.assertEqual([row["field"] for row in reference.review_rows(names, sectors, silent)], ["nace"])
        taxpayers = [{"tin": "01282006", "total_1000_amd": 50}, {"tin": "01850138", "total_1000_amd": 100}]
        prioritized = reference.review_rows(names, sectors, second, taxpayers)
        self.assertEqual(prioritized[0]["tin"], "01282006")
        self.assertEqual((prioritized[0]["rank"], prioritized[0]["total_1000_amd"]), (1, 50))
        self.assertTrue(all("source_url" in row and "reviewed" in row for row in prioritized))

    def test_sample_is_the_top_and_a_fixed_random_draw(self):
        taxpayers = [{"tin": f"{index:08d}", "name_hy": f"Ա{index}"} for index in range(1, 301)]
        names = {"00000001": {"name_en": "One LLC", "name_ru": "Уан ООО", "method": "known_brand", "source_url": "", "note": ""}}
        sectors = {"00000001": {"nace_section": "G", "nace_division": "46", "basis": "web_source", "confidence": "medium",
                                "source_url": "https://example.org/one", "note": "wholesale"}}
        rows = reference.sample_rows(taxpayers, names, sectors)
        self.assertEqual([row["rank"] for row in rows[:100]], list(range(1, 101)))
        self.assertEqual([row["sample"] for row in rows].count("random"), 100)
        self.assertTrue(all(row["rank"] > 100 for row in rows[100:]))
        self.assertEqual(rows, reference.sample_rows(taxpayers, names, sectors))
        self.assertEqual((rows[0]["name_en"], rows[0]["nace_section"], rows[0]["sector_source_url"]),
                         ("One LLC", "G", "https://example.org/one"))
        self.assertEqual(len(reference.sample_rows(taxpayers[:120], names, sectors)), 120)

    def test_uncertain_rows_are_the_ones_marked_as_doubtful(self):
        taxpayers = [{"tin": tin, "name_hy": tin} for tin in ("00000001", "00000002", "00000003", "00000004")]
        names = {"00000001": {"name_en": "San Food LLC", "name_ru": "Сан Фуд ООО", "note": "spelling not confirmed; ՍԱՆ may stand for Sun"},
                 "00000002": {"name_en": "Two LLC", "name_ru": "Ту ООО", "note": ""}}
        sectors = {"00000001": {"nace_section": "", "nace_division": "", "basis": "unknown", "confidence": "", "note": "no evidence"},
                   "00000002": {"nace_section": "F", "nace_division": "", "basis": "web_source", "confidence": "low", "note": "name only"},
                   "00000003": {"nace_section": "K", "nace_division": "64", "basis": "licence_register", "confidence": "high", "note": ""}}
        rows = reference.uncertain_rows(taxpayers, names, sectors)
        self.assertEqual([(row["rank"], row["field"], row["value"]) for row in rows],
                         [(1, "name", "San Food LLC | Сан Фуд ООО"), (1, "sector", "unknown"), (2, "sector", "F")])
        self.assertEqual(rows[2]["reason"], "low confidence (web_source): name only")


if __name__ == "__main__":
    unittest.main()
