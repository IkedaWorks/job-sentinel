"""Contratos de dados compartilhados entre coletores e o orquestrador."""

from typing import TypedDict


class Opportunity(TypedDict):
    """Oportunidade normalizada (e-mail, web scraper, etc.)."""

    hash: str
    sender: str
    subject: str
    body: str
    url: str
