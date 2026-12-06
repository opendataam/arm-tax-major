import csv
import re
import unittest

from arm_tax_major import config
from arm_tax_major.address_translation import normalize, translate_address

ARMENIAN = re.compile(r"[Ա-֏ﬓ-ﬗ]")


class EvLigatureTest(unittest.TestCase):
    """str.casefold() expands the ligature U+0587 to two letters; every spelling must give the same result."""

    def test_every_spelling_of_yerevan(self):
        for spelling in ("Երևան", "երևան", "ԵՐԵՎԱՆ", "ԵՐԵՒԱՆ", "Երեւան"):
            with self.subTest(spelling=spelling):
                self.assertEqual(normalize(spelling), "երեվան")
                self.assertEqual(translate_address(spelling, "en"), "Yerevan")
                self.assertEqual(translate_address(spelling, "ru"), "Ереван")

    def test_ligature_outside_the_gazetteer(self):
        self.assertEqual(translate_address("Նևադա փողոց 5", "en"), "Nevada Street 5")
        self.assertEqual(translate_address("Նևադա փողոց 5", "ru"), "Невада Улица 5")

    def test_ligature_in_a_multi_segment_address(self):
        self.assertEqual(translate_address("ԵՐԵՒԱՆ, ԿԵՆՏՐՈՆ", "en"), "Yerevan, Kentron")
        self.assertEqual(translate_address("Սևան", "ru"), "Севан")


class AbbreviationTest(unittest.TestCase):
    def test_abbreviation_glued_to_a_number(self):
        self.assertEqual(translate_address("ԲՆ.12", "en"), "Apartment 12")
        self.assertEqual(translate_address("ԲՆ.12", "ru"), "Квартира 12")

    def test_one_letter_abbreviation_before_a_number_or_at_the_end(self):
        self.assertEqual(translate_address("ԿՈՄԻՏԱՍԻ Փ. 12 Շ. 3", "en"), "Komitasi Street 12 Building 3")
        self.assertEqual(translate_address("ԱՐՇԱԿՈՒՆՅԱՑ 37 Տ.", "en"), "Arshakunyats 37 House")

    def test_initial_is_not_expanded(self):
        self.assertEqual(translate_address("Տ.ՊԵՏՐՈՍՅԱՆ 19", "en"), "T.Petrosyan 19")
        self.assertEqual(translate_address("Գ. ՆԺԴԵՀԻ 5", "en"), "G. Nzhdehi 5")

    def test_settlement_prefix(self):
        self.assertEqual(translate_address("Ք.ԱԲՈՎՅԱՆ", "en"), "Abovyan City")
        self.assertEqual(translate_address("Ք.ԱԲՈՎՅԱՆ", "ru"), "Город Абовян")
        self.assertEqual(translate_address("գ. Գողթ", "en"), "Goght Village")
        self.assertEqual(translate_address("ք. Երևան", "ru"), "Город Ереван")


class TranslationMemoryTest(unittest.TestCase):
    """The committed translation memory must match the transliterator and hold no untranslated Armenian text."""

    @classmethod
    def setUpClass(cls):
        with (config.TRANSLATIONS_DIR / "labels.csv").open(encoding="utf-8", newline="") as stream:
            cls.rows = [row for row in csv.DictReader(stream) if "address_transliteration" in row["method"]]

    def test_memory_has_address_rows(self):
        self.assertGreater(len(self.rows), 1000)

    def test_no_armenian_letters_left(self):
        leftovers = [row["hy"] for row in self.rows if ARMENIAN.search(row["en"]) or ARMENIAN.search(row["ru"])]
        self.assertEqual(leftovers, [])

    def test_memory_is_in_sync_with_the_transliterator(self):
        stale = [
            row["hy"] for row in self.rows
            if translate_address(row["hy"], "en") != row["en"] or translate_address(row["hy"], "ru") != row["ru"]
        ]
        self.assertEqual(stale, [], "run `make translate-local` to refresh data/translations/labels.csv")


if __name__ == "__main__":
    unittest.main()
