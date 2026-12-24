"""Browser adapter around the same contract validation and Python services as the API."""
import json
import math
import os
from pathlib import Path
from zipfile import BadZipFile, ZipFile

os.environ.update(TOOL_BOND_PROJECT_ROOT="/", ALLOW_RUN_PERSISTENCE="false", PERSISTENCE_BACKEND="memory")

from app.core.orchestrators import normalize_excel_with_client_adapter, run_valuation_with_client_adapter
from app.excel_import_service import ExcelImportOptions


def invalid(message):
    return {"status": "failed", "errors": [{"code": "INVALID_WORKBOOK", "message": message}]}, 400


def normalize(data):
    names = data["names"]
    if not 1 <= len(names) <= 3:
        return invalid("Choose one to three workbooks.")
    budget, rate = data["budget"], data["rate"]
    if not (math.isfinite(budget) and budget > 0 and math.isfinite(rate) and rate >= 0):
        return invalid("Enter a positive budget and a non-negative rate.")
    files = []
    expanded = 0
    for index, name in enumerate(names):
        path = Path(f"/tmp/book-{index}")
        if not name.lower().endswith((".xlsx", ".xlsm")) or path.stat().st_size > 5_000_000:
            return invalid("Choose .xlsx or .xlsm files of up to 5 MB each.")
        try:
            with ZipFile(path) as book:
                expanded += sum(item.file_size for item in book.infolist())
                if expanded > 48_000_000:
                    return invalid("These workbooks expand to more than 48 MB. Try smaller files.")
        except BadZipFile:
            return invalid(f"Could not open {name}. Choose a valid Excel workbook.")
        files.append((name, path.read_bytes()))
    options = ExcelImportOptions(None, budget, None, True, False, 6, rate)
    return normalize_excel_with_client_adapter(files, options)


def execute(operation, raw):
    data = json.loads(raw)
    if operation == "value":
        result, status = run_valuation_with_client_adapter(data)
    elif operation == "excel":
        result, status = normalize(data)
    else:
        raise ValueError("Unsupported operation")
    return json.dumps({"json": result, "status": status}, allow_nan=False)
