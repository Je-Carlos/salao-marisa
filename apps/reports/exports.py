"""CSV and XLSX export for report rows. No formulas, typed numbers, full filtered set."""

import csv
import io
import unicodedata
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal

from django.http import HttpResponse
from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter

FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def _filename(title):
    text = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode()
    return "-".join(text.lower().split()) or "relatorio"


def _text(value):
    if value is None:
        return ""
    text = str(value)
    if text.startswith(FORMULA_PREFIXES):
        return "'" + text
    return text


def _csv_value(kind, value):
    if value is None:
        return ""
    if kind == "int":
        return str(int(value))
    if kind in ("money", "cost"):
        decimals = 2
        return f"{Decimal(value):.{decimals}f}".replace(".", ",")
    if kind == "date" and isinstance(value, (date, datetime)):
        return (
            value.strftime("%d/%m/%Y %H:%M")
            if isinstance(value, datetime)
            else value.strftime("%d/%m/%Y")
        )
    return _text(value)


def _xlsx_value(kind, value):
    if value is None:
        return ""
    if kind == "int":
        return int(value)
    if kind == "money":
        return float(value)
    if kind == "cost":
        return float(Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
    if kind == "date":
        return value.replace(tzinfo=None) if isinstance(value, datetime) else value
    return _text(value)


def export_response(fmt, title, columns, rows):
    if fmt == "csv":
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="{_filename(title)}.csv"'
        response.write("\ufeff")
        writer = csv.writer(response, delimiter=";")
        writer.writerow([label for _, label, _ in columns])
        for row in rows:
            writer.writerow([_csv_value(kind, row.get(key)) for key, _, kind in columns])
        return response
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = title[:31]
    for index, (_, label, _) in enumerate(columns, start=1):
        cell = sheet.cell(row=1, column=index, value=label)
        cell.font = Font(bold=True)
    for line, row in enumerate(rows, start=2):
        for column, (key, _, kind) in enumerate(columns, start=1):
            cell = sheet.cell(row=line, column=column, value=_xlsx_value(kind, row.get(key)))
            if kind == "money":
                cell.number_format = "#,##0.00"
            elif kind == "cost":
                cell.number_format = "#,##0.00"
            elif kind == "date" and row.get(key) is not None:
                cell.number_format = (
                    "DD/MM/YYYY HH:MM" if isinstance(row.get(key), datetime) else "DD/MM/YYYY"
                )
    for column in range(1, len(columns) + 1):
        sheet.column_dimensions[get_column_letter(column)].width = 22
    buffer = io.BytesIO()
    workbook.save(buffer)
    response = HttpResponse(
        buffer.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = f'attachment; filename="{_filename(title)}.xlsx"'
    return response
