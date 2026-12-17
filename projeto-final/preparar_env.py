"""Gera configuração privada sem sobrescrever dados já existentes."""

import os
from pathlib import Path
import secrets


def preparar(diretorio: Path) -> None:
    destino = diretorio / ".env"
    modelo = (diretorio / ".env.example").read_text(encoding="utf-8")
    dados = modelo.replace(
        "POSTGRES_PASSWORD=\n", f"POSTGRES_PASSWORD={secrets.token_urlsafe(32)}\n"
    )
    if modelo == dados:
        raise ValueError("O modelo precisa conter o campo POSTGRES_PASSWORD vazio")
    try:
        fd = os.open(destino, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        print("O arquivo .env já existe. Mantive a configuração atual.")
        return
    with os.fdopen(fd, "w", encoding="utf-8") as arquivo:
        arquivo.write(dados)
    print("Configuração local gerada em .env. Mantenha o arquivo privado.")


if __name__ == "__main__":
    preparar(Path(__file__).resolve().parent)
