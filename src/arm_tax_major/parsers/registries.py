from ..utils import clean_text
from .common import ParseResult, as_int, clean_code, clean_tin, collect_notes, entry_id, excel_date, is_number

# Registry lists print the same facts in a different column order in every workbook,
# so a column is identified by its header text and never by its position.
HEADERS = {
    "Հ/Հ": "sequence_no",
    "ՀՀ": "sequence_no",
    "ՀՎՀՀ": "taxpayer_tin",
    "Հարկ վճարող": "taxpayer_name_hy",
    "Անվանում": "taxpayer_name_hy",
    "Կազմակերպության անվանումը կամ անհատ ձեռնարկատիրոջ անունը, ազգանունը": "taxpayer_name_hy",
    "Կազմակերպաիրավական տեսակ": "legal_form_hy",
    "Գրանցման (հաշվառման) ամսաթիվ": "registration_date",
    "Գրանցման (հաշվառման) համար": "registration_number",
    "Պետական գրանցման (հաշվառման) համարը": "registration_number",
    "Գտնվելու կամ բնակության վայրը": "address_hy",
    "ՀԴՄ-ի գրանցման համար": "cash_register_registration_no",
    "ՀԴՄ-ի գործարանային համար": "cash_register_serial_no",
    "ՀԴՄ մոդել": "cash_register_model",
    "Միկրոձեռնարկատիրության սուբյեկտ համարվելու սկիզբ": "period_start",
    "Միկրոձեռնարկատիրության սկիզբ": "period_start",
    "Միկրոձեռնարկատիրության սուբյեկտ համարվելու ավարտ": "period_end",
    "Միկրոձեռնարկատիրության ավարտ": "period_end",
}
# Captions that span other header cells and name no column of their own.
GROUP_HEADERS = {"Հարկման համակարգի վերաբերյալ` հարկման ռեժիմներում առկա տեղեկատվություն"}
TIN_HEADER = "ՀՎՀՀ"
PERIOD_FIELDS = ("period_start", "period_end")


def header_columns(file: dict, sheet: dict, rows) -> tuple[int, dict[int, str]]:
    """Return the last header row and the field of every column."""
    where = f"{file['file_id']} / {sheet['name']}"
    header_row = next((row_num for row_num, values in sorted(rows.items())
                       if any(isinstance(value, str) and clean_text(value) == TIN_HEADER for value in values.values())), None)
    if header_row is None:
        raise ValueError(f"No header row with {TIN_HEADER} in {where}")
    tin_col = next(col for col, value in rows[header_row].items() if isinstance(value, str) and clean_text(value) == TIN_HEADER)
    header_rows = [header_row]
    # A second header row refines a group caption; a data row always has a value in the TIN column.
    if rows.get(header_row + 1) and tin_col not in rows[header_row + 1]:
        header_rows.append(header_row + 1)
    columns = {}
    for row_num in header_rows:
        for col, value in rows[row_num].items():
            label = clean_text(value)
            if label is None or label in GROUP_HEADERS:
                continue
            if label not in HEADERS:
                raise ValueError(f"Unknown registry column {label!r} in {where}")
            columns[col] = HEADERS[label]
    if "taxpayer_name_hy" not in columns.values():
        raise ValueError(f"No taxpayer name column in {where}")
    return header_rows[-1], columns


def parse_registry_sheet(file: dict, sheet: dict, rows) -> ParseResult:
    result = ParseResult(sheet_type="registry_list", target_table="registry_entry")
    where = f"{file['file_id']} / {sheet['name']}"
    last_header_row, columns = header_columns(file, sheet, rows)
    tin_col = next(col for col, field in columns.items() if field == "taxpayer_tin")
    excluded = set()
    for row_num, values in sorted(rows.items()):
        if row_num <= last_header_row or tin_col not in values:
            continue
        tin = clean_tin(values[tin_col])
        if not tin:
            raise ValueError(f"Unreadable TIN {values[tin_col]!r} in {where}, row {row_num}")
        record = {
            "entry_id": entry_id(file["file_id"], sheet["index"], row_num),
            "file_id": file["file_id"],
            "sheet_index": sheet["index"],
            "row_num": row_num,
            "family": file["family"],
            "reference_year": file.get("reference_year"),
            "taxpayer_tin": tin,
        }
        for col, field in columns.items():
            value = values.get(col)
            if value is None:
                continue
            excluded.add((row_num, col))
            if is_number(value):
                result.consumed_numeric.add((row_num, col))
            if field == "taxpayer_tin":
                continue
            if field == "sequence_no":
                record[field] = as_int(value)
            elif field in PERIOD_FIELDS:
                record[field] = excel_date(value)
                if record[field] is None:
                    raise ValueError(f"Unreadable date {value!r} in {where}, row {row_num}")
            elif field == "registration_date":
                record["registration_date_raw"] = clean_code(value)
                record["registration_date"] = excel_date(value)
            else:
                # A name or a number that Excel stored as a number ("745") is kept as its printed text.
                record[field] = clean_code(value)
        result.registry_entries.append(record)
    if not result.registry_entries:
        raise ValueError(f"No registry rows detected in {where}")
    collect_notes(result, file["file_id"], sheet["index"], rows, excluded)
    return result
