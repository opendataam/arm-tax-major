import shutil
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest import mock

from arm_tax_major import catalog, config
from arm_tax_major.utils import read_json, write_json


class FilenameTest(unittest.TestCase):
    def test_upload_suffix_is_the_upload_time(self):
        self.assertEqual(catalog.upload_time("ck_666Nhvl3_2022_66f24f6047d27.xlsx"), "2024-09-24T05:34:24+00:00")
        self.assertEqual(catalog.strip_upload_suffix("ck_666Nhvl3_2022_66f24f6047d27.xlsx"), "ck_666Nhvl3_2022.xlsx")

    def test_filename_without_a_suffix(self):
        self.assertIsNone(catalog.upload_time("report_2022.xlsx"))
        self.assertEqual(catalog.strip_upload_suffix("report_2022.xlsx"), "report_2022.xlsx")


class InferenceTest(unittest.TestCase):
    def test_families_of_attachment_files(self):
        expected = {
            "ck_microent_2025_69ca290f055b2.xlsx": "microenterprise",
            "ck_2017_lutcarvatc_hv_642ea1e682156.xlsx": "liquidated_taxpayers",
            "ck_hhpek_hashv_hanv_hdmner_642d2e29db6c9.xlsx": "cash_register_deregistration",
            "ck_hash_hanm_ent_kb_grchunetsox_657064c894ce3.xlsx": "deregistration",
        }
        for filename, family in expected.items():
            with self.subTest(filename=filename):
                self.assertEqual(catalog.infer_family("", filename), family)

    def test_marker_at_the_end_of_the_stem(self):
        # "_cha" used to match only through the underscore of the upload suffix.
        self.assertEqual(catalog.infer_family("", "ck_hhpektt_2019_cha_642d363c2c97f.xlsx"), "unregistered_employees")

    def test_hex_suffix_is_not_read_as_a_marker_or_a_year(self):
        # The suffix 6420191000abc contains both "1000" and "2019".
        self.assertEqual(catalog.infer_family("", "ck_microent_6420191000abc.xlsx"), "microenterprise")
        self.assertEqual(catalog.infer_period("", "ck_microent_6420191000abc.xlsx", "microenterprise"), (None, None))

    def test_period(self):
        self.assertEqual(catalog.infer_period("", "ck_666Nhvl3_2022_66f24f6047d27.xlsx", "mining_payments"), (2022, 12))
        self.assertEqual(catalog.infer_period("2024թ. հունվար-սեպտեմբեր", "x.xlsx", "major_taxpayers"), (2024, 9))
        self.assertEqual(catalog.infer_period("", "ck_microent_2025_69ca290f055b2.xlsx", "microenterprise"), (2025, None))


class LinkExtractionTest(unittest.TestCase):
    def test_description_links_carry_the_heading_above_them(self):
        description = """
            <p><strong>Տարեկան արդյունքներով` 2023 թվական</strong></p>
            <p><a href="/files/a_2022.xlsx"><strong>First</strong></a></p>
            <p><strong>Ծանուցում</strong></p>
            <p><a href="/files/b_2022.xlsx">Second</a></p>
            <p><strong>2022 թվական</strong></p>
            <p><a href="/files/c_2022.xlsx">Third</a></p>
        """
        self.assertEqual(list(catalog.description_links(description)), [
            (1, "/files/a_2022.xlsx", "First", "Տարեկան արդյունքներով` 2023 թվական"),
            (2, "/files/b_2022.xlsx", "Second", "Տարեկան արդյունքներով` 2023 թվական"),
            (3, "/files/c_2022.xlsx", "Third", "2022 թվական"),
        ])

    def test_attachment_links(self):
        item = {"files": [
            {"file_path_am": "/files/one.pdf", "title_am": " Մեկ ", "file_path_en": None},
            {"file_path_am": None, "title_am": "skipped"},
            {"file_path_am": "/files/two.xlsx", "title_am": None},
        ]}
        links = list(catalog.attachment_links(item, "am"))
        self.assertEqual([(order, href, title) for order, href, title, _ in links],
                         [(1, "/files/one.pdf", "Մեկ"), (3, "/files/two.xlsx", None)])
        self.assertEqual(list(catalog.attachment_links(item, "en")), [])
        self.assertEqual(list(catalog.attachment_links({}, "am")), [])


