import os
import re
import json
import time
from datetime import datetime
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright

load_dotenv()


def load_sites_config(path: str = "sites_config.json") -> dict:
    if not os.path.exists(path):
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def find_site_from_command(command: str, config: dict):
    cmd = command.lower()
    for site_name, site_data in config.items():
        aliases = site_data.get("aliases", [])
        if site_name.lower() in cmd:
            return site_name, site_data
        for alias in aliases:
            if alias.lower() in cmd:
                return site_name, site_data
    return None, None


def sanitize_filename(name: str) -> str:
    return re.sub(r'[^a-zA-Z0-9._-]+', '_', name)


def download_boleto_from_site(command: str, download_dir: str) -> dict:
    config = load_sites_config()
    site_name, site = find_site_from_command(command, config)

    if not site:
        return {"ok": False, "message": "Não encontrei o site no comando. Ajuste o sites_config.json."}

    username = os.getenv(site["username_env"], "")
    password = os.getenv(site["password_env"], "")

    if not username or not password:
        return {"ok": False, "message": f"Credenciais ausentes no .env para {site_name}."}

    selectors = site.get("selectors", {})
    login_url = site.get("login_url")
    post_login_wait_seconds = int(site.get("post_login_wait_seconds", 5))

    os.makedirs(download_dir, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context(accept_downloads=True)
        page = context.new_page()

        try:
            page.goto(login_url, wait_until="domcontentloaded", timeout=60000)

            page.fill(selectors["username"], username)
            page.fill(selectors["password"], password)
            page.click(selectors["login_button"])

            time.sleep(post_login_wait_seconds)

            # Caso o site tenha MFA/CAPTCHA, você resolve manualmente nessa janela.
            # Depois que entrar, o script continua.

            with page.expect_download(timeout=60000) as download_info:
                page.click(selectors["download_button"])

            download = download_info.value
            suggested = download.suggested_filename
            if not suggested.lower().endswith(".pdf"):
                suggested = suggested + ".pdf"

            final_name = sanitize_filename(
                datetime.now().strftime("%Y%m%d_%H%M%S_") + suggested
            )
            final_path = os.path.join(download_dir, final_name)
            download.save_as(final_path)

            browser.close()
            return {"ok": True, "message": "Boleto baixado com sucesso.", "file_path": final_path}

        except Exception as e:
            browser.close()
            return {"ok": False, "message": f"Erro na automação: {e}"}