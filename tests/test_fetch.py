import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from arm_tax_major import config
from arm_tax_major.fetch import OLE2_SIGNATURE, download_all, validate_file
from arm_tax_major.utils import read_json, sha256_bytes, write_json


class ValidateFileTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)

    def write(self, name: str, raw: bytes) -> Path:
        path = self.directory / name
        path.write_bytes(raw)
        return path

    def write_zip(self, name: str, members: list[str]) -> Path:
        path = self.directory / name
        with zipfile.ZipFile(path, "w") as archive:
            for member in members:
                archive.writestr(member, "<x/>")
        return path

    def test_pdf(self):
        validate_file(self.write("ok.pdf", b"%PDF-1.7\n1 0 obj\nendobj\n%%EOF\n"), "pdf")

    def test_truncated_pdf(self):
        with self.assertRaisesRegex(ValueError, "truncated"):
            validate_file(self.write("cut.pdf", b"%PDF-1.7\n1 0 obj\n"), "pdf")

    def test_html_error_page_saved_as_pdf(self):
        with self.assertRaisesRegex(ValueError, "PDF header"):
            validate_file(self.write("error.pdf", b"<!DOCTYPE html><html><body>404</body></html>"), "pdf")

    def test_xlsx(self):
        validate_file(self.write_zip("ok.xlsx", ["[Content_Types].xml", "xl/workbook.xml"]), "xlsx")

    def test_zip_that_is_not_a_workbook(self):
        with self.assertRaisesRegex(ValueError, "required XLSX members"):
            validate_file(self.write_zip("docx.xlsx", ["[Content_Types].xml", "word/document.xml"]), "xlsx")

    def test_html_error_page_saved_as_xlsx(self):
        with self.assertRaisesRegex(ValueError, "not a ZIP-based"):
            validate_file(self.write("error.xlsx", b"<html>503</html>"), "xlsx")

    def test_legacy_xls(self):
        validate_file(self.write("ok.xls", OLE2_SIGNATURE + b"\x00" * 504), "xls")
        with self.assertRaisesRegex(ValueError, "OLE2"):
            validate_file(self.write("bad.xls", b"PK\x03\x04" + b"\x00" * 60), "xls")

    def test_empty_csv_and_unknown_extension(self):
        with self.assertRaisesRegex(ValueError, "is empty"):
            validate_file(self.write("empty.csv", b""), "csv")
        with self.assertRaisesRegex(ValueError, "Unsupported"):
            validate_file(self.write("page.html", b"<html/>"), "html")


class FakeClient:
    def __init__(self, content: dict[str, bytes]):
        self.content = content
        self.requested = []

    def get(self, url: str):
        self.requested.append(url)
        return mock.Mock(content=self.content[url])


class RefreshTest(unittest.TestCase):
    """Files are kept by default; --refresh notices new content under an unchanged URL."""

    OLD = b"%PDF-1.7\nold\n%%EOF\n"
    NEW = b"%PDF-1.7\nnew content\n%%EOF\n"

    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.root = Path(holder.name)
        (self.root / "files").mkdir()
        (self.root / "catalog").mkdir()
        self.records = [
            self.record("listed", self.OLD), self.record("replaced", self.OLD), self.record("delisted", self.OLD, is_listed=False),
            {"file_id": "new", "url": "https://example.test/new.pdf", "ext": "pdf", "local_path": "files/new.pdf", "is_listed": True},
        ]
        write_json(self.root / "catalog" / "files.json", self.records)
        for name, value in (("ROOT", self.root), ("CATALOG_DIR", self.root / "catalog"), ("FILES_DIR", self.root / "files")):
            patcher = mock.patch.object(config, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.client = FakeClient({
            "https://example.test/listed.pdf": self.OLD, "https://example.test/replaced.pdf": self.NEW,
            "https://example.test/new.pdf": self.NEW,
        })

    def record(self, name: str, raw: bytes, is_listed: bool = True) -> dict:
        (self.root / "files" / f"{name}.pdf").write_bytes(raw)
        return {"file_id": name, "url": f"https://example.test/{name}.pdf", "ext": "pdf", "local_path": f"files/{name}.pdf",
                "size_bytes": len(raw), "sha256": sha256_bytes(raw), "downloaded_at": "2026-01-01T00:00:00+00:00", "is_listed": is_listed}

    def test_default_run_downloads_only_missing_files(self):
        files = {record["file_id"]: record for record in download_all(self.client)}
        self.assertEqual(self.client.requested, ["https://example.test/new.pdf"])
        self.assertEqual(files["new"]["sha256"], sha256_bytes(self.NEW))
        self.assertEqual((self.root / "files" / "replaced.pdf").read_bytes(), self.OLD)

    def test_refresh_replaces_changed_content_and_leaves_the_rest(self):
        with self.assertLogs("arm_tax_major.fetch", level="WARNING") as logs:
            files = {record["file_id"]: record for record in download_all(self.client, refresh=True)}
        self.assertEqual(len(logs.records), 1)
        self.assertIn("replaced.pdf changed at the source", logs.output[0])
        self.assertNotIn("https://example.test/delisted.pdf", self.client.requested)
        self.assertEqual(len(self.client.requested), 3)
        self.assertEqual((files["listed"]["sha256"], files["listed"]["downloaded_at"]),
                         (sha256_bytes(self.OLD), "2026-01-01T00:00:00+00:00"))
        self.assertEqual((files["replaced"]["sha256"], files["replaced"]["size_bytes"]), (sha256_bytes(self.NEW), len(self.NEW)))
        self.assertEqual((self.root / "files" / "replaced.pdf").read_bytes(), self.NEW)
        self.assertEqual(read_json(self.root / "catalog" / "files.json"), list(files.values()))

    def test_refresh_rejects_a_broken_replacement(self):
        self.client.content["https://example.test/replaced.pdf"] = b"<html>503</html>"
        with self.assertRaisesRegex(ValueError, "PDF header"):
            download_all(self.client, refresh=True)
        self.assertEqual((self.root / "files" / "replaced.pdf").read_bytes(), self.OLD)


if __name__ == "__main__":
    unittest.main()
