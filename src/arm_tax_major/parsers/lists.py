from ..utils import clean_text
from .common import (
    MAJOR_METRICS,
    ParseResult,
    as_int,
    clean_tin,
    collect_notes,
    consume,
    consume_column_numbers,
    entry_id,
    is_number,
    location,
)

# Extra descriptive columns that only some workbooks publish, located by their header text.
ATTRIBUTE_HEADERS = {"Կարգավիճակ": "taxpayer_status_hy", "Կազմակերպաիրավական տեսակ": "legal_form_hy"}


def parse_list_sheet(file: dict, sheet: dict, rows) -> ParseResult:
    family = file["family"]
    result = ParseResult(sheet_type="major_taxpayer_list" if family == "major_taxpayers" else "taxpayer_list",
                         target_table="list_entry,major_payment" if family == "major_taxpayers" else "list_entry")
    register = family == "taxpayer_register"
    name_col, tin_col = (2, 3) if register else (3, 2)
    location_col = None if register else 4
    excluded = set()
    data_rows = []
    attribute_cols = {
        col: ATTRIBUTE_HEADERS[label]
        for values in rows.values() for col, value in values.items()
        if isinstance(value, str) and (label := clean_text(value)) in ATTRIBUTE_HEADERS
    }
    for row_num, values in sorted(rows.items()):
        tin = clean_tin(values.get(tin_col))
        rank_no = as_int(values.get(1))
        name = clean_text(values.get(name_col))
        if not tin or rank_no is None or not name or not isinstance(values.get(name_col), str):
            continue
        identifier = entry_id(file["file_id"], sheet["index"], row_num)
        record = {
            "entry_id": identifier,
            "file_id": file["file_id"],
            "sheet_index": sheet["index"],
            "row_num": row_num,
            "family": family,
            "reference_year": file.get("reference_year"),
            "reference_month": file.get("reference_month"),
            "rank_no": rank_no,
            "taxpayer_tin": tin,
            "taxpayer_name_hy": name,
            "location_id": location(result, values.get(location_col)) if location_col else None,
            "tax_office_hy": clean_text(values.get(4)) if register else None,
        }
        for col, key in attribute_cols.items():
            if isinstance(values.get(col), str):
                record[key] = clean_text(values[col])
                excluded.add((row_num, col))
        result.entries.append(record)
        data_rows.append(row_num)
        consume(result, rows, row_num, 1)
        consume(result, rows, row_num, tin_col)
        for col in {name_col, tin_col, location_col, 4 if register else None}:
            if col:
                excluded.add((row_num, col))
        if family == "major_taxpayers":
            for col_num, (metric_code, *_) in MAJOR_METRICS.items():
                value = values.get(col_num)
                if not is_number(value):
                    continue
                result.major_payments.append({
                    "entry_id": identifier,
                    "metric_code": metric_code,
                    "col_num": col_num,
                    "value": float(value),
                    "unit_code": "thousand_amd",
                })
                result.consumed_numeric.add((row_num, col_num))
    if not result.entries:
        raise ValueError(f"No taxpayer rows detected in {file['file_id']} / {sheet['name']}")
    consume_column_numbers(result, rows)
    collect_notes(result, file["file_id"], sheet["index"], rows, excluded)
    return result
