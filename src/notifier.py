"""
Módulo de Notificação via Telegram Bot API.
"""

import requests
from src.config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID

REQUEST_TIMEOUT_SECONDS = 15


def send_telegram_alert(
    empresa: str,
    cargo: str,
    status: str,
    resumo: str,
    url: str = "",
) -> bool:
    """Envia alerta formatado em HTML para o chat configurado no Telegram."""
    link_block = f"\n\n🔗 <b>Link da Vaga:</b> {url}" if url else ""
    text = (
        f"🚨 <b>Nova Oportunidade Detectada!</b>\n\n"
        f"🏢 <b>Empresa:</b> {empresa}\n"
        f"💼 <b>Cargo:</b> {cargo}\n"
        f"📌 <b>Status:</b> {status}\n"
        f"📝 <b>Resumo:</b> {resumo}"
        f"{link_block}"
    )

    api_url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": False,
    }

    try:
        response = requests.post(api_url, json=payload, timeout=REQUEST_TIMEOUT_SECONDS)
        response.raise_for_status()
        return True
    except requests.RequestException as exc:
        print(f"   ⚠️ Falha ao enviar alerta no Telegram: {exc}")
        return False