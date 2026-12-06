import datetime
import unittest

from arm_tax_major.address_translation import translate_address
from arm_tax_major.build import transliterate_addresses
from arm_tax_major.parsers import parse_sheet
from arm_tax_major.parsers.common import REGISTRY_FAMILIES

SHEET = {"name": "Sheet1", "index": 1}


def parse(family: str, rows: dict, year: int | None = None):
    return parse_sheet({"family": family, "file_id": "x", "reference_year": year}, SHEET, rows)


CASH_REGISTER_ROWS = {
    1: {1: "Ցանկ"},
    4: {1: "Հ/Հ", 2: "ՀՎՀՀ", 3: "Հարկ վճարող", 4: "Կազմակերպաիրավական տեսակ", 5: "ՀԴՄ-ի գրանցման համար",
        6: "ՀԴՄ-ի գործարանային համար", 7: "ՀԴՄ մոդել"},
    5: {1: 1.0, 2: "00822152", 3: 745.0, 4: "ՍՊԸ", 5: "0601156", 6: "0101035", 7: "ՄԻԿՐՈ 103 Ֆ"},
    6: {1: 2.0, 2: "00109953", 3: "11.11.11.ԱԿՈՒՄԲ", 4: "ՍՊԸ", 5: "51804205", 7: "ԷԼՎԵՍ-ՄԻԿՐՈ-Ֆ"},
}
HEADER = {1: "Հ/Հ", 2: "ՀՎՀՀ", 3: "Հարկ վճարող"}


class CashRegisterListTest(unittest.TestCase):
    def setUp(self):
        self.result = parse("cash_register_deregistration", CASH_REGISTER_ROWS)

    def test_one_row_per_device(self):
        first, second = self.result.registry_entries
        self.assertEqual((first["sequence_no"], first["taxpayer_tin"], first["cash_register_registration_no"],
                          first["cash_register_serial_no"], first["cash_register_model"]),
                         (1, "00822152", "0601156", "0101035", "ՄԻԿՐՈ 103 Ֆ"))
        self.assertIsNone(second.get("cash_register_serial_no"))
        self.assertEqual(self.result.target_table, "registry_entry")
        self.assertEqual(self.result.parsed_rows, 2)

    def test_a_name_stored_as_a_number_keeps_its_printed_text(self):
        self.assertEqual(self.result.registry_entries[0]["taxpayer_name_hy"], "745")

    def test_every_number_is_accounted_for(self):
        self.assertEqual(self.result.consumed_numeric, {(5, 1), (5, 3), (6, 1)})

    def test_only_headers_become_notes(self):
        notes = {(note["row_num"], note["note_hy"]) for note in self.result.notes}
        self.assertIn((1, "Ցանկ"), notes)
        self.assertIn((4, "ՀԴՄ մոդել"), notes)
        self.assertFalse([note for note in self.result.notes if note["row_num"] > 4])


class ColumnOrderTest(unittest.TestCase):
    def test_two_row_header_with_a_group_caption(self):
        result = parse("microenterprise", {
            1: {1: "Հ/Հ", 2: "ՀՎՀՀ", 3: "Հարկ վճարող", 4: "Հարկման համակարգի վերաբերյալ` հարկման ռեժիմներում առկա տեղեկատվություն"},
            2: {4: "Միկրոձեռնարկատիրության սուբյեկտ համարվելու սկիզբ", 5: "Միկրոձեռնարկատիրության սուբյեկտ համարվելու ավարտ"},
            3: {1: 1.0, 2: "05001326", 3: "«ՄԻԿՐՈՄ»", 4: 45658.0, 5: 46022.0},
        }, 2025)
        entry, = result.registry_entries
        self.assertEqual((entry["period_start"], entry["period_end"]), (datetime.date(2025, 1, 1), datetime.date(2025, 12, 31)))
        self.assertEqual(entry["reference_year"], 2025)
        self.assertEqual(result.consumed_numeric, {(3, 1), (3, 4), (3, 5)})

    def test_layout_without_numbering(self):
        result = parse("microenterprise", {
            1: {1: "Ցանկ 2023 թվականի համար"},
            2: {1: "ՀՎՀՀ", 2: "Անվանում", 3: "Կազմակերպաիրավական տեսակ", 4: "Միկրոձեռնարկատիրության սկիզբ", 5: "Միկրոձեռնարկատիրության ավարտ"},
            3: {1: "66809428", 2: "ԱՐԹՈՒՐ ՄԱՐԳԱՐՅԱՆ", 3: "Անհատ ձեռնարկատեր  (ԱՁ)", 4: 44927.0, 5: 45291.0},
        }, 2023)
        entry, = result.registry_entries
        self.assertIsNone(entry.get("sequence_no"))
        self.assertEqual((entry["taxpayer_tin"], entry["taxpayer_name_hy"], entry["legal_form_hy"]),
                         ("66809428", "ԱՐԹՈՒՐ ՄԱՐԳԱՐՅԱՆ", "Անհատ ձեռնարկատեր (ԱՁ)"))

    def test_registration_date_keeps_the_printed_text(self):
        result = parse("deregistration", {
            4: {1: "Հ/Հ", 2: "ՀՎՀՀ", 3: "Հարկ վճարող", 4: "Կազմակերպաիրավական տեսակ", 5: "Գրանցման (հաշվառման) ամսաթիվ ",
                6: "Գրանցման (հաշվառման) համար "},
            5: {1: 1.0, 2: "01524385", 3: "ԱՆՈՒՇ", 4: "Անհատական (ընտանեկան) ձեռնարկություն", 5: "21.06.1994", 6: "273.020.00055 "},
        })
        entry, = result.registry_entries
        self.assertEqual((entry["registration_date"], entry["registration_date_raw"], entry["registration_number"]),
                         (datetime.date(1994, 6, 21), "21.06.1994", "273.020.00055"))

    def test_liquidation_list(self):
        result = parse("liquidated_taxpayers", {
            5: {1: "ՀՀ", 2: "Կազմակերպության անվանումը կամ անհատ ձեռնարկատիրոջ անունը, ազգանունը", 3: "ՀՎՀՀ",
                4: "Պետական գրանցման (հաշվառման) համարը", 5: "Գտնվելու կամ բնակության վայրը"},
            6: {1: 1.0, 2: "«ԵՐԱԶ-1» Ա/Կ", 3: "00000267", 4: "264.080.00796", 5: "ԵՐԵՎԱՆ ՓԱՓԱԶՅԱՆ 22Ա-4  "},
            7: {1: 2.0, 2: "ԳՈՒԼԻՆՅԱՆ ԿԱՐԵՆ Ա/Ձ", 3: "32541448", 4: 290.1194, 5: "   ", 9: "     "},
        }, 2017)
        first, second = result.registry_entries
        self.assertEqual((first["taxpayer_name_hy"], first["address_hy"]), ("«ԵՐԱԶ-1» Ա/Կ", "ԵՐԵՎԱՆ ՓԱՓԱԶՅԱՆ 22Ա-4"))
        self.assertEqual((second["registration_number"], second.get("address_hy")), ("290.1194", None))
        self.assertIn((7, 4), result.consumed_numeric)


class StrictLayoutTest(unittest.TestCase):
    def test_every_registry_family_uses_the_parser(self):
        for family in REGISTRY_FAMILIES:
            with self.subTest(family=family):
                result = parse(family, {1: HEADER, 2: {1: 1.0, 2: "00000267", 3: "ԱՆՈՒՇ"}})
                self.assertEqual((result.parse_status, result.sheet_type), ("parsed", "registry_list"))

    def test_unknown_column_stops_the_build(self):
        with self.assertRaisesRegex(ValueError, "Unknown registry column"):
            parse("deregistration", {1: {**HEADER, 4: "Նոր սյունակ"}, 2: {1: 1.0, 2: "00000267", 3: "ԱՆՈՒՇ"}})

    def test_unreadable_tin_stops_the_build(self):
        with self.assertRaisesRegex(ValueError, "Unreadable TIN"):
            parse("deregistration", {1: HEADER, 2: {1: 1.0, 2: "չկա", 3: "ԱՆՈՒՇ"}})

    def test_missing_header_stops_the_build(self):
        with self.assertRaisesRegex(ValueError, "No header row"):
            parse("deregistration", {1: {1: "Ցանկ"}, 2: {1: 1.0, 2: "00000267", 3: "ԱՆՈՒՇ"}})

    def test_footer_without_a_tin_becomes_a_note(self):
        result = parse("deregistration", {1: HEADER, 2: {1: 1.0, 2: "00000267", 3: "ԱՆՈՒՇ"}, 4: {1: "Ծանոթություն"}})
        self.assertEqual(len(result.registry_entries), 1)
        self.assertIn("Ծանոթություն", [note["note_hy"] for note in result.notes])


class RegistryAddressTest(unittest.TestCase):
    def test_settlement_in_front_of_the_street_keeps_its_conventional_spelling(self):
        self.assertEqual(translate_address("Երևան ՎՐԱՑԱԿԱՆ 4-26", "en"), "Yerevan Vratsakan 4-26")
        self.assertEqual(translate_address("Երևան ՎՐԱՑԱԿԱՆ 4-26", "ru"), "Ереван Врацакан 4-26")
        self.assertEqual(translate_address("Հրազդան ԿԵՆՏՐՈՆ 12", "ru"), "Раздан Кентрон 12")
        self.assertEqual(translate_address("Վայոց Ձոր ՄԱԼԻՇԿԱ", "en"), "Vayots Dzor Malishka")

    def test_a_name_that_only_starts_like_a_settlement_is_transliterated(self):
        self.assertEqual(translate_address("ԵՐԵՎԱՆՅԱՆ 12", "en"), "Erevanyan 12")

    def test_armenian_punctuation_is_replaced(self):
        self.assertEqual(translate_address("ԳԱՐԵԳԻՆ ՛Ա՛ 65Ա-5", "en"), "Garegin 'A' 65A-5")
        self.assertEqual(translate_address("ԳԱՐԵԳԻՆ ՛Ա՛ 65Ա-5", "ru"), "Гарегин 'А' 65А-5")

    def test_build_fills_both_languages_once_per_address(self):
        records = [{"address_hy": "Երևան ԲՈՒԴԱՂՅԱՆ 20"}, {"address_hy": "Երևան ԲՈՒԴԱՂՅԱՆ 20"}, {"taxpayer_tin": "00000267"}]
        cache = {}
        transliterate_addresses(records, cache)
        self.assertEqual((records[0]["address_en"], records[1]["address_ru"]), ("Yerevan Budaghyan 20", "Ереван Будагян 20"))
        self.assertNotIn("address_en", records[2])
        self.assertEqual(list(cache), ["Երևան ԲՈՒԴԱՂՅԱՆ 20"])


if __name__ == "__main__":
    unittest.main()
