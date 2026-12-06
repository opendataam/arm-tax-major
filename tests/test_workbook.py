import tempfile
import unittest
import zipfile
from pathlib import Path

from arm_tax_major.parsers import parse_sheet
from arm_tax_major.workbook import Workbook, is_date_format, range_bounds, range_ref

MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
MEMBERS = {
    "[Content_Types].xml": "<Types xmlns='http://schemas.openxmlformats.org/package/2006/content-types'/>",
    "xl/workbook.xml": f"<workbook xmlns='{MAIN}' xmlns:r='http://schemas.openxmlformats.org/officeDocument/2006/relationships'>"
                       "<sheets><sheet name='Shown' sheetId='1' r:id='rId1'/><sheet name='Hidden' sheetId='2' state='hidden' r:id='rId2'/></sheets></workbook>",
    "xl/_rels/workbook.xml.rels": "<Relationships xmlns='http://schemas.openxmlformats.org/package/2006/relationships'>"
                                  "<Relationship Id='rId1' Target='worksheets/sheet1.xml'/><Relationship Id='rId2' Target='worksheets/sheet2.xml'/></Relationships>",
    "xl/sharedStrings.xml": f"<sst xmlns='{MAIN}'><si><t>Title</t></si></sst>",
    "xl/styles.xml": f"<styleSheet xmlns='{MAIN}'><numFmts><numFmt numFmtId='164' formatCode='dd/mm/yyyy'/></numFmts>"
                     "<cellXfs><xf numFmtId='0'/><xf numFmtId='164'/><xf numFmtId='4'/><xf numFmtId='14'/></cellXfs></styleSheet>",
    "xl/worksheets/sheet1.xml": f"<worksheet xmlns='{MAIN}'><sheetData>"
                                "<row r='1'><c r='A1' t='s'><v>0</v></c></row>"
                                "<row r='2'><c r='A2' s='1'><v>43215</v></c><c r='B2' s='2'><v>1234.5</v></c><c r='C2' s='3'><v>45000</v></c>"
                                "<c r='D2'><v>7</v></c><c r='E2' t='b'><v>1</v></c><c r='F2' t='e'><v>#N/A</v></c>"
                                "<c r='G2' t='str'><f>A1&amp;\"x\"</f><v>Titlex</v></c><c r='H2'><f>D2*2</f></c></row>"
                                "</sheetData><mergeCells count='2'><mergeCell ref='A1:C1'/><mergeCell ref='E5:F6'/></mergeCells></worksheet>",
    "xl/worksheets/sheet2.xml": f"<worksheet xmlns='{MAIN}'><sheetData><row r='1'><c r='A1'><v>1</v></c></row></sheetData></worksheet>",
}


class FormatTest(unittest.TestCase):
    def test_date_formats(self):
        for code in ("dd/mm/yyyy", "mm-dd-yy", "[$-409]d-mmm-yy;@", "h:mm:ss", "[h]:mm"):
            with self.subTest(code=code):
                self.assertTrue(is_date_format(code))

    def test_number_formats(self):
        for code in (None, "General", "@", "0.00", "#,##0.00;[Red](#,##0.00)", '0.0" days"', '_(* #,##0_);_(* \\(#,##0\\);_(* "-"??_);_(@_)'):
            with self.subTest(code=code):
                self.assertFalse(is_date_format(code))

    def test_builtin_date_format_id(self):
        self.assertTrue(is_date_format(None, 14))

    def test_ranges(self):
        self.assertEqual(range_bounds("B2:AA10"), (2, 2, 10, 27))
        self.assertEqual(range_bounds("C3"), (3, 3, 3, 3))
        self.assertEqual(range_ref(2, 2, 10, 27), "B2:AA10")


class WorkbookTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory = tempfile.TemporaryDirectory()
        cls.addClassCleanup(directory.cleanup)
        path = Path(directory.name) / "book.xlsx"
        with zipfile.ZipFile(path, "w") as archive:
            for name, content in MEMBERS.items():
                archive.writestr(name, content)
        with Workbook(path) as workbook:
            cls.sheets = workbook.sheets
            cls.cells = {cell.ref: cell for cell in workbook.iter_cells(workbook.sheets[0])}

    def test_cell_types_use_one_vocabulary(self):
        self.assertEqual({ref: cell.cell_type for ref, cell in self.cells.items()}, {
            "A1": "text", "A2": "date", "B2": "number", "C2": "date", "D2": "number",
            "E2": "boolean", "F2": "error", "G2": "text", "H2": "empty",
        })

    def test_number_formats(self):
        self.assertEqual({ref: cell.number_format for ref, cell in self.cells.items() if cell.number_format},
                         {"A2": "dd/mm/yyyy", "B2": "#,##0.00", "C2": "mm-dd-yy"})

    def test_values_and_formulas(self):
        self.assertEqual(self.cells["A2"].value, 43215.0)
        self.assertEqual((self.cells["G2"].value, self.cells["G2"].formula), ("Titlex", 'A1&"x"'))
        self.assertEqual((self.cells["H2"].value, self.cells["H2"].formula), (None, "D2*2"))

    def test_merged_ranges_and_sheet_state(self):
        self.assertEqual(self.sheets[0]["merged_ranges"], ["A1:C1", "E5:F6"])
        self.assertEqual([sheet["state"] for sheet in self.sheets], ["visible", "hidden"])


class ListAttributeTest(unittest.TestCase):
    """Status and legal-form columns are located by header and stored as attributes, not as notes."""

    def test_extra_columns_become_attributes(self):
        rows = {
            4: {1: "Հ/Հ", 2: "ՀՎՀՀ", 3: "Անվանում", 4: "Վայր", 5: "Ընդամենը", 13: "Կարգավիճակ", 14: "Կազմակերպաիրավական տեսակ"},
            8: {1: 1.0, 2: "09400818", 3: "«ՕՐԻՆԱԿ»", 4: "ՔԱՋԱՐԱՆ", 5: 100.5, 13: "Գործող", 14: "Հիմնադրամ"},
            9: {1: 2.0, 2: "01850138", 3: "«ԵՐԿՐՈՐԴ»", 4: "ԵՐԵՎԱՆ", 5: 90.0},
        }
        file = {"family": "major_taxpayers", "file_id": "test", "reference_year": 2018, "reference_month": 9}
        result = parse_sheet(file, {"name": "Sheet1", "index": 1}, rows)
        self.assertEqual([(entry.get("taxpayer_status_hy"), entry.get("legal_form_hy")) for entry in result.entries],
                         [("Գործող", "Հիմնադրամ"), (None, None)])
        notes = {note["note_hy"] for note in result.notes}
        self.assertNotIn("Գործող", notes)
        self.assertNotIn("Հիմնադրամ", notes)
        self.assertIn("Կարգավիճակ", notes)


if __name__ == "__main__":
    unittest.main()
