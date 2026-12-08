"""
Motor de Classificação Semântica (Filtro Local + Fallback Groq/Gemini).

Este módulo é agnóstico à fonte: ele avalia qualquer oportunidade de texto
(seja um e-mail recebido ou uma vaga coletada do Indeed/LinkedIn) com base
no CandidateProfile fornecido.
"""

import requests
from google import genai
from google.genai import types
from pydantic import BaseModel

from src.config import (
    GROQ_API_KEY,
    GROQ_API_URL,
    GROQ_MODELS_URL,
    GROQ_MODELS,
    GEMINI_API_KEY,
    GEMINI_MODELS,
)
from src.profile import CandidateProfile, DEFAULT_PROFILE

NOISE_SUBJECT_TERMS = ["[ikedaworks/job-sentinel]", "run failed:", "workflow run"]

LOCAL_FILTER_CONTENT_CHARS = 400
PROMPT_BLOCKED_KEYWORDS_SAMPLE = 12
GROQ_DISCOVER_TIMEOUT_SECONDS = 10
GROQ_REQUEST_TIMEOUT_SECONDS = 20
GROQ_TEMPERATURE = 0.1
GROQ_DISCOVERED_MODELS_LIMIT = 3
GEMINI_TIMEOUT_MS = 20_000


class JobAnalysis(BaseModel):
    """Contrato estruturado retornado pelas LLMs."""

    vaga_relevante: bool
    empresa: str
    cargo: str
    status: str
    resumo_acao: str


def passes_local_filter(
    source_name: str,
    title: str,
    content: str,
    profile: CandidateProfile = DEFAULT_PROFILE,
) -> bool:
    """
    Aplica triagem heurística instantânea (0 tokens) em 3 etapas:
    1. Bloqueia remetentes/empresas na lista negra.
    2. Bloqueia palavras proibidas (ex: vendas, imobiliária, faturas).
    3. Libera apenas se houver palavras-chave alinhadas à carreira.
    """
    source_lower = source_name.lower()
    title_lower = title.lower()
    searchable = f"{source_lower} {title_lower} {content[:LOCAL_FILTER_CONTENT_CHARS].lower()}"

    if any(blocked in source_lower for blocked in profile.blocked_senders):
        return False

    if any(term in title_lower for term in NOISE_SUBJECT_TERMS):
        return False

    # Prioridade máxima: bloqueio explícito antes de checar palavras positivas
    if any(bad_word in searchable for bad_word in profile.blocked_keywords):
        return False

    return any(good_word in searchable for good_word in profile.target_keywords)


def _build_prompt(
    source_name: str,
    title: str,
    content: str,
    profile: CandidateProfile,
) -> str:
    """Gera o prompt dinâmico injetando o perfil do candidato e suas restrições."""
    blocked_sample = ", ".join(profile.blocked_keywords[:PROMPT_BLOCKED_KEYWORDS_SAMPLE])
    return f"""
    Avalie esta oportunidade ou mensagem (em português ou inglês) para o seguinte perfil:
    PERFIL DO CANDIDATO: {profile.role_summary}

    REGRAS DE DECISÃO:
    - Marque "vaga_relevante": true APENAS se for atualização de processo seletivo
      (entrevista, teste técnico, feedback, candidatura) OU vaga real de estágio/júnior
      na área de tecnologia/engenharia.
    - Marque "vaga_relevante": false se for área comercial/vendas/imobiliária/administrativa,
      propaganda de curso pago, ou contiver temas como: {blocked_sample}.

    Responda EXCLUSIVAMENTE com um JSON válido no formato:
    {{
      "vaga_relevante": true ou false,
      "empresa": "nome da empresa",
      "cargo": "cargo ou vaga",
      "status": "etapa do processo ou tipo de vaga",
      "resumo_acao": "resumo direto em português"
    }}

    Origem/Remetente: {source_name}
    Título/Assunto: {title}
    Conteúdo: {content}
    """.strip()


def _discover_groq_models(headers: dict[str, str]) -> list[str]:
    """Consulta modelos de texto ativos na API da Groq caso os padrões mudem."""
    try:
        resp = requests.get(
            GROQ_MODELS_URL,
            headers=headers,
            timeout=GROQ_DISCOVER_TIMEOUT_SECONDS,
        )
        resp.raise_for_status()
        return [
            item["id"]
            for item in resp.json().get("data", [])
            if "whisper" not in item["id"].lower() and "guard" not in item["id"].lower()
        ][:GROQ_DISCOVERED_MODELS_LIMIT]
    except Exception:
        return []


def _try_groq(prompt: str) -> JobAnalysis | None:
    """Tenta classificar via Groq com autodescoberta de modelos em caso de 404."""
    if not GROQ_API_KEY:
        return None

    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }

    candidates = list(GROQ_MODELS)
    tried = set()

    while candidates:
        model_name = candidates.pop(0)
        if model_name in tried:
            continue
        tried.add(model_name)

        try:
            payload = {
                "model": model_name,
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "Você é um triador técnico de vagas e responde "
                            "apenas em JSON válido."
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
                "temperature": GROQ_TEMPERATURE,
                "response_format": {"type": "json_object"},
            }
            response = requests.post(
                GROQ_API_URL,
                headers=headers,
                json=payload,
                timeout=GROQ_REQUEST_TIMEOUT_SECONDS,
            )
            response.raise_for_status()
            raw_content = response.json()["choices"][0]["message"]["content"]
            return JobAnalysis.model_validate_json(raw_content)
        except Exception as exc:
            print(f"   ⚠️ Groq ({model_name}) falhou: {type(exc).__name__}")
            if len(tried) == len(GROQ_MODELS):
                candidates.extend(_discover_groq_models(headers))

    return None


def _try_gemini(prompt: str) -> JobAnalysis | None:
    """Tenta classificar via Google Gemini usando Structured Outputs (Pydantic)."""
    if not GEMINI_API_KEY:
        return None

    client = genai.Client(
        api_key=GEMINI_API_KEY,
        http_options=types.HttpOptions(timeout=GEMINI_TIMEOUT_MS),
    )

    for model_name in GEMINI_MODELS:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config={
                    "response_mime_type": "application/json",
                    "response_schema": JobAnalysis,
                },
            )
            return JobAnalysis.model_validate_json(response.text)
        except Exception as exc:
            print(f"   ⚠️ Gemini ({model_name}) falhou: {type(exc).__name__}")
            continue

    return None


def evaluate_opportunity(
    source_name: str,
    title: str,
    content: str,
    profile: CandidateProfile = DEFAULT_PROFILE,
) -> JobAnalysis | None:
    """
    Função principal reutilizável: recebe origem, título e texto de qualquer fonte
    e retorna a análise estruturada ou None se os provedores falharem.
    """
    prompt = _build_prompt(source_name, title, content, profile)

    result = _try_groq(prompt)
    if result is not None:
        return result

    result = _try_gemini(prompt)
    if result is not None:
        return result

    print("   ⚠️ Provedores de IA indisponíveis nesta rodada.")
    return None
