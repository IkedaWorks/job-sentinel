"""
Orquestrador Principal do Job Sentinel.

Conecta os módulos de coleta, filtragem baseada em perfil e notificação.
"""

import time
from src.config import validate_environment, REQUEST_DELAY_SECONDS
from src.profile import DEFAULT_PROFILE
from src.email_client import fetch_recent_emails, load_processed_hashes, save_processed_hash
from src.classifier import passes_local_filter, evaluate_opportunity
from src.notifier import send_telegram_alert


def run_sentinel() -> None:
    validate_environment()
    print("Conectando ao Gmail via IMAP...")

    try:
        emails = fetch_recent_emails()
    except Exception as exc:
        print(f"⚠️ Falha temporária ao acessar Gmail IMAP: {exc}")
        return

    if not emails:
        print("Nenhum e-mail novo encontrado.")
        return

    processed_hashes = load_processed_hashes()
    ai_calls = 0

    for item in emails:
        if item["hash"] in processed_hashes:
            continue

        # 1. Triagem local usando seus atributos em src/profile.py
        if not passes_local_filter(item["sender"], item["subject"], item["body"], DEFAULT_PROFILE):
            print(f"🚫 Descartado pelo filtro de perfil (0 tokens): {item['subject']}")
            save_processed_hash(item["hash"])
            processed_hashes.add(item["hash"])
            continue

        if ai_calls > 0:
            time.sleep(REQUEST_DELAY_SECONDS)

        # 2. Análise semântica reutilizável
        print(f"-> Avaliando oportunidade com IA: {item['subject']}")
        analysis = evaluate_opportunity(item["sender"], item["subject"], item["body"], DEFAULT_PROFILE)
        ai_calls += 1

        if analysis is None:
            continue

        # 3. Notificação apenas se passar no crivo técnico
        if analysis.vaga_relevante:
            sent = send_telegram_alert(
                empresa=analysis.empresa,
                cargo=analysis.cargo,
                status=analysis.status,
                resumo=analysis.resumo_acao,
            )
            if sent:
                print(f"✅ Alerta enviado ({analysis.empresa} - {analysis.cargo})!")
        else:
            print(f"⏭️ Rejeitado pela IA (fora do perfil tech): {item['subject']}")

        save_processed_hash(item["hash"])
        processed_hashes.add(item["hash"])

    print(f"Execução finalizada. Chamadas à IA: {ai_calls}.")


if __name__ == "__main__":
    run_sentinel()