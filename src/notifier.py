import html
import requests
from src.config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID


def send_telegram_alert(empresa: str, cargo: str, status: str, resumo: str) -> bool:
    """Envia alerta usando HTML (mais seguro que Markdown contra colchetes)."""
    api_url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"

    text = (
        f"🚨 <b>Atualização de Vaga!</b>\n\n"
        f"🏢 <b>Empresa:</b> {html.escape(empresa)}\n"
        f"💼 <b>Cargo:</b> {html.escape(cargo)}\n"
        f"📌 <b>Status:</b> {html.escape(status)}\n"
        f"📝 <b>Resumo:</b> {html.escape(resumo)}"
    )

    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": text,
        "parse_mode": "HTML",
    }

    try:
        response = requests.post(api_url, json=payload, timeout=15)
        response.raise_for_status()
        return True
    except Exception as exc:
        print(f"   ❌ Erro ao enviar mensagem no Telegram: {exc}")
        return False