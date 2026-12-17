"""Testes unitários de validação com casos de fronteira."""

import pytest
from pydantic import ValidationError

from api.schemas import DadosPokemon, EXEMPLO


def test_normaliza_unicode_espacos_e_tipo():
    dados = DadosPokemon(**{**EXEMPLO, "nome": "  Míster  Mime  ", "tipo": " A\u0301GUA "})
    assert dados.nome == "Míster Mime"
    assert dados.tipo == "água"


@pytest.mark.parametrize("campo", ["hp", "ataque", "defesa", "velocidade"])
def test_limites_inclusivos(campo):
    for valor in (1, 255):
        dados = DadosPokemon(**{**EXEMPLO, campo: valor})
        assert getattr(dados, campo) == valor


@pytest.mark.parametrize(
    "campo,valor",
    [
        ("nome", " "),
        ("nome", "A" * 65),
        ("nome", "A\x00B"),
        ("nome", "001"),
        ("tipo", "pedregulho"),
        ("hp", 0),
        ("ataque", "55"),
        ("defesa", 256),
        ("velocidade", True),
        ("id", 100),
    ],
)
def test_invalido(campo, valor):
    with pytest.raises(ValidationError):
        DadosPokemon(**{**EXEMPLO, campo: valor})
