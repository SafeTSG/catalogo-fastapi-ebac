"""Regras transacionais do catálogo. Não dependem de HTTP."""

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .models import Pokemon
from .schemas import DadosPokemon


class Ausente(Exception):
    """O identificador solicitado não está cadastrado."""


class NomeExistente(Exception):
    """Outro registro já usa o nome informado."""


def buscar(session: Session, pokemon_id: int) -> Pokemon:
    encontrado = session.get(Pokemon, pokemon_id)
    if encontrado is None:
        raise Ausente()
    return encontrado


def listar(session: Session, limite: int, inicio: int) -> list[Pokemon]:
    consulta = select(Pokemon).order_by(Pokemon.id).offset(inicio).limit(limite)
    return list(session.scalars(consulta))


def salvar(session: Session, dados: DadosPokemon, atual: Pokemon | None = None) -> Pokemon:
    registro = atual if atual is not None else Pokemon()
    for campo, valor in dados.model_dump().items():
        setattr(registro, campo, valor)
    registro.chave_nome = dados.nome.casefold()
    session.add(registro)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        # A restrição no banco protege inclusive contra criações simultâneas.
        constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
        if (
            constraint == "uq_pokemons_chave_nome"
            or "UNIQUE constraint failed: pokemons.chave_nome" in str(exc.orig)
        ):
            raise NomeExistente() from exc
        raise
    return registro


def remover(session: Session, pokemon_id: int) -> None:
    session.delete(buscar(session, pokemon_id))
    session.commit()
