from ..utils import clean_text
from .common import ParseResult, as_int, clean_code, clean_tin, collect_notes, consume, excel_date, is_number


def parse_inspection_sheet(file: dict, sheet: dict, rows) -> ParseResult:
    is_summary = any("Հսկողական աշխատանքի տեսակը" in str(values.get(1, "")) for values in rows.values())
    result = ParseResult(sheet_type="inspection_summary" if is_summary else "inspection_events",
                         target_table="summary_observation" if is_summary else "inspection_event")
    excluded = set()
    if is_summary:
        groups = {
            2: "Բոլոր հարկ վճարողներ", 3: "Բոլոր հարկ վճարողներ", 8: "Բոլոր հարկ վճարողներ",
            4: "ԱԱՀ վճարողներ", 5: "ԱԱՀ վճարողներ",
            6: "Շրջանառության և արտոնագրային հարկ վճարողներ, ընտանեկան ձեռնարկատիրության սուբյեկտներ, ինքնուրույն հարկ վճարողներ",
            7: "Շրջանառության և արտոնագրային հարկ վճարողներ, ընտանեկան ձեռնարկատիրության սուբյեկտներ, ինքնուրույն հարկ վճարողներ",
        }
        for row_num, values in sorted(rows.items()):
            category = clean_text(values.get(1))
            if not category or not any(is_number(values.get(col)) for col in range(2, 9)):
                continue
            for col in range(2, 9):
                value = values.get(col)
                if not is_number(value):
                    continue
                measure = ("Արձանագրված պարտավորության գումարը" if col in (3, 5, 7) else
                           "Խախտում արձանագրած հսկողական միջոցառումների քանակը" if col == 8 else "Քանակը")
                result.summary_observations.append({
                    "file_id": file["file_id"], "sheet_index": sheet["index"], "row_num": row_num, "col_num": col,
                    "family": file["family"], "category_hy": category, "group_hy": groups[col], "measure_hy": measure,
                    "unit_code": "amd" if col in (3, 5, 7) else "count", "value": float(value),
                })
                result.consumed_numeric.add((row_num, col))
            excluded.add((row_num, 1))
    else:
        for row_num, values in sorted(rows.items()):
            rank_no = as_int(values.get(1))
            tin = clean_tin(values.get(2))
            name = clean_text(values.get(3))
            if rank_no is None or not tin or not name:
                continue
            result.inspection_events.append({
                "file_id": file["file_id"], "sheet_index": sheet["index"], "row_num": row_num,
                "reference_year": file["reference_year"], "event_type_hy": sheet["name"], "rank_no": rank_no,
                "taxpayer_tin": tin, "taxpayer_name_hy": name,
                "legal_form_hy": clean_text(values.get(4)),
                "event_date": excel_date(values.get(5)), "event_date_raw": clean_code(values.get(5)),
                "result_amount": float(values[6]) if is_number(values.get(6)) else None,
                "tax_regime_hy": clean_text(values.get(7)),
            })
            for col in (1, 2, 5, 6):
                consume(result, rows, row_num, col)
            for col in (2, 3, 4, 5, 7):
                excluded.add((row_num, col))
    collect_notes(result, file["file_id"], sheet["index"], rows, excluded)
    return result


def parse_electronic_reporting_sheet(file: dict, sheet: dict, rows) -> ParseResult:
    result = ParseResult(sheet_type="electronic_reporting_summary", target_table="summary_observation")
    categories = {4: "Հաշվետվություններ ներկայացնողների քանակ", 7: "Վճարված հարկեր", 10: "Ներկայացված հաշվետվությունների քանակ"}
    for row_num, category in categories.items():
        values = rows.get(row_num, {})
        for col in (1, 2, 3):
            value = values.get(col)
            if not is_number(value):
                continue
            measure = "Ընդամենը" if col == 1 else "Էլեկտրոնային եղանակով" if col == 2 else "Տեսակարար կշիռ"
            unit = "percent" if col == 3 else "million_amd" if row_num == 7 else "count"
            result.summary_observations.append({
                "file_id": file["file_id"], "sheet_index": sheet["index"], "row_num": row_num, "col_num": col,
                "family": file["family"], "category_hy": category, "group_hy": None, "measure_hy": measure,
                "unit_code": unit, "value": float(value),
            })
            result.consumed_numeric.add((row_num, col))
    collect_notes(result, file["file_id"], sheet["index"], rows)
    return result
