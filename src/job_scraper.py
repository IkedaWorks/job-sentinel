"""
Coletor Ativo de Vagas (APIs Abertas + RSS Indexado).

Busca oportunidades recentes alinhadas ao `CandidateProfile` ativo
e normaliza os resultados para o contrato Opportunity (src/models.py).
"""

import hashlib
import re
import urllib.parse
import xml.etree.ElementTree as ET
import requests

from src.models import Opportunity
from src.profile import CandidateProfile, DEFAULT_PROFILE

REQUEST_TIMEOUT_SECONDS = 15
ARBEITNOW_API_URL = "https://www.arbeitnow.com/api/job-board-api"
GOOGLE_NEWS_RSS_BASE = "https://news.google.com/rss/search"
SENIORITY_EXCLUDE_TERMS = ("senior", "sr.", "staff", "principal", "lead", "manager", "director")


def _build_hash(unique_key: str) -> str:
    return hashlib.sha256(unique_key.encode("utf-8", errors="ignore")).hexdigest()


def _strip_html(raw_html: str) -> str:
    clean = re.sub(r"<[^>]+>", " ", raw_html)
    return re.sub(r"\s+", " ", clean).strip()


def _matches_profile_tags(title: str, tags: list[str], profile: CandidateProfile) -> bool:
    haystack = f"{title} {' '.join(tags)}".lower()
    if any(term in haystack for term in SENIORITY_EXCLUDE_TERMS):
        return False
    return any(tag.lower() in haystack for tag in profile.remote_tags)


def fetch_remote_tech_jobs(
    profile: CandidateProfile = DEFAULT_PROFILE,
    limit: int = 10,
) -> list[Opportunity]:
    """Consulta a API pública do Arbeitnow filtrando pelas tags do perfil ativo."""
    results: list[Opportunity] = []
    try:
        resp = requests.get(ARBEITNOW_API_URL, timeout=REQUEST_TIMEOUT_SECONDS)
        resp.raise_for_status()
        jobs = resp.json().get("data", [])

        for job in jobs:
            title = job.get("title", "")
            tags = job.get("tags", [])
            if not _matches_profile_tags(title, tags, profile):
                continue

            job_url = job.get("url", "")
            company = job.get("company_name", "Empresa Tech")
            description = _strip_html(job.get("description", ""))[:600]

            results.append({
                "hash": _build_hash(f"arbeitnow-{job_url}"),
                "sender": f"Arbeitnow | {company}",
                "subject": f"{title} ({company})",
                "body": f"{description} | Link: {job_url}",
                "url": job_url,
            })

            if len(results) >= limit:
                break
    except requests.RequestException as exc:
        print(f"   ⚠️ Falha ao consultar Arbeitnow API: {exc}")

    return results


def fetch_rss_job_alerts(
    profile: CandidateProfile = DEFAULT_PROFILE,
    per_query: int = 5,
) -> list[Opportunity]:
    """Busca vagas indexadas nas últimas 24h via RSS (Gupy, LinkedIn, Indeed)."""
    results: list[Opportunity] = []
    for query in profile.search_queries:
        encoded = urllib.parse.quote(
            f'({query}) (site:gupy.io OR site:linkedin.com/jobs OR site:indeed.com) when:1d'
        )
        rss_url = f"{GOOGLE_NEWS_RSS_BASE}?q={encoded}&hl=pt-BR&gl=BR&ceid=BR:pt-419"

        try:
            resp = requests.get(rss_url, timeout=REQUEST_TIMEOUT_SECONDS)
            resp.raise_for_status()
            root = ET.fromstring(resp.text)

            for item in root.findall(".//item")[:per_query]:
                title = item.findtext("title", default="")
                link = item.findtext("link", default="")
                pub_date = item.findtext("pubDate", default="")

                results.append({
                    "hash": _build_hash(f"rss-{title}-{link}"),
                    "sender": "Busca Ativa (Web/ATS)",
                    "subject": title,
                    "body": f"Publicada em: {pub_date} | Link direto: {link}",
                    "url": link,
                })
        except (requests.RequestException, ET.ParseError) as exc:
            print(f"   ⚠️ Falha na busca RSS para '{query}': {exc}")

    return results


def fetch_active_opportunities(
    profile: CandidateProfile = DEFAULT_PROFILE,
) -> list[Opportunity]:
    """Agrega todas as fontes ativas de vagas de acordo com o perfil."""
    opportunities: list[Opportunity] = []
    opportunities.extend(fetch_rss_job_alerts(profile))
    opportunities.extend(fetch_remote_tech_jobs(profile, limit=10))
    return opportunities