"""Contrato de cada endpoint, conflitos e permanência entre duas instâncias."""

import pytest
from fastapi.testclient import TestClient

from api.main import criar_app

ITEM = {
    "nome": "Vulpix",
    "tipo": "fogo",
    "hp": 38,
    "ataque": 41,
    "defesa": 40,
    "velocidade": 65,
}


@pytest.fixture()
def cliente():
    with TestClient(criar_app("sqlite://")) as http:
        yield http


def cadastrar(cliente, nome="Vulpix"):
    resposta = cliente.post("/pokemons", json={**ITEM, "nome": nome})
    assert resposta.status_code == 201
    return resposta.json()["id"]


def test_post_get_e_localizacao(cliente):
    resposta = cliente.post("/pokemons", json=ITEM)
    assert resposta.status_code == 201
    registro = resposta.json()
    assert registro == {"id": registro["id"], **ITEM}
    assert resposta.headers["location"] == f"/pokemons/{registro['id']}"
    consulta = cliente.get(resposta.headers["location"])
    assert consulta.status_code == 200
    assert consulta.json() == registro


def test_post_duplicado_ignora_espacos_e_caixa(cliente):
    cadastrar(cliente)
    repetido = cliente.post("/pokemons", json={**ITEM, "nome": "  vULpIx "})
    assert repetido.status_code == 409
    assert len(cliente.get("/pokemons").json()) == 1


def test_post_invalido_nao_persiste(cliente):
    assert cliente.post("/pokemons", json={**ITEM, "hp": 0}).status_code == 422
    assert cliente.get("/pokemons").json() == []


def test_paginacao_por_id(cliente):
    for nome in ("Vulpix", "Charmander", "Magmar"):
        cadastrar(cliente, nome)
    pagina = cliente.get("/pokemons", params={"inicio": 1, "limite": 1})
    assert pagina.status_code == 200
    assert [item["nome"] for item in pagina.json()] == ["Charmander"]
    assert cliente.get("/pokemons?inicio=3").json() == []


@pytest.mark.parametrize("query", ["inicio=-1", "limite=0", "limite=101"])
def test_pagina_invalida(cliente, query):
    assert cliente.get(f"/pokemons?{query}").status_code == 422


@pytest.mark.parametrize("codigo,esperado", [("999", 404), ("0", 422), ("x", 422)])
def test_consulta_invalida(cliente, codigo, esperado):
    assert cliente.get(f"/pokemons/{codigo}").status_code == esperado


def test_substituicao_preserva_id(cliente):
    codigo = cadastrar(cliente)
    url = f"/pokemons/{codigo}"
    novos = {**ITEM, "nome": "Ninetales", "hp": 73, "velocidade": 100}
    resposta = cliente.put(url, json=novos)
    assert resposta.status_code == 200
    assert resposta.json() == {**novos, "id": codigo}
    assert cliente.get(url).json() == resposta.json()


def test_conflito_de_nome_preserva_registro(cliente):
    cadastrar(cliente)
    codigo = cadastrar(cliente, "Magmar")
    url = f"/pokemons/{codigo}"
    assert cliente.put(url, json=ITEM).status_code == 409
    assert cliente.get(url).json()["nome"] == "Magmar"


def test_put_sem_registro_e_campos_ausentes(cliente):
    assert cliente.put("/pokemons/999", json=ITEM).status_code == 404
    codigo = cadastrar(cliente)
    url = f"/pokemons/{codigo}"
    assert cliente.put(url, json={"hp": 55}).status_code == 422
    assert cliente.get(url).json()["hp"] == 38


def test_excluir_e_repetir(cliente):
    url = f"/pokemons/{cadastrar(cliente)}"
    resposta = cliente.delete(url)
    assert resposta.status_code == 204
    assert resposta.content == b""
    assert cliente.get(url).status_code == 404
    assert cliente.delete(url).status_code == 404


def test_permanencia_apos_reiniciar(tmp_path):
    url = f"sqlite:///{tmp_path / 'dados.sqlite3'}"
    with TestClient(criar_app(url)) as primeiro:
        codigo = cadastrar(primeiro)
    with TestClient(criar_app(url)) as segundo:
        assert segundo.get(f"/pokemons/{codigo}").json() == {"id": codigo, **ITEM}


def test_documentacao_e_saude(cliente):
    assert cliente.get("/saude").json() == {"status": "ok"}
    assert cliente.get("/docs").status_code == 200
    schema = cliente.get("/openapi.json").json()
    assert schema["components"]["schemas"]["DadosPokemon"]["examples"]
    resposta = schema["paths"]["/pokemons"]["post"]["responses"]["201"]
    assert resposta["content"]["application/json"]["example"]["id"] == 1
