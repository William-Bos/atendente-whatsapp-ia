"""Senhas e sessões do painel.

Senha: scrypt (biblioteca padrão do Python) com sal aleatório por pessoa.
Sessão: token aleatório entregue ao navegador; no banco fica só o SHA-256 dele,
então um vazamento do banco não dá acesso ao painel.
"""

import hashlib
import hmac
import secrets
from base64 import b64decode, b64encode

N, R, P = 2**14, 8, 1


def gerar_hash(senha: str) -> str:
    sal = secrets.token_bytes(16)
    chave = hashlib.scrypt(senha.encode(), salt=sal, n=N, r=R, p=P, dklen=32)
    return f"scrypt${N}${R}${P}${b64encode(sal).decode()}${b64encode(chave).decode()}"


def conferir(senha: str, guardado: str) -> bool:
    try:
        _, n, r, p, sal, chave = guardado.split("$")
        calculada = hashlib.scrypt(senha.encode(), salt=b64decode(sal), n=int(n), r=int(r), p=int(p),
                                   dklen=len(b64decode(chave)))
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(calculada, b64decode(chave))


def novo_token() -> str:
    return secrets.token_urlsafe(32)


def hash_do_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()
