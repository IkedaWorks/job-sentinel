"""
Gerenciamento de Estado e Histórico (Deduplicação via SHA-256).

Mantém uma janela deslizante dos últimos N hashes processados para evitar
notificações duplicadas sem deixar o arquivo crescer indefinidamente no Git.
"""

from pathlib import Path

HISTORY_FILE = Path("processed.txt")
MAX_HISTORY_ENTRIES = 1000


def load_processed_hashes() -> list[str]:
    """
    Carrega os hashes já processados preservando a ordem cronológica
    (do mais antigo no topo ao mais recente no final).
    """
    if not HISTORY_FILE.exists():
        return []

    lines = [line.strip() for line in HISTORY_FILE.read_text(encoding="utf-8").splitlines() if line.strip()]
    # Remove duplicatas mantendo a ordem de inserção
    return list(dict.fromkeys(lines))


def save_processed_hash(item_hash: str, max_entries: int = MAX_HISTORY_ENTRIES) -> None:
    """
    Adiciona um hash ao histórico e descarta os registros mais antigos
    caso o limite (max_entries) seja ultrapassado.
    """
    hashes = load_processed_hashes()

    if item_hash in hashes:
        return

    hashes.append(item_hash)

    # Mantém apenas os 'max_entries' mais recentes
    if len(hashes) > max_entries:
        hashes = hashes[-max_entries:]

    HISTORY_FILE.write_text("\n".join(hashes) + "\n", encoding="utf-8")