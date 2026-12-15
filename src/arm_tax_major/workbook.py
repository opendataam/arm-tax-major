import re
import zipfile
from dataclasses import dataclass
from pathlib import Path

import xlrd
from lxml import etree

NS = {
    "m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "pr": "http://schemas.openxmlformats.org/package/2006/relationships",
}
MAIN = f"{{{NS['m']}}}"
CELL_REF = re.compile(r"([A-Z]+)(\d+)")
# Number formats Excel defines implicitly; a workbook lists only its custom formats (IDs from 164) in styles.xml.
BUILTIN_FORMATS = {
    1: "0", 2: "0.00", 3: "#,##0", 4: "#,##0.00", 9: "0%", 10: "0.00%", 11: "0.00E+00", 12: "# ?/?", 13: "# ??/??",
    14: "mm-dd-yy", 15: "d-mmm-yy", 16: "d-mmm", 17: "mmm-yy", 18: "h:mm AM/PM", 19: "h:mm:ss AM/PM", 20: "h:mm",
    21: "h:mm:ss", 22: "m/d/yy h:mm", 37: "#,##0 ;(#,##0)", 38: "#,##0 ;[Red](#,##0)", 39: "#,##0.00;(#,##0.00)",
    40: "#,##0.00;[Red](#,##0.00)", 45: "mm:ss", 46: "[h]:mm:ss", 47: "mmss.0", 48: "##0.0E+0", 49: "@",
}
DATE_FORMAT_IDS = {*range(14, 23), *range(27, 37), *range(45, 48), *range(50, 59)}
FORMAT_LITERALS = re.compile(r'"[^"]*"|\\.|\[[^\]]*\]|_.|\*.')
XLS_CELL_TYPES = {xlrd.XL_CELL_TEXT: "text", xlrd.XL_CELL_NUMBER: "number", xlrd.XL_CELL_DATE: "date",
                  xlrd.XL_CELL_BOOLEAN: "boolean", xlrd.XL_CELL_ERROR: "error"}


@dataclass(frozen=True)
class Cell:
    row: int
    col: int
    value: object
    formula: str | None = None
    cell_type: str | None = None  # text, number, date, boolean, error or empty (a formula without a cached value)
    number_format: str | None = None  # Excel format code; None for General

    @property
    def ref(self) -> str:
        return f"{index_to_col(self.col)}{self.row}"


def col_to_index(letters: str) -> int:
    result = 0
    for char in letters:
        result = result * 26 + ord(char) - 64
    return result


def index_to_col(number: int) -> str:
    result = ""
    while number:
        number, remainder = divmod(number - 1, 26)
        result = chr(65 + remainder) + result
    return result


def node_text(node) -> str:
    return "".join(node.itertext())


def is_date_format(code: str | None, format_id: int | None = None) -> bool:
    """Tell whether a number format displays a serial number as a date or time."""
    if format_id in DATE_FORMAT_IDS:
        return True
    if not code or code == "General" or code == "@":
        return False
    return bool(re.search(r"[dmyhs]", FORMAT_LITERALS.sub("", code), re.IGNORECASE))


def range_ref(first_row: int, first_col: int, last_row: int, last_col: int) -> str:
    return f"{index_to_col(first_col)}{first_row}:{index_to_col(last_col)}{last_row}"


def range_bounds(ref: str) -> tuple[int, int, int, int]:
    """Return (first_row, first_col, last_row, last_col) of an A1 range such as "B2:D4"."""
    first, _, last = ref.partition(":")
    start, end = CELL_REF.fullmatch(first), CELL_REF.fullmatch(last or first)
    return int(start.group(2)), col_to_index(start.group(1)), int(end.group(2)), col_to_index(end.group(1))


class Workbook:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.archive = zipfile.ZipFile(self.path)
        self.shared_strings = self._load_shared_strings()
        self.cell_formats = self._load_cell_formats()
        self.sheets = self._load_sheets()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def close(self) -> None:
        self.archive.close()

    def _load_shared_strings(self) -> list[str]:
        try:
            raw = self.archive.read("xl/sharedStrings.xml")
        except KeyError:
            return []
        root = etree.fromstring(raw)
        return [node_text(node) for node in root.findall("m:si", NS)]

    def _load_cell_formats(self) -> list[tuple[str | None, bool]]:
        """Return (format code, is date) for every cell style index used by the s attribute of a cell."""
        try:
            root = etree.fromstring(self.archive.read("xl/styles.xml"))
        except KeyError:
            return []
        custom = {int(node.get("numFmtId")): node.get("formatCode") for node in root.iterfind("m:numFmts/m:numFmt", NS)}
        formats = []
        for node in root.iterfind("m:cellXfs/m:xf", NS):
            format_id = int(node.get("numFmtId") or 0)
            code = custom.get(format_id) or BUILTIN_FORMATS.get(format_id) or (f"numFmtId={format_id}" if format_id else None)
            if code == "General":
                code = None
            formats.append((code, is_date_format(code, None if format_id in custom else format_id)))
        return formats

    def _load_sheets(self) -> list[dict]:
        workbook = etree.fromstring(self.archive.read("xl/workbook.xml"))
        relationships = etree.fromstring(self.archive.read("xl/_rels/workbook.xml.rels"))
        targets = {node.get("Id"): node.get("Target") for node in relationships.findall("pr:Relationship", NS)}
        sheets = []
        for index, node in enumerate(workbook.find("m:sheets", NS).findall("m:sheet", NS), 1):
            relation_id = node.get(f"{{{NS['r']}}}id")
            target = targets[relation_id].lstrip("/")
            if not target.startswith("xl/"):
                target = "xl/" + target
            sheets.append({"name": node.get("name"), "index": index, "state": node.get("state") or "visible", "target": target})
        return sheets

    def iter_cells(self, sheet: dict | str):
        if isinstance(sheet, str):
            sheet = next(item for item in self.sheets if item["name"] == sheet)
        sheet["merged_ranges"] = []  # complete once the generator is exhausted
        with self.archive.open(sheet["target"]) as stream:
            for _, row in etree.iterparse(stream, tag=(MAIN + "row", MAIN + "mergeCell")):
                if row.tag == MAIN + "mergeCell":
                    sheet["merged_ranges"].append(row.get("ref"))
                    continue
                for node in row.iterfind(MAIN + "c"):
                    cell = self._decode_cell(node)
                    if cell is not None:
                        yield cell
                row.clear()
                parent = row.getparent()
                while row.getprevious() is not None:
                    del parent[0]

    def _decode_cell(self, node) -> Cell | None:
        source_type = node.get("t")
        value_node = node.find(MAIN + "v")
        formula_node = node.find(MAIN + "f")
        formula = formula_node.text if formula_node is not None and formula_node.text else None
        style = node.get("s")
        number_format, date_format = self.cell_formats[int(style)] if style and int(style) < len(self.cell_formats) else (None, False)
        if source_type == "s" and value_node is not None:
            value, cell_type = self.shared_strings[int(value_node.text)], "text"
        elif source_type == "inlineStr":
            inline = node.find(MAIN + "is")
            value, cell_type = (node_text(inline) if inline is not None else None), "text"
        elif source_type in ("str", "e", "d"):
            value = value_node.text if value_node is not None else None
            cell_type = {"str": "text", "e": "error", "d": "date"}[source_type]
        elif source_type == "b":
            value, cell_type = (bool(int(value_node.text)) if value_node is not None else None), "boolean"
        else:
            value = float(value_node.text) if value_node is not None and value_node.text not in (None, "") else None
            cell_type = "date" if date_format else "number"
        if value is None and not formula:
            return None
        if value is None:
            cell_type = "empty"
        match = CELL_REF.match(node.get("r"))
        return Cell(int(match.group(2)), col_to_index(match.group(1)), value, formula, cell_type, number_format)


class LegacyWorkbook:
    def __init__(self, path: str | Path):
        # formatting_info is needed for number formats, merged ranges and sheet visibility.
        self.book = xlrd.open_workbook(str(path), formatting_info=True)
        self.sheets = [
            {"name": sheet.name, "index": index, "state": ("visible", "hidden", "veryHidden")[sheet.visibility], "legacy_sheet": sheet,
             "merged_ranges": [range_ref(row_low + 1, col_low + 1, row_high, col_high)
                               for row_low, row_high, col_low, col_high in sheet.merged_cells]}
            for index, sheet in enumerate(self.book.sheets(), 1)
        ]

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def close(self) -> None:
        self.book.release_resources()

    def iter_cells(self, sheet: dict | str):
        if isinstance(sheet, str):
            sheet = next(item for item in self.sheets if item["name"] == sheet)
        source = sheet["legacy_sheet"]
        for row in range(source.nrows):
            for col in range(source.ncols):
                cell = source.cell(row, col)
                if cell.ctype in (xlrd.XL_CELL_EMPTY, xlrd.XL_CELL_BLANK):
                    continue
                value = cell.value
                if cell.ctype == xlrd.XL_CELL_BOOLEAN:
                    value = bool(value)
                elif cell.ctype == xlrd.XL_CELL_ERROR:
                    value = xlrd.error_text_from_code.get(value, str(value))
                number_format = self.book.format_map[self.book.xf_list[cell.xf_index].format_key].format_str
                yield Cell(row + 1, col + 1, value, cell_type=XLS_CELL_TYPES[cell.ctype],
                           number_format=None if number_format == "General" else number_format)


def open_workbook(path: str | Path):
    path = Path(path)
    return LegacyWorkbook(path) if path.suffix.casefold() == ".xls" else Workbook(path)
