import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import duckdb

from arm_tax_major import build, karg
from arm_tax_major.utils import write_json


def company_page(lang: str, tin: str = "00000001", nace: str = "A01.1 — Agriculture") -> bytes:
    labels = karg.LANGUAGES[lang]
    names = {"en": "Example LLC", "ru": "Пример ООО", "hy": "Օրինակ ՍՊԸ"}
    return (f"<html><dl><dt>{labels['name']}</dt><dd>{names[lang]}</dd>"
            f"<dt>{labels['tin']}</dt><dd>{tin}</dd>"
            f"<dt>{labels['nace']}</dt><dd>{nace}</dd></dl></html>").encode()


class FakeResponse:
    def __init__(self, lang: str, status_code: int = 200, tin: str = "00000001", nace: str = "A01.1 — Agriculture"):
        self.status_code = status_code
        self.content = company_page(lang, tin, nace)


class FakeSession:
    def __init__(self, responses):
        self.responses = responses
        self.calls = []

    def get(self, url, timeout):
        lang = url.rsplit("lang=", 1)[1]
        self.calls.append((url, timeout))
        responses = self.responses[lang]
        response = responses.pop(0) if len(responses) > 1 else responses[0]
        if isinstance(response, Exception):
            raise response
        return response


class FakeLimiter:
    def __init__(self):
        self.waits = 0
        self.backoffs = []

    def wait(self):
        self.waits += 1

    def backoff(self, seconds):
        self.backoffs.append(seconds)


def record(tin: str = "00000001", status: str = "enriched") -> dict:
    return {
        "taxpayer_tin": tin,
        "fetched_at": "2026-12-15T00:00:00+00:00",
        "status": status,
        "errors": {},
        "name_en": "Example LLC",
        "name_ru": "Пример ООО",
        "nace_code": "A01.1",
        "nace_codes": ["A01.1"],
        "nace_codes_en": ["A01.1"],
        "nace_codes_ru": ["A01.1"],
        "nace_name_en": "Agriculture",
        "nace_name_ru": "Сельское хозяйство",
        "nace_name_hy": "Գյուղատնտեսություն",
        "source_url_en": f"https://karg.am/company/{tin}?lang=en",
        "source_url_ru": f"https://karg.am/company/{tin}?lang=ru",
    }


class ParsingTest(unittest.TestCase):
    def test_parse_company_page(self):
        parsed = karg.parse_company_page(company_page("en"), "en", "00000001")
        self.assertEqual(parsed["name"], "Example LLC")
        self.assertEqual(parsed["nace_codes"], ["A01.1"])
        self.assertEqual(parsed["nace_name"], "Agriculture")

    def test_tin_mismatch_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "TIN mismatch"):
            karg.parse_company_page(company_page("en"), "en", "00000002")

    def test_codes_from_every_language_are_retained(self):
        row = record()
        row["nace_codes_en"] = ["A01.1"]
        row["nace_codes_ru"] = ["A01.1", "C10"]
        self.assertEqual(karg.merged_nace_codes(row), ["A01.1", "C10"])
        upgraded = karg.upgrade_record(row)
        self.assertEqual(upgraded["nace_codes"], ["A01.1", "C10"])


class FetchTest(unittest.TestCase):
    def test_fetch_company_loads_english_and_russian(self):
        session = FakeSession({"en": [FakeResponse("en")], "ru": [FakeResponse("ru")]})
        limiter = FakeLimiter()
        result = karg.fetch_company("00000001", lambda: session, limiter, "2026-12-15T00:00:00+00:00")
        self.assertEqual(result["status"], "enriched")
        self.assertEqual(result["name_en"], "Example LLC")
        self.assertEqual(result["name_ru"], "Пример ООО")
        self.assertEqual(limiter.waits, 2)

    def test_rate_limit_is_retried(self):
        session = FakeSession({"en": [FakeResponse("en", 429), FakeResponse("en")], "ru": [FakeResponse("ru")]})
        limiter = FakeLimiter()
        with patch.object(karg.time, "sleep"):
            result = karg.fetch_company("00000001", lambda: session, limiter, "2026-12-15T00:00:00+00:00")
        self.assertEqual(result["status"], "enriched")
        self.assertEqual(limiter.backoffs, [30])

    def test_failed_language_makes_record_partial(self):
        session = FakeSession({"en": [FakeResponse("en")], "ru": [FakeResponse("ru", 404)]})
        with patch.object(karg.time, "sleep"):
            result = karg.fetch_company("00000001", lambda: session, FakeLimiter(), "2026-12-15T00:00:00+00:00")
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["name_en"], "Example LLC")
        self.assertIn("ru", result["errors"])

    def test_armenian_label_is_fetched_once_per_code(self):
        rows = {"00000001": record(), "00000002": record("00000002")}
        for row in rows.values():
            row.pop("nace_name_hy")
        session = FakeSession({"hy": [FakeResponse("hy", nace="A01.1 — Գյուղատնտեսություն")]})
        with tempfile.TemporaryDirectory() as directory, patch.object(karg, "CATALOG_PATH", Path(directory) / "karg.json"):
            karg.enrich_nace_labels(rows, session, FakeLimiter(), "2026-12-15T00:00:00+00:00")
        self.assertEqual(len(session.calls), 1)
        self.assertEqual({row["nace_name_hy"] for row in rows.values()}, {"Գյուղատնտեսություն"})


class CollectionTest(unittest.TestCase):
    def test_resume_skips_completed_records(self):
        completed = record(status="names_only")
        completed["nace_code"] = None
        completed["nace_codes"] = []
        completed["nace_codes_en"] = []
        completed["nace_codes_ru"] = []
        fetched = []

        def fake_fetch(tin, get_session, limiter, fetched_at):
            fetched.append(tin)
            return record(tin)

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "karg.json"
            write_json(path, [completed])
            with (patch.object(karg, "CATALOG_PATH", path),
                  patch.object(karg, "target_tins", return_value=["00000001", "00000002"]),
                  patch.object(karg, "fetch_company", side_effect=fake_fetch)):
                result = karg.collect(rate=100, workers=1)
        self.assertEqual(fetched, ["00000002"])
        self.assertEqual([row["taxpayer_tin"] for row in result], ["00000001", "00000002"])

    def test_invalid_concurrency_arguments_fail_before_io(self):
        for kwargs in ({"rate": 0}, {"rate": -1}, {"workers": 0}, {"limit": 0}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                karg.collect(**kwargs)


class CatalogDatabaseTest(unittest.TestCase):
    def setUp(self):
        self.connection = duckdb.connect()
        self.addCleanup(self.connection.close)
        self.connection.execute((build.config.SQL_DIR / "schema.sql").read_text(encoding="utf-8"))
        self.connection.execute("""
            INSERT INTO list_entry (entry_id, file_id, sheet_index, row_num, family, taxpayer_tin, taxpayer_name_hy)
            VALUES ('entry', 'file', 0, 1, 'major_taxpayers', '00000001', 'Օրինակ ՍՊԸ')
        """)

    def insert_karg(self, row):
        value = karg.database_record(row)
        columns = list(value)
        placeholders = ", ".join("?" for _ in columns)
        self.connection.execute(f"INSERT INTO karg_company VALUES ({placeholders})", [value[column] for column in columns])

    def test_bootstrap_build_does_not_require_karg_catalogue(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(build.config, "CATALOG_DIR", Path(directory)):
            build.load_enrichment(self.connection)
        self.assertEqual(self.connection.execute("SELECT count(*) FROM karg_company").fetchone(), (0,))
        self.connection.execute((build.config.SQL_DIR / "views.sql").read_text(encoding="utf-8"))
        self.connection.execute((build.config.SQL_DIR / "taxpayers.sql").read_text(encoding="utf-8"))
        self.assertEqual(self.connection.execute("SELECT taxpayer_tin FROM dim_taxpayer").fetchall(), [("00000001",)])

    def test_catalog_and_database_match(self):
        row = record()
        self.insert_karg(row)
        with tempfile.TemporaryDirectory() as directory, patch.object(karg, "CATALOG_PATH", Path(directory) / "karg.json"):
            write_json(karg.CATALOG_PATH, [row])
            self.assertEqual(karg.catalog_issues(self.connection, require_complete=True), [])
            self.connection.execute("UPDATE karg_company SET name_en = 'Changed' WHERE taxpayer_tin = '00000001'")
            self.assertTrue(any("differ" in issue for issue in karg.catalog_issues(self.connection)))

    def test_missing_catalogue_is_allowed_only_for_bootstrap(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(karg, "CATALOG_PATH", Path(directory) / "missing.json"):
            self.assertEqual(karg.catalog_issues(self.connection), [])
            self.assertEqual(karg.catalog_issues(self.connection, require_complete=True), ["Karg catalogue is missing or empty"])

    def test_missing_target_is_an_error(self):
        row = record("00000002")
        self.insert_karg(row)
        with tempfile.TemporaryDirectory() as directory, patch.object(karg, "CATALOG_PATH", Path(directory) / "karg.json"):
            write_json(karg.CATALOG_PATH, [row])
            issues = karg.catalog_issues(self.connection, require_complete=True)
        self.assertIn("Karg catalogue misses 1 major-taxpayer TINs", issues)

    def test_catalogue_json_is_not_modified_by_validation(self):
        row = record()
        self.insert_karg(row)
        with tempfile.TemporaryDirectory() as directory, patch.object(karg, "CATALOG_PATH", Path(directory) / "karg.json"):
            write_json(karg.CATALOG_PATH, [row])
            before = json.loads(karg.CATALOG_PATH.read_text(encoding="utf-8"))
            karg.catalog_issues(self.connection, require_complete=True)
            self.assertEqual(json.loads(karg.CATALOG_PATH.read_text(encoding="utf-8")), before)


if __name__ == "__main__":
    unittest.main()
