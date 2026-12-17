"""A configuração local evita a inclusão de senhas na entrega."""

from pathlib import Path
from shutil import copyfile

from dotenv import dotenv_values
import pytest

from api.database import database_url
from preparar_env import preparar


def test_geracao_preserva_configuracao(tmp_path):
    modelo = Path(__file__).resolve().parents[1] / ".env.example"
    copyfile(modelo, tmp_path / ".env.example")
    destino = tmp_path / ".env"
    preparar(tmp_path)
    chave = dotenv_values(destino)["POSTGRES_PASSWORD"]
    assert len(chave) >= 32
    preparar(tmp_path)
    assert dotenv_values(destino)["POSTGRES_PASSWORD"] == chave


def test_config_banco_exige_senha_e_codifica_caracteres(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "")
    monkeypatch.setenv("POSTGRES_HOST", "db")
    monkeypatch.setenv("POSTGRES_USER", "usuario_de_teste")
    monkeypatch.setenv("POSTGRES_DB", "catalogo_teste")
    monkeypatch.setenv("POSTGRES_PASSWORD", "")
    with pytest.raises(RuntimeError, match="POSTGRES_PASSWORD"):
        database_url()
    monkeypatch.setenv("POSTGRES_PASSWORD", "exemplo/@:#?")
    url = database_url()
    assert url.get_backend_name() == "postgresql"
    assert url.host == "db"
    assert url.password == "exemplo/@:#?"
    assert "exemplo" not in str(url)
