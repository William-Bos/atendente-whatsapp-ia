import re
import unicodedata


def normalizar(texto: str) -> str:
    """Minúsculas, sem acento e sem pontuação: 'Vocês têm GARANTIA?' -> 'voces tem garantia'."""
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9 ]+", " ", sem_acento.lower()).strip()


def palavras(texto: str) -> set[str]:
    return set(normalizar(texto).split())
