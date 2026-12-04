import re

from ..utils import clean_text
from .common import (
    ParseResult,
    clean_code,
    clean_tin,
    collect_notes,
    consume,
    excel_date,
)


def parse_mining_export_sheet(file: dict, sheet: dict, rows) -> ParseResult:
    result = ParseResult(sheet_type="mining_export", target_table="mining_export,mining_export_country")
    header = next((r for r, values in rows.items() if "Արտահանում" in str(values.get(2, "")) and "Հարկ վճարողի" in str(values.get(5, ""))), None)
    if header is None:
        raise ValueError(f"Export header not found in {file['file_id']}")
    excluded = set()
    for row_num, values in sorted(rows.items()):
        if row_num <= header:
            continue
        tin = clean_tin(values.get(5))
        product = clean_text(values.get(2))
        name = clean_text(values.get(4))
        if not tin or not product or not name:
            continue
        countries_raw = clean_text(values.get(9))
        record = {
            "file_id": file["file_id"],
            "sheet_index": sheet["index"],
            "row_num": row_num,
            "reference_year": file["reference_year"],
            "product_hy": product,
            "product_code": clean_code(values.get(3)),
            "taxpayer_tin": tin,
            "taxpayer_name_hy": name,
            "unit_hy": clean_text(values.get(6)),
            "volume": float(values[7]) if isinstance(values.get(7), (int, float)) else None,
            "customs_value": float(values[8]) if isinstance(values.get(8), (int, float)) else None,
            "unit_code": "thousand_amd" if isinstance(values.get(8), (int, float)) else None,
            "countries_raw_hy": countries_raw,
            "notes_hy": clean_text(values.get(12) or values.get(10)),
        }
        result.exports.append(record)
        for col in (1, 3, 5, 7, 8):
            consume(result, rows, row_num, col)
        country_parts = []
        for part in re.split(r"[,;]", countries_raw or ""):
            if clean_text(part) == "Նիդերլանդներ Չինաստան":
                country_parts.extend(("Նիդերլանդներ", "Չինաստան"))
            else:
                country_parts.append(part)
        for seq, country in enumerate((clean_text(part) for part in country_parts), 1):
            if country:
                result.export_countries.append({
                    "file_id": file["file_id"], "sheet_index": sheet["index"], "row_num": row_num,
                    "country_seq": seq, "country_hy": country,
                })
        for col in (2, 4, 5, 6, 9, 10, 12):
            excluded.add((row_num, col))
    if not result.exports:
        raise ValueError(f"No export rows detected in {file['file_id']}")
    collect_notes(result, file["file_id"], sheet["index"], rows, excluded)
    return result


def labeled_value(rows, marker: str):
    for row_num, values in sorted(rows.items()):
        for col_num, value in values.items():
            if marker in str(value):
                for next_col in sorted(col for col in values if col > col_num):
                    candidate = clean_text(values[next_col])
                    if candidate:
                        return candidate, (row_num, next_col)
    return None, None


def meaningful(value) -> bool:
    text = clean_text(value)
    return bool(text and text.casefold() != "x")


def parse_mining_payment_sheet(file: dict, sheet: dict, rows) -> ParseResult:
    result = ParseResult(sheet_type="mining_payments", target_table="mining_report,mining_tax_payment,mining_state_duty")

    def find_header(label):
        return next(((r, c) for r, values in sorted(rows.items()) for c, value in sorted(values.items())
                     if clean_text(value) == label), None)

    tax_header = find_header("Հարկեր և վճարներ")
    duty_header = find_header("Տուրքեր")
    if tax_header is None or duty_header is None:
        raise ValueError(f"Mining report tables not found in {file['file_id']} / {sheet['name']}")
    tax_row, tax_name_col = tax_header
    duty_row, duty_name_col = duty_header
    tax_offset = tax_name_col - 3
    duty_offset = duty_name_col - 3
    name_hy, name_hy_cell = labeled_value(rows, "Հարկ վճարողի անվանումը (հայերեն)")
    name_en, name_en_cell = labeled_value(rows, "Հարկ վճարողի անվանումը (անգլերեն)")
    tin_raw, tin_cell = labeled_value(rows, "Հարկ վճարողի հաշվառման համարը")
    tin = clean_tin(tin_raw)
    if not tin:
        match = re.search(r"(\d{8})", sheet["name"])
        tin = match.group(1) if match else None
    if not tin:
        raise ValueError(f"Mining taxpayer TIN not found in {file['file_id']} / {sheet['name']}")
    result.mining_reports.append({
        "file_id": file["file_id"], "sheet_index": sheet["index"], "reference_year": file["reference_year"],
        "taxpayer_tin": tin, "taxpayer_name_hy": name_hy, "taxpayer_name_en": name_en,
    })
    excluded = {cell for cell in (name_hy_cell, name_en_cell, tin_cell) if cell}
    if tin_cell:
        consume(result, rows, *tin_cell)

    current_code = current_name = None
    for row_num in range(tax_row + 1, duty_row):
        values = rows.get(row_num, {})
        value = lambda col, current=values: current.get(col + tax_offset)
        code = clean_text(value(2))
        name = clean_text(value(3))
        if code and code.casefold() != "x":
            current_code = code
        if name and name.casefold() != "x" and not name.startswith("("):
            current_name = name
        has_numeric = any(isinstance(value(col), (int, float)) for col in range(4, 11))
        has_act = meaningful(value(8))
        if not has_numeric and not has_act:
            continue
        result.mining_tax_payments.append({
            "file_id": file["file_id"], "sheet_index": sheet["index"], "row_num": row_num,
            "tax_code": current_code, "tax_name_hy": current_name,
            "declared_amount": float(value(4)) if isinstance(value(4), (int, float)) else None,
            "declaration_date": excel_date(value(5)), "declaration_date_raw": clean_text(value(5)),
            "assessed_amount": float(value(6)) if isinstance(value(6), (int, float)) else None,
            "inspection_date": excel_date(value(7)), "inspection_date_raw": clean_text(value(7)),
            "inspection_act": clean_text(value(8)) if meaningful(value(8)) else None,
            "paid_amount": float(value(9)) if isinstance(value(9), (int, float)) else None,
            "refunded_amount": float(value(10)) if isinstance(value(10), (int, float)) else None,
            "notes_hy": clean_text(value(11)),
        })
        for col in range(4, 11):
            consume(result, rows, row_num, col + tax_offset)
        for col in (3, 8, 11):
            excluded.add((row_num, col + tax_offset))

    current_code = current_name = None
    for row_num in range(duty_row + 1, max(rows, default=duty_row) + 1):
        values = rows.get(row_num, {})
        value = lambda col, current=values: current.get(col + duty_offset)
        code = clean_text(value(2))
        name = clean_text(value(3))
        if code and code.casefold() != "x":
            current_code = code
        if name and name.casefold() != "x" and not name.startswith("("):
            current_name = name
        has_numeric = any(isinstance(value(col), (int, float)) for col in range(4, 8))
        has_permit = meaningful(value(4))
        if not has_numeric and not has_permit:
            continue
        result.mining_state_duties.append({
            "file_id": file["file_id"], "sheet_index": sheet["index"], "row_num": row_num,
            "duty_code": current_code, "duty_name_hy": current_name,
            "permit_number": clean_code(value(4)) if meaningful(value(4)) else None,
            "duty_rate": float(value(5)) if isinstance(value(5), (int, float)) else None,
            "calculated_amount": float(value(6)) if isinstance(value(6), (int, float)) else None,
            "paid_amount": float(value(7)) if isinstance(value(7), (int, float)) else None,
            "notes_hy": clean_text(value(8)),
        })
        for col in range(4, 8):
            consume(result, rows, row_num, col + duty_offset)
        for col in (3, 4, 8):
            excluded.add((row_num, col + duty_offset))
    collect_notes(result, file["file_id"], sheet["index"], rows, excluded)
    return result
