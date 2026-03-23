import os
from openpyxl import Workbook, load_workbook


HEADERS = [
    "arquivo_origem",
    "tipo_documento",
    "competencia",
    "vencimento",
    "valor",
    "cnpj_encontrado",
    "descricao",
    "texto_extraido"
]


def ensure_workbook(path: str):
    os.makedirs(os.path.dirname(path), exist_ok=True)

    if not os.path.exists(path):
        wb = Workbook()
        ws = wb.active
        ws.title = "Lancamentos"
        ws.append(HEADERS)
        wb.save(path)


def append_record(path: str, record: dict):
    ensure_workbook(path)
    wb = load_workbook(path)
    ws = wb["Lancamentos"]

    row = [record.get(h, "") for h in HEADERS]
    ws.append(row)
    wb.save(path)


def record_exists(path: str, record: dict) -> bool:
    if not os.path.exists(path):
        return False

    wb = load_workbook(path, read_only=True)
    ws = wb["Lancamentos"]

    target = (
        str(record.get("arquivo_origem", "")).strip(),
        str(record.get("tipo_documento", "")).strip(),
        str(record.get("vencimento", "")).strip(),
        str(record.get("valor", "")).strip()
    )

    for row in ws.iter_rows(min_row=2, values_only=True):
        current = (
            str(row[0] or "").strip(),
            str(row[1] or "").strip(),
            str(row[3] or "").strip(),
            str(row[4] or "").strip()
        )
        if current == target:
            return True

    return False