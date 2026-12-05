"""
Perfil do Candidato e Regras de Filtragem.

Edite apenas este arquivo quando quiser mudar as áreas de interesse,
adicionar empresas ignoradas ou bloquear vagas fora do seu perfil (ex: vendas).
"""

from dataclasses import dataclass, field


@dataclass
class CandidateProfile:
    # Descrição usada pela IA para julgar se a vaga combina com você
    role_summary: str = (
        "Estudante de Engenharia da Computação buscando estágio, trainee ou vaga júnior "
        "em Tecnologia (Desenvolvimento de Software, Dados, Hardware, Redes, QA ou Suporte TI)."
    )

    # Palavras que ativam a análise (se aparecerem no título/texto)
    target_keywords: list[str] = field(default_factory=lambda: [
        # Português
        "vaga", "entrevista", "processo seletivo", "candidatura", "recrutamento",
        "estágio", "estagio", "trainee", "desenvolvedor", "engenheiro", "computação",
        "software", "dados", "programador", "teste técnico", "feedback",
        # Inglês
        "job", "role", "position", "internship", "intern", "engineer", "developer",
        "software", "interview", "assessment", "take-home", "recruiter", "hiring",
        # Plataformas ATS
        "gupy", "linkedin", "greenhouse", "lever", "workday", "ashby",
        "revelo", "geekhunter", "programathor", "wellfound", "indeed"
    ])

    # Se QUALQUER termo abaixo aparecer, a vaga é descartada na hora (antes da IA)
    blocked_keywords: list[str] = field(default_factory=lambda: [
        # Áreas fora de TI (impede vagas como Mundo Apto / Vendas / Admin)
        "vendas", "vendedor", "corretor", "imobiliária", "imobiliaria", "mundo apto",
        "telemarketing", "comercial externo", "auxiliar administrativo", "recepcionista",
        "operador de caixa", "atendente", "estoque", "logística",
        # Ruído financeiro / compras
        "pedido confirmado", "saiu para entrega", "nota fiscal", "fatura",
        "pix", "boleto", "extrato", "cupom", "black friday"
    ])

    # Remetentes ou empresas que você nunca quer receber alerta
    blocked_senders: list[str] = field(default_factory=lambda: [
        "noreply@github.com",
        "notifications@github.com",
        "mundoapto",
    ])


# Instância padrão carregada pelo sistema
DEFAULT_PROFILE = CandidateProfile()