"""Entrada ASGI e contrato OpenAPI da API do catálogo."""

from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, Path, Query, Request, Response
from fastapi.responses import JSONResponse
from sqlalchemy import URL, text
from sqlalchemy.orm import Session

from . import catalogo
from .database import Base, build_engine, database_url, session_for_request
from .schemas import EXEMPLO, DadosPokemon, PokemonPublico

Banco = Annotated[Session, Depends(session_for_request)]
Codigo = Annotated[int, Path(gt=0, description="Identificador do pokémon", examples=[1])]
rota = APIRouter(prefix="/pokemons", tags=["Pokémons"])
AUSENTE = "Pokémon não encontrado"
DUPLICADO = "Já existe um pokémon com esse nome"


def resposta(descricao, exemplo):
    return {
        "description": descricao,
        "content": {"application/json": {"example": exemplo}},
    }


ERRO_404 = {404: resposta(AUSENTE, {"detail": AUSENTE})}
ERRO_409 = {409: resposta(DUPLICADO, {"detail": DUPLICADO})}
ITEM = {"id": 1, **EXEMPLO}


@rota.post(
    "",
    response_model=PokemonPublico,
    status_code=201,
    summary="Cadastrar um pokémon",
    responses={201: resposta("Pokémon criado", ITEM), **ERRO_409},
)
def criar(dados: DadosPokemon, session: Banco, response: Response):
    """Registra um novo nome e devolve o endereço do recurso no cabeçalho Location.

    A comparação de nomes ignora maiúsculas, minúsculas e espaços excedentes.
    """
    registro = catalogo.salvar(session, dados)
    response.headers["Location"] = f"/pokemons/{registro.id}"
    return registro


@rota.get(
    "",
    response_model=list[PokemonPublico],
    summary="Listar o catálogo",
    responses={200: resposta("Página ordenada por identificador", [ITEM])},
)
def listar(
    session: Banco,
    limite: Annotated[int, Query(ge=1, le=100, description="Tamanho da página")] = 20,
    inicio: Annotated[int, Query(ge=0, description="Quantos registros ignorar")] = 0,
):
    """Lista em ordem crescente de ID. Uma página sem registros devolve uma lista vazia."""
    return catalogo.listar(session, limite, inicio)


@rota.get(
    "/{pokemon_id}",
    response_model=PokemonPublico,
    summary="Consultar por identificador",
    responses={200: resposta("Pokémon encontrado", ITEM), **ERRO_404},
)
def buscar(pokemon_id: Codigo, session: Banco):
    """Busca exatamente um cadastro pelo identificador numérico positivo."""
    return catalogo.buscar(session, pokemon_id)


@rota.put(
    "/{pokemon_id}",
    response_model=PokemonPublico,
    summary="Substituir os dados de um pokémon",
    responses={200: resposta("Cadastro atualizado", ITEM), **ERRO_404, **ERRO_409},
)
def atualizar(pokemon_id: Codigo, dados: DadosPokemon, session: Banco):
    """Envia todos os atributos do cadastro. A atualização preserva o ID original."""
    registro = catalogo.buscar(session, pokemon_id)
    return catalogo.salvar(session, dados, registro)


@rota.delete(
    "/{pokemon_id}",
    status_code=204,
    response_class=Response,
    summary="Excluir um pokémon",
    responses={204: {"description": "Pokémon excluído, sem corpo de resposta"}, **ERRO_404},
)
def excluir(pokemon_id: Codigo, session: Banco) -> Response:
    """Apaga o registro identificado. Uma nova exclusão do mesmo ID devolve 404."""
    catalogo.remover(session, pokemon_id)
    return Response(status_code=204)


def criar_app(url: URL | str | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        engine = build_engine(url if url is not None else database_url())
        try:
            Base.metadata.create_all(engine)
            app.state.engine = engine
            yield
        finally:
            engine.dispose()

    app = FastAPI(
        title="Catálogo Pokémon",
        description=(
            "API de estudo para cadastrar e consultar pokémons em banco relacional. "
            "Use um tipo principal por registro e valores inteiros de 1 a 255 para "
            "os atributos. Dados inválidos geram HTTP 422."
        ),
        version="1.0.0",
        lifespan=lifespan,
    )

    @app.exception_handler(catalogo.Ausente)
    async def erro_ausente(request: Request, exc: catalogo.Ausente):
        return JSONResponse(status_code=404, content={"detail": AUSENTE})

    @app.exception_handler(catalogo.NomeExistente)
    async def erro_conflito(request: Request, exc: catalogo.NomeExistente):
        return JSONResponse(status_code=409, content={"detail": DUPLICADO})

    @app.get("/saude", tags=["Operação"], summary="Verificar conexão com o banco")
    def saude(session: Banco) -> dict[str, str]:
        """Faz uma consulta simples e indica se o banco responde."""
        session.execute(text("SELECT 1"))
        return {"status": "ok"}

    app.include_router(rota)
    return app


app = criar_app()
