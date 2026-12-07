import csv
import unittest

from arm_tax_major import config
from arm_tax_major.structured_translation import structured_text_translation as translate

TERMINATION = "Ընդերքօգտագործման իրավունքը դադարեցվել է ՀՀ ՏԿԵ նախարարի 05.03.2024թ. թիվ 77-Ա հրամանով"
ANNULMENT = ("Համաձայն ՀՀ ՏԿԵ նախարարի 2025թ. մարտի 4-ի թիվ 55-Ա հրամանի ընդերքօգտագործման իրավունքը դադարեցնելու մասին "
             "ՀՀ ՏԿԵ նախարարի 2021 թվականի հունվարի 7-ի թիվ 12-Ա հրամանը ՀՀ վճռաբեկ դատարանի 01.02.2025թ. որոշմամբ անվավեր է ճանաչվել։")


class SubsoilNoteTest(unittest.TestCase):
    """Order numbers and dates must come from the note, never from the snapshot the rules were written for."""

    def test_termination_uses_the_order_in_the_text(self):
        result = translate(TERMINATION)
        self.assertIn("Order No. 77-A", result["en"])
        self.assertIn("dated 05.03.2024", result["en"])
        self.assertIn("№ 77-А от 05.03.2024", result["ru"])

    def test_termination_clauses(self):
        result = translate(TERMINATION + ": Հրամանը բողոքարկվում է դատարանում: Գերավճար՝ 1,250 դրամ (02.04.2024թ. դրությամբ)")
        self.assertTrue(result["en"].endswith("; the order is being challenged in court; overpayment: AMD 1,250 (as of 02.04.2024)"))
        self.assertTrue(result["ru"].endswith("; приказ оспаривается в суде; переплата: 1,250 драмов (по состоянию на 02.04.2024)"))
        self.assertTrue(translate(TERMINATION + " 09.03.2024թ.-ից:")["en"].endswith("; effective from 09.03.2024"))
        self.assertTrue(translate(TERMINATION + " Սնանկ (11.10.2022 )")["en"].endswith("; bankrupt (11.10.2022)"))

    def test_unknown_clause_is_not_silently_dropped(self):
        self.assertIsNone(translate(TERMINATION + ": Լրացուցիչ անհայտ նախադասություն"))
        self.assertIsNone(translate("Ընդերքօգտագործման իրավունքը դադարեցվել է"))

    def test_annulment_uses_the_orders_in_the_text(self):
        result = translate(ANNULMENT)
        self.assertEqual(result["en"], "By RA Cassation Court decision of 01.02.2025, Order No. 12-A of 7 January 2021 terminating the subsoil "
                                       "use right was declared invalid in accordance with Order No. 55-A of 4 March 2025.")
        self.assertIn("приказ № 12-А от 07.01.2021", result["ru"])
        self.assertIn("приказом № 55-А от 04.03.2025", result["ru"])

    def test_annulment_without_its_details_is_left_to_other_translators(self):
        self.assertIsNone(translate("Ընդերքօգտագործման իրավունքը անվավեր է ճանաչվել"))


class TitleTest(unittest.TestCase):
    def test_inspection_titles_follow_the_year_and_quarter(self):
        note = translate("ՏԵՂԵԿԱՆՔ 2019թ-ի 3-րդ եռամսյակում իրականացված (ավարտված) թեմատիկ ստուգումների արդյունքների վերաբերյալ")
        self.assertTrue(note["en"].endswith("completed in Q3 2019"))
        listing = translate("ՑԱՆԿ 2021թ-ի 4-րդ եռամսյակում հարկային մարմնի կողմից իրականացված (ավարտված) ՀԴՄ ստուգումների")
        self.assertEqual(listing["en"], "List of cash register inspections completed by the tax authority in Q4 2021")
        self.assertTrue(listing["ru"].endswith("в 4 квартале 2021 года"))

    def test_title_without_a_year_does_not_crash(self):
        self.assertIsNone(translate("ՀՀ ՊԵԿ խոշոր և միջին հարկ վճարողների ցանկ"))
        self.assertIsNone(translate("ԱՌԱՋԻՆ 1000 ԽՈՇՈՐ ՀԱՐԿ ՎՃԱՐՈՂՆԵՐԻ ԵՎ ՆՐԱՆՑ ԿՈՂՄԻՑ"))

    def test_methodology_decision_comes_from_the_text(self):
        result = translate("Տվյալների հաշվարկման մեթոդաբանությունը սահմանված է ՀՀ կառավարության 01.02.2030 թվականի N 15-Ն որոշմամբ (փոփոխված` 03.04.2031թ-ի N 99-Ն)")
        self.assertEqual(result["en"], "Data calculation methodology established by RA Government Decision No. 15-N of 01.02.2030 "
                                       "(as amended by Decision No. 99-N of 03.04.2031)")

    def test_quarter_sheet_names(self):
        self.assertEqual(translate("2025_4Եռ"), {"en": "2025 Q4", "ru": "2025, 4 кв."})
        self.assertEqual(translate("2026_1 Եռ"), {"en": "2026 Q1", "ru": "2026, 1 кв."})


class TranslationMemoryTest(unittest.TestCase):
    def test_structured_rows_are_in_sync_with_the_rules(self):
        with (config.TRANSLATIONS_DIR / "labels.csv").open(encoding="utf-8", newline="") as stream:
            rows = [row for row in csv.DictReader(stream) if row["method"].startswith("structured_note")]
        self.assertGreater(len(rows), 200)
        stale = [row["hy"] for row in rows if translate(row["hy"]) != {"en": row["en"], "ru": row["ru"]}]
        self.assertEqual(stale, [], "run `make translate-local` to refresh data/translations/labels.csv")


if __name__ == "__main__":
    unittest.main()
