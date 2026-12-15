import csv
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from arm_tax_major import translations


def write_csv(path: Path, table: list[list[str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        csv.writer(stream, lineterminator="\n").writerows(table)


class OverrideReviewTest(unittest.TestCase):
    def memory(self, overrides: list[list[str]], labels: list[list[str]] | None = None) -> dict[str, dict]:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        directory = Path(holder.name)
        write_csv(directory / "overrides.csv", overrides)
        write_csv(directory / "labels.csv", [list(translations.FIELDS), *(labels or [])])
        with mock.patch.object(translations, "OVERRIDES_PATH", directory / "overrides.csv"), \
                mock.patch.object(translations, "LABELS_PATH", directory / "labels.csv"):
            return translations.translation_map()

    def test_an_override_is_not_reviewed_by_default(self):
        record = self.memory([["hy", "en", "ru"], ["ԱԱՀ", "VAT", "НДС"]])["ԱԱՀ"]
        self.assertEqual((record["method"], record["reviewed"]), ("manual_override", "false"))

    def test_only_a_marked_override_is_reviewed(self):
        records = self.memory([
            ["hy", "en", "ru", "reviewed"],
            ["ԱԱՀ", "VAT", "НДС", "true"], ["Շահութահարկ", "Profit tax", "Налог на прибыль", "false"],
            ["Ակցիզային հարկ", "Excise tax", "Акцизный налог", ""],
        ])
        self.assertEqual({text: record["reviewed"] for text, record in records.items()},
                         {"ԱԱՀ": "true", "Շահութահարկ": "false", "Ակցիզային հարկ": "false"})

    def test_an_override_replaces_the_generated_translation(self):
        records = self.memory(
            [["hy", "en", "ru", "reviewed"], ["(դրամ)", "AMD", "драм", "false"]],
            [["translation_x", "(դրամ)", "penny", "(драм)", "mymemory_en+mymemory_ru", "false"]],
        )
        self.assertEqual((records["(դրամ)"]["en"], records["(դրամ)"]["method"]), ("AMD", "manual_override"))

    def test_an_overridden_text_keeps_no_competing_translation(self):
        overrides = translations.read_csv(translations.OVERRIDES_PATH)
        shadowed = [text for text, row in translations.read_csv(translations.LABELS_PATH).items()
                    if text in overrides and (row["en"] or row["ru"] or row["method"])]
        self.assertEqual(shadowed, [])

    def test_committed_overrides_state_the_flag_in_every_row(self):
        with translations.OVERRIDES_PATH.open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        self.assertTrue(rows)
        self.assertEqual({row.get("reviewed") for row in rows} - {"true", "false"}, set())


if __name__ == "__main__":
    unittest.main()
