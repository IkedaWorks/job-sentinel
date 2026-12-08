"""
Orquestrador Principal do Job Sentinel.

Conecta os módulos de coleta (e-mail e busca ativa), filtragem baseada em perfil
e notificação via Telegram.
"""

import time

from src.classifier import evaluate_opportunity, passes_local_filter
from src.config import REQUEST_DELAY_SECONDS, validate_environment
from src.email_client import fetch_recent_emails
from src.job_scraper import fetch_active_opportunities
from src.models import Opportunity
from src.notifier import send_telegram_alert
from src.profile import DEFAULT_PROFILE
from src.storage import load_processed_hashes, save_processed_hash


def run_sentinel() -> None:
    validate_environment()
    print("Conectando ao Gmail via IMAP...")

    emails: list[Opportunity] = []
    try:
        emails = fetch_recent_emails()
    except Exception as exc:
        print(f"⚠️ Falha temporária ao acessar Gmail IMAP: {exc}")

    print("Buscando vagas ativas na web...")
    active_jobs = fetch_active_opportunities(DEFAULT_PROFILE)

    opportunities = emails + active_jobs
    if not opportunities:
        print("Nenhuma oportunidade nova encontrada.")
        return

    processed_hashes = set(load_processed_hashes())
    ai_calls = 0

    for item in opportunities:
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
                url=item["url"],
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