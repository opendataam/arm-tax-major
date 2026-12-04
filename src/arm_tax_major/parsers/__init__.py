from .common import ParseResult
from .inspections import parse_electronic_reporting_sheet, parse_inspection_sheet
from .lists import parse_list_sheet
from .mining import parse_mining_export_sheet, parse_mining_payment_sheet


def parse_sheet(file: dict, sheet: dict, rows) -> ParseResult:
    family = file["family"]
    if family == "mining_exports":
        return parse_mining_export_sheet(file, sheet, rows)
    if family == "mining_payments":
        return parse_mining_payment_sheet(file, sheet, rows)
    if family == "inspections":
        return parse_inspection_sheet(file, sheet, rows)
    if family == "electronic_reporting":
        return parse_electronic_reporting_sheet(file, sheet, rows)
    return parse_list_sheet(file, sheet, rows)
