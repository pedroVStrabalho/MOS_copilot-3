import os
import shutil
import streamlit as st
from dotenv import load_dotenv

from parser import parse_document
from excel_writer import append_record, record_exists
from automation import download_boleto_from_site

load_dotenv()

st.set_page_config(page_title="MOS Tributos Copilot v3", layout="wide")

UPLOAD_DIR = os.getenv("DEFAULT_UPLOAD_DIR", "uploads")
DOWNLOAD_DIR = os.getenv("DEFAULT_DOWNLOAD_DIR", "downloads")
EXCEL_OUTPUT = os.getenv("EXCEL_OUTPUT", "data/lancamentos.xlsx")

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(DOWNLOAD_DIR, exist_ok=True)
os.makedirs(os.path.dirname(EXCEL_OUTPUT), exist_ok=True)

if "messages" not in st.session_state:
    st.session_state.messages = []

st.title("MOS Tributos Copilot v3")
st.caption("Upload, automação simples de boletos, OCR e lançamento no Excel.")

col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("1) Upload de arquivos")
    uploaded_files = st.file_uploader(
        "Envie PDFs e imagens",
        type=["pdf", "png", "jpg", "jpeg", "bmp", "tiff", "webp"],
        accept_multiple_files=True
    )

    saved_paths = []

    if uploaded_files:
        for file in uploaded_files:
            save_path = os.path.join(UPLOAD_DIR, file.name)
            with open(save_path, "wb") as f:
                f.write(file.getbuffer())
            saved_paths.append(save_path)

        st.success(f"{len(saved_paths)} arquivo(s) salvo(s) em {UPLOAD_DIR}")

    if st.button("Processar uploads e lançar no Excel", use_container_width=True):
        files_to_process = []
        for name in os.listdir(UPLOAD_DIR):
            full = os.path.join(UPLOAD_DIR, name)
            if os.path.isfile(full):
                files_to_process.append(full)

        if not files_to_process:
            st.warning("Nenhum arquivo encontrado em uploads/.")
        else:
            results = []
            for path in files_to_process:
                try:
                    record = parse_document(path)
                    duplicate = record_exists(EXCEL_OUTPUT, record)
                    if not duplicate:
                        append_record(EXCEL_OUTPUT, record)
                    record["duplicado"] = duplicate
                    results.append(record)
                except Exception as e:
                    results.append({
                        "arquivo_origem": os.path.basename(path),
                        "tipo_documento": "ERRO",
                        "competencia": "",
                        "vencimento": "",
                        "valor": "",
                        "cnpj_encontrado": "",
                        "descricao": str(e),
                        "texto_extraido": "",
                        "duplicado": False
                    })

            st.success("Processamento concluído.")
            st.dataframe(results, use_container_width=True)

with col2:
    st.subheader("2) Excel de saída")
    st.write(EXCEL_OUTPUT)

    if os.path.exists(EXCEL_OUTPUT):
        with open(EXCEL_OUTPUT, "rb") as f:
            st.download_button(
                "Baixar Excel atual",
                data=f,
                file_name=os.path.basename(EXCEL_OUTPUT),
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True
            )

st.divider()
st.subheader("3) Chat básico de comandos")

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

prompt = st.chat_input("Ex.: Pegue o boleto do site MOS e coloque na pasta")

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})

    lower = prompt.lower()

    with st.chat_message("user"):
        st.write(prompt)

    if "pegue" in lower and "boleto" in lower and "site" in lower:
        result = download_boleto_from_site(prompt, DOWNLOAD_DIR)

        if result["ok"]:
            downloaded_path = result["file_path"]
            upload_target = os.path.join(UPLOAD_DIR, os.path.basename(downloaded_path))
            shutil.copy2(downloaded_path, upload_target)

            try:
                record = parse_document(upload_target)
                duplicate = record_exists(EXCEL_OUTPUT, record)
                if not duplicate:
                    append_record(EXCEL_OUTPUT, record)

                answer = (
                    f"Boleto baixado e colocado na pasta.\n\n"
                    f"Arquivo: {os.path.basename(upload_target)}\n"
                    f"Tipo: {record.get('tipo_documento')}\n"
                    f"Vencimento: {record.get('vencimento')}\n"
                    f"Valor: {record.get('valor')}\n"
                    f"{'Já existia no Excel.' if duplicate else 'Lançado no Excel com sucesso.'}"
                )
            except Exception as e:
                answer = f"Boleto baixado, mas houve erro ao processar OCR/Excel: {e}"
        else:
            answer = result["message"]
    else:
        answer = (
            "Comando entendido parcialmente. Hoje eu respondo melhor a pedidos como:\n"
            "- Pegue o boleto do site MOS e coloque na pasta\n"
            "- Baixe o boleto do portal MOS\n"
            "- Processar uploads"
        )

    st.session_state.messages.append({"role": "assistant", "content": answer})

    with st.chat_message("assistant"):
        st.write(answer)