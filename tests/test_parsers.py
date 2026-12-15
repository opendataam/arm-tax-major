import unittest

from arm_tax_major.local_translation import diplomatic_title
from arm_tax_major.parsers import parse_sheet
from arm_tax_major.parsers.common import FAMILY_NAMES, LIST_FAMILIES, REGISTRY_FAMILIES
from arm_tax_major.structured_translation import structured_text_translation

# Families that have no domain parser: PDF documents and anything the catalogue could not classify.
RAW_ONLY_FAMILIES = ("diplomatic_missions", "other")


class RawOnlyFallbackTest(unittest.TestCase):
    """Families without a domain parser must not be forced through the taxpayer-list parser."""

    def test_unknown_layouts_stay_in_raw_cell(self):
        for family in RAW_ONLY_FAMILIES:
            with self.subTest(family=family):
                result = parse_sheet({"family": family, "file_id": "x"}, {"name": "Sheet1", "index": 1}, [])
                self.assertEqual(result.parse_status, "raw_only")
                self.assertIsNone(result.target_table)
                self.assertNotIn(family, LIST_FAMILIES | REGISTRY_FAMILIES)

    def test_every_catalogued_family_is_named_in_three_languages(self):
        for family in (*REGISTRY_FAMILIES, *RAW_ONLY_FAMILIES):
            with self.subTest(family=family):
                self.assertIn(family, FAMILY_NAMES)


class StructuredTitleTest(unittest.TestCase):
    def test_deregistration_titles(self):
        prefix = "Ցանկ՝ hարկային մարմնի կողմից հաշվառումից հանման ենթակա՝ "
        cash = structured_text_translation(prefix + "ՀՀ հարկային օրենսգրքի 380.1-ին և 381-րդ հոդվածների պահանջները չբավարարող հսկիչ դրամարկղային մեքենաների")
        self.assertTrue(cash["en"].startswith("List of cash registers subject to deregistration"))
        bank = structured_text_translation(prefix + "հարկային մարմնում հաշվառված, սակայն ՀՀ կենտրոնական բանկի կողմից պետական գրանցում (հաշվառում) չունեցող հարկ վճարողների")
        self.assertIn("Central Bank", bank["en"])
        self.assertIn("Центральном банке", bank["ru"])

    def test_diplomatic_titles(self):
        en, ru = diplomatic_title("01.01.2022թ. դրությամբ ՀՀ-ում հավատարմագրված դիվանագիտական ներկայացուցչությունների ցանկ", 2022)
        self.assertTrue(en.endswith("as of 01.01.2022"))
        self.assertTrue(ru.endswith("по состоянию на 01.01.2022"))
        en, ru = diplomatic_title("Փոփոխություն-4՝ 2024թ. ընթացքում ՀՀ-ում հավատարմագրված դիվանագիտական ներկայացուցչությունների ցանկի", 2024)
        self.assertTrue(en.startswith("Amendment 4 to the 2024 list of diplomatic missions"))
        self.assertTrue(ru.startswith("Изменение 4 в список"))
        self.assertEqual(diplomatic_title("Այլ փաստաթուղթ", 2024), (None, None))


if __name__ == "__main__":
    unittest.main()