class OfflineReplayTest(unittest.TestCase):
    """Rebuild the manifests from the committed page snapshots; nothing is written into the repository."""

    @classmethod
    def setUpClass(cls):
        cls.directory = Path(tempfile.mkdtemp())
        cls.addClassCleanup(shutil.rmtree, cls.directory)
        catalog_dir = cls.directory / "catalog"
        shutil.copytree(config.CATALOG_DIR, catalog_dir)
        with mock.patch.object(config, "CATALOG_DIR", catalog_dir), mock.patch.object(config, "RAW_DIR", cls.directory / "raw"):
            catalog.crawl(offline=True)
        cls.files = read_json(catalog_dir / "files.json")
        cls.by_id = {record["file_id"]: record for record in cls.files}
        cls.catalog_dir = catalog_dir

    def test_committed_manifests_are_reproducible(self):
        for name in ("pages.json", "sections.json", "files.json"):
            with self.subTest(name=name):
                self.assertEqual(read_json(self.catalog_dir / name), read_json(config.CATALOG_DIR / name))

    def test_both_link_kinds_are_collected(self):
        kinds = Counter(record["source_kind"] for record in self.files)
        self.assertEqual(set(kinds), {"description_link", "attachment"})
        self.assertGreaterEqual(kinds["description_link"], 101)
        self.assertGreaterEqual(kinds["attachment"], 59)

    def test_attachment_families(self):
        families = Counter(record["family"] for record in self.files if record["source_kind"] == "attachment")
        for family in ("diplomatic_missions", "deregistration", "microenterprise", "cash_register_deregistration", "liquidated_taxpayers"):
            with self.subTest(family=family):
                self.assertGreater(families[family], 0)
        self.assertNotIn("other", {record["family"] for record in self.files})

    def test_every_file_has_an_upload_time(self):
        self.assertEqual([record["file_id"] for record in self.files if not record["uploaded_at"]], [])

    def test_mislinked_mining_workbook_is_flagged(self):
        # SRC links the original 2022 workbook under the 2023 heading; the re-upload sits under 2022.
        original = self.by_id["1359_9d49c39897361acf"]
        reupload = self.by_id["1359_d8a907eeebf7d614"]
        self.assertEqual((original["reference_year"], original["listed_year"]), (2022, 2023))
        self.assertEqual((reupload["reference_year"], reupload["listed_year"]), (2022, 2022))
        self.assertLess(original["uploaded_at"], reupload["uploaded_at"])

    def test_local_paths_exist(self):
        missing = [record["local_path"] for record in self.files if not (config.ROOT / record["local_path"]).exists()]
        self.assertEqual(missing, [], "run `make fetch`")

    def test_every_current_file_is_listed(self):
        self.assertEqual([record["file_id"] for record in self.files if record["is_listed"] is not True or record["delisted_at"]], [])


class DelistedFileTest(unittest.TestCase):
    """A file that SRC stops linking keeps its record while its downloaded copy exists."""

    @classmethod
    def setUpClass(cls):
        cls.directory = Path(tempfile.mkdtemp())
        cls.addClassCleanup(shutil.rmtree, cls.directory)
        catalog_dir = cls.directory / "catalog"
        shutil.copytree(config.CATALOG_DIR, catalog_dir)
        files = read_json(catalog_dir / "files.json")
        kept = {**files[0], "file_id": "0_removed_but_downloaded", "url": "https://www.src.am/removed.xlsx"}
        lost = {**files[0], "file_id": "0_removed_and_missing", "local_path": "data/raw/files/0_missing.xlsx"}
        earlier = {**kept, "file_id": "0_removed_earlier", "is_listed": False, "delisted_at": "2026-01-01T00:00:00+00:00"}
        write_json(catalog_dir / "files.json", [*files, kept, lost, earlier])
        with mock.patch.object(config, "CATALOG_DIR", catalog_dir), mock.patch.object(config, "RAW_DIR", cls.directory / "raw"), \
                mock.patch.object(catalog.log, "warning") as warning:
            catalog.crawl(offline=True)
        cls.warned = [call.args[1] for call in warning.call_args_list]
        cls.by_id = {record["file_id"]: record for record in read_json(catalog_dir / "files.json")}
        cls.checksum = files[0]["sha256"]

    def test_downloaded_file_is_kept_as_delisted(self):
        record = self.by_id["0_removed_but_downloaded"]
        self.assertIs(record["is_listed"], False)
        self.assertTrue(record["delisted_at"])
        self.assertEqual(record["sha256"], self.checksum)

    def test_delisting_is_reported(self):
        self.assertEqual(sorted(self.warned), ["0_removed_but_downloaded", "0_removed_earlier"])

    def test_first_delisting_time_is_preserved(self):
        self.assertEqual(self.by_id["0_removed_earlier"]["delisted_at"], "2026-01-01T00:00:00+00:00")

    def test_record_without_a_local_copy_is_dropped(self):
        self.assertNotIn("0_removed_and_missing", self.by_id)

    def test_listed_files_are_unaffected(self):
        self.assertEqual(sum(record["is_listed"] for record in self.by_id.values()), len(self.by_id) - 2)


if __name__ == "__main__":
    unittest.main()
