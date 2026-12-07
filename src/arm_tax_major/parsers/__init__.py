from .common import LIST_FAMILIES, REGISTRY_FAMILIES, ParseResult
from .inspections import parse_electronic_reporting_sheet, parse_inspection_sheet
from .lists import parse_list_sheet
from .mining import parse_mining_export_sheet, parse_mining_payment_sheet
from .registries import parse_registry_sheet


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
    if family in LIST_FAMILIES:
        return parse_list_sheet(file, sheet, rows)
    if family in REGISTRY_FAMILIES:
        return parse_registry_sheet(file, sheet, rows)
    # No domain parser yet: the sheet stays available in raw_cell and is reported by the unparsed_sheets check.
    return ParseResult(sheet_type="unparsed", target_table=None, parse_status="raw_only")
