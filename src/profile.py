"""
Perfil do Candidato e Regras de Filtragem.

Para mudar de área de atuação, basta alterar a variável `ACTIVE_TRACK`
no final deste arquivo (ou editar os presets em `CAREER_TRACKS`).
"""

from dataclasses import dataclass, field


@dataclass
class CandidateProfile:
    # Descrição usada pela IA para julgar se a vaga combina com você
    role_summary: str
    # Consultas usadas na busca ativa de vagas (Brasil - Gupy, LinkedIn, Indeed)
    search_queries: list[str]
    # Tags usadas para filtrar vagas remotas/internacionais na API (Arbeitnow)
    remote_tags: list[str]
    # Palavras que ativam a análise na triagem local (0 tokens)
    target_keywords: list[str]
    # Termos que bloqueiam a vaga imediatamente antes da IA
    # Termos que bloqueiam a vaga imediatamente antes da IA
    blocked_keywords: list[str] = field(default_factory=lambda: [
        "vendas", "vendedor", "corretor", "imobiliária", "imobiliaria", "mundo apto",
        "telemarketing", "comercial externo", "auxiliar administrativo", "recepcionista",
        "operador de caixa", "atendente", "estoque", "logística",
        "pedido confirmado", "saiu para entrega", "nota fiscal", "fatura",
        "pix", "boleto", "extrato", "cupom", "black friday",
        # Páginas agregadoras genéricas e vagas em alemão
        "vagas de emprego disponíveis", "encontre oportunidades",
        "(m/w/d)", "(m/f/d)", "(w/m/d)",
    ])
    # Remetentes ou empresas ignoradas
    blocked_senders: list[str] = field(default_factory=lambda: [
        "noreply@github.com",
        "notifications@github.com",
        "mundoapto",
    ])


# ==============================================================================
# PRESETS POR ÁREA (Adicione ou edite trilhas aqui)
# ==============================================================================
CAREER_TRACKS: dict[str, CandidateProfile] = {
    "engenharia_computacao": CandidateProfile(
        role_summary=(
            "Estudante de Engenharia da Computação buscando estágio, trainee ou vaga júnior "
            "em Tecnologia (Desenvolvimento de Software, Dados, Hardware, Redes, QA ou Suporte TI)."
        ),
        search_queries=[
            "estagio engenharia computacao",
            "estagio desenvolvimento software",
            "estagio tecnologia da informacao",
            "software engineering intern",
        ],
        remote_tags=["software", "developer", "engineer", "intern", "python", "junior"],
        target_keywords=[
            "vaga", "entrevista", "processo seletivo", "candidatura", "recrutamento",
            "estágio", "estagio", "trainee", "desenvolvedor", "engenheiro", "computação",
            "software", "dados", "programador", "redes", "hardware", "qa", "suporte",
            "job", "role", "position", "internship", "intern", "engineer", "developer",
            "gupy", "linkedin", "greenhouse", "lever", "workday", "ashby", "indeed",
        ],
    ),
    "dados_ia": CandidateProfile(
        role_summary=(
            "Candidato buscando estágio ou vaga júnior em Ciência de Dados, Engenharia de Dados, "
            "Analytics, BI ou Inteligência Artificial (Python, SQL, Machine Learning)."
        ),
        search_queries=[
            "estagio ciencia de dados",
            "estagio engenharia de dados",
            "estagio inteligencia artificial python",
            "data science intern",
        ],
        remote_tags=["data", "ai", "machine learning", "analytics", "python", "sql"],
        target_keywords=[
            "vaga", "entrevista", "processo seletivo", "estágio", "estagio", "trainee",
            "dados", "data", "analytics", "bi", "inteligência artificial", "ia", "python", "sql",
            "machine learning", "internship", "intern", "gupy", "linkedin", "indeed",
        ],
    ),
    "backend_software": CandidateProfile(
        role_summary=(
            "Candidato buscando estágio ou vaga júnior em Desenvolvimento Backend, APIs, "
            "Sistemas Distribuídos ou Cloud (Python, Java, Node, Go, Docker)."
        ),
        search_queries=[
            "estagio desenvolvimento backend",
            "estagio desenvolvedor python",
            "backend developer intern",
        ],
        remote_tags=["backend", "api", "python", "java", "node", "go", "cloud", "developer"],
        target_keywords=[
            "vaga", "entrevista", "processo seletivo", "estágio", "estagio", "trainee",
            "backend", "back-end", "desenvolvedor", "software", "api", "python", "java", "node",
            "cloud", "internship", "intern", "gupy", "linkedin", "indeed",
        ],
    ),
}

# 👇 TROQUE APENAS ESTA LINHA SE QUISER MUDAR DE ÁREA
ACTIVE_TRACK = "engenharia_computacao"

DEFAULT_PROFILE = CAREER_TRACKS[ACTIVE_TRACK]