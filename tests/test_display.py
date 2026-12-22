import tempfile
import unittest
from pathlib import Path

from arm_tax_major import display, reference

CASE = {("en", "OF"): "of", ("en", "THE"): "the", ("en", "AND"): "and", ("en", "JTI"): "JTI", ("en", "GMBH"): "GmbH",
        ("ru", "И"): "и", ("ru", "В"): "в", ("ru", "НА"): "на", ("ru", "ФОНД"): "фонд", ("ru", "КОМБИНАТ"): "комбинат",
        ("ru", "ОБОГАТИТЕЛЬНЫЙ"): "обогатительный", ("ru", "ГОРНО"): "горно", ("ru", "ОБЩЕСТВА"): "общества",
        ("ru", "ОГРАНИЧЕННОЙ"): "ограниченной", ("ru", "ОТВЕТСТВЕННОСТЬЮ"): "ответственностью", ("ru", "ФИЛИАЛ"): "филиал"}


class DisplayNameTest(unittest.TestCase):
    def check(self, language, pairs, method="official"):
        for printed, shown in pairs.items():
            with self.subTest(printed=printed):
                self.assertEqual(display.display_name(printed, language, method, CASE), shown)

    def test_capitals_of_the_register_become_ordinary_case(self):
        self.check("en", {
            "GRAND TOBACCO LLC": "Grand Tobacco LLC", "JTI ARMENIA CJSC": "JTI Armenia CJSC", "VTB BANK CJSC": "VTB Bank CJSC",
            "WORLD OF METAL LLC": "World of Metal LLC", "THE OHM ENERGY LLC": "The Ohm Energy LLC",
            "LET'S BUILD LLC": "Let's Build LLC", "FICHTNER GMBH LLC": "Fichtner GmbH LLC", "ARIS-595 LLC": "Aris-595 LLC"})
        self.check("ru", {
            "КАПАНСКИЙ ГОРНО-ОБОГАТИТЕЛЬНЫЙ КОМБИНАТ ЗАО": "Капанский горно-обогатительный комбинат ЗАО",
            "А И К АМБАРЦУМЯННЕР ООО": "А и К Амбарцумяннер ООО", "В И В ООО": "В и В ООО", "ГА-НА ГРИГ ООО": "Га-На Григ ООО",
            "АРМЯНСКИЙ ФИЛИАЛ ОБЩЕСТВА С ОГРАНИЧЕННОЙ ОТВЕТСТВЕННОСТЬЮ АКСТИМ": "Армянский филиал общества с ограниченной ответственностью Акстим"})

    def test_a_name_in_mixed_case_is_left_alone(self):
        self.check("en", {"SoftConstruct CJSC": "SoftConstruct CJSC"})
        self.check("en", {"ATV LLC": "ATV LLC", "Z&A LLC": "Z&A LLC", "SPORTMASTER LLC": "Sportmaster LLC"}, method="known_brand")

    def test_a_repeated_legal_form_is_dropped(self):
        self.check("en", {
            "SPITAK LLC LLC": "Spitak LLC", "CJSC NORK CENTRE CJSC": "Nork Centre CJSC", "CINEMA FOUNDATION OF ARMENIA Fund": "Cinema Foundation of Armenia",
            "ZEGA LIMITED LIABILITY COMPANY LLC": "Zega LLC", "SHIRAK MUSEUM Fund": "Shirak Museum Fund", "WATER COMMITTEE STATE BODY": "Water Committee"})
        self.check("ru", {
            "ЗАО НОРК ЦЕНТР ЗАО": "Норк Центр ЗАО", "ФОНД КИНО АРМЕНИИ Фонд": "Фонд Кино Армении", "ШИРАК МУЗЕЙ Фонд": "Ширак Музей фонд",
            "ВОДНЫЙ КОМИТЕТ ГОСУДАРСТВЕННЫЙ ОРГАН": "Водный Комитет"})

    def test_marks_and_look_alike_letters_are_mended(self):
        self.check("en", {"<<AREG>> LLC": "Areg LLC", "''AREG'' LLC": "Areg LLC"})
        self.assertEqual(display.mend("EМИЛЯ", "ru"), "ЕМИЛЯ")
        self.assertEqual(display.mend("NVIDIA АРМЕНИЯ", "ru"), "NVIDIA АРМЕНИЯ")

    def test_a_hand_written_name_comes_first(self):
        row = {"tin": "00000001", "name_en": "VANADZORI KENTRON CJSC", "name_ru": "ВАНАДЗОРИ КЕНТРОН ЗАО", "method": "official"}
        own = {"00000001": {"display_en": "Vanadzor Center CJSC", "display_ru": ""}}
        self.assertEqual(display.display_names(row, CASE, own), {"display_en": "Vanadzor Center CJSC", "display_ru": "Ванадзори Кентрон ЗАО"})

    def test_files_are_validated(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "file.csv"
            for reader, header, rows in (
                    (display.read_case, "language,word,written", ("en,OF,on", "en,of,of", "hy,OF,of", "en,OF,of\nen,OF,of")),
                    (display.read_overrides, "tin,display_en,display_ru,reason", ("1,A,Б,x", "00000001,,,x", "00000001,A,Б,", "00000001,A,,x\n00000001,B,,x"))):
                for row in rows:
                    with self.subTest(row=row):
                        path.write_text(f"{header}\n{row}\n", encoding="utf-8")
                        self.assertRaises(ValueError, reader, path)

    def test_the_stored_files_are_valid(self):
        self.assertTrue(display.read_case())
        self.assertTrue(display.read_overrides())


class PlaceholderTest(unittest.TestCase):
    def test_a_form_printed_in_place_of_a_name_is_not_a_name(self):
        for listed in ('"" STATE BODY', '"" ГОСУДАРСТВЕННЫЙ ОРГАН', "ИKОТ", "ИКОТ", "FCBR"):
            with self.subTest(listed=listed):
                self.assertIsNone(reference.official_name(listed))


if __name__ == "__main__":
    unittest.main()
