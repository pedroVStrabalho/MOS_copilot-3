import os
import re
from datetime import datetime
from ocr_utils import extract_text_from_file


def parse_brazilian_money(raw: str):
    if not raw:
        return None
    raw = raw.strip()
    raw = raw.replace(".", "").replace(",", ".")
    try:
        return float(raw)
    except ValueError:
        return None


def detect_document_type(text: str) -> str:
    t = text.lower()

    if "cofins" in t and "darf" in t:
        return "DARF COFINS"
    if "pis" in t and "darf" in t:
        return "DARF PIS"
    if "csll" in t and "darf" in t:
        return "DARF CSLL"
    if "irrf" in t or "1708" in t or "5952" in t:
        return "DARF RETENÇÕES"
    if "tfe" in t:
        return "TFE"
    if "iss" in t:
        return "ISS"
    if "nota fiscal" in t or "nfs-e" in t or "nfse" in t:
        return "NOTA FISCAL"
    if "boleto" in t or "linha digitável" in t or "pagável preferencialmente" in t:
        return "BOLETO"

    return "DOCUMENTO"


def find_due_date(text: str):
    patterns = [
        r"vencimento[:\s]*([0-3]?\d/[0-1]?\d/\d{4})",
        r"data de vencimento[:\s]*([0-3]?\d/[0-1]?\d/\d{4})",
        r"\b([0-3]?\d/[0-1]?\d/\d{4})\b"
    ]

    for pattern in patterns:
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            return m.group(1)
    return ""


def find_value(text: str):
    patterns = [
        r"valor (?:total|documento|cobrado|principal)?[:\s]*r?\$?\s*([\d\.\,]+)",
        r"r\$\s*([\d\.\,]+)"
    ]
    for pattern in patterns:
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            return parse_brazilian_money(m.group(1))
    return None


def find_cnpj(text: str):
    m = re.search(r"\b\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}\b", text)
    return m.group(0) if m else ""


def find_competencia(text: str):
    patterns = [
        r"compet[eê]ncia[:\s]*([0-1]?\d/\d{4})",
        r"pa[:\s]*([0-1]?\d/\d{4})",
        r"per[ií]odo de apura[cç][aã]o[:\s]*([0-3]?\d/[0-1]?\d/\d{4})"
    ]
    for pattern in patterns:
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            return m.group(1)
    return ""


def summarize_description(doc_type: str, text: str, file_name: str) -> str:
    first_lines = [line.strip() for line in text.splitlines() if line.strip()]
    preview = " | ".join(first_lines[:3])[:180]
    return f"{doc_type} - {file_name} - {preview}"


def parse_document(file_path: str) -> dict:
    text = extract_text_from_file(file_path)
    text_clean = re.sub(r"[ \t]+", " ", text)

    doc_type = detect_document_type(text_clean)
    value = find_value(text_clean)
    due_date = find_due_date(text_clean)
    cnpj = find_cnpj(text_clean)
    competencia = find_competencia(text_clean)

    return {
        "arquivo_origem": os.path.basename(file_path),
        "tipo_documento": doc_type,
        "competencia": competencia,
        "vencimento": due_date,
        "valor": value,
        "cnpj_encontrado": cnpj,
        "descricao": summarize_description(doc_type, text_clean, os.path.basename(file_path)),
        "texto_extraido": text_clean[:12000]
    }