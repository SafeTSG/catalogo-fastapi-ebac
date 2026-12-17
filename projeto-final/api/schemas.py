"""Objetos públicos e regras de validação."""

from typing import Annotated, Literal
from unicodedata import category, normalize

from pydantic import BaseModel, ConfigDict, Field, field_validator

Tipo = Literal[
    "normal", "fogo", "água", "elétrico", "planta", "gelo", "lutador", "veneno",
    "terrestre", "voador", "psíquico", "inseto", "pedra", "fantasma", "dragão",
    "sombrio", "aço", "fada",
]
Atributo = Annotated[int, Field(strict=True, ge=1, le=255)]
EXEMPLO = {
    "nome": "Pikachu",
    "tipo": "elétrico",
    "hp": 35,
    "ataque": 55,
    "defesa": 40,
    "velocidade": 90,
}


class DadosPokemon(BaseModel):
    model_config = ConfigDict(extra="forbid", json_schema_extra={"examples": [EXEMPLO]})

    nome: str = Field(min_length=1, max_length=64, description="Nome único no catálogo")
    tipo: Tipo = Field(description="Tipo principal em português")
    hp: Atributo = Field(description="Pontos de vida de base")
    ataque: Atributo = Field(description="Ataque físico de base")
    defesa: Atributo = Field(description="Defesa física de base")
    velocidade: Atributo = Field(description="Velocidade de base")

    @field_validator("nome", "tipo", mode="before")
    @classmethod
    def arrumar_texto(cls, value, info):
        if not isinstance(value, str):
            return value
        if any(category(char).startswith("C") for char in value):
            raise ValueError("Remova caracteres de controle e caracteres invisíveis")
        text = normalize("NFC", " ".join(value.split()))
        if info.field_name == "nome":
            if not any(char.isalpha() for char in text):
                raise ValueError("Informe um nome com pelo menos uma letra")
            return text
        return text.casefold()


class PokemonPublico(DadosPokemon):
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={"examples": [{"id": 1, **EXEMPLO}]},
    )

    id: int = Field(gt=0, description="Identificador gerado pelo banco de dados")
