"""Confere a API por HTTP com registros fictícios em um ambiente local de teste.

O modo padrão executa o CRUD e remove o registro criado. Para validar persistência,
use --phase prepare, reinicie os serviços sem apagar o volume e use --phase verify
com o mesmo --state. Nenhuma configuração privada é incluída nos relatórios.
"""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from uuid import uuid4


class FalhaVerificacao(Exception):
    """Um resultado observado não corresponde ao contrato esperado."""


def exigir(condicao, mensagem):
    if not condicao:
        raise FalhaVerificacao(mensagem)


class Verificador:
    def __init__(self, base_url, relatorio):
        self.base_url = base_url
        self.relatorio = relatorio

    def requisicao(self, metodo, caminho, esperado, dados=None):
        corpo = None if dados is None else json.dumps(dados).encode("utf-8")
        headers = {} if dados is None else {"Content-Type": "application/json"}
        req = Request(self.base_url + caminho, data=corpo, headers=headers, method=metodo)
        try:
            try:
                resposta = urlopen(req, timeout=10)
            except HTTPError as exc:
                resposta = exc
            with resposta:
                codigo = resposta.code
                conteudo = resposta.read()
                cabecalhos = resposta.headers
        except (URLError, TimeoutError, OSError) as exc:
            raise FalhaVerificacao(
                f"{metodo} {caminho}: serviço HTTP indisponível ({type(exc).__name__})."
            ) from exc
        exigir(codigo == esperado, f"{metodo} {caminho}: esperado HTTP {esperado}, recebido {codigo}.")
        self.relatorio["verificacoes"].append(
            {"metodo": metodo, "caminho": caminho, "http": codigo, "resultado": "ok"}
        )
        return conteudo, cabecalhos

    def json(self, metodo, caminho, esperado, dados=None):
        corpo, cabecalhos = self.requisicao(metodo, caminho, esperado, dados)
        try:
            return json.loads(corpo), cabecalhos
        except (ValueError, UnicodeDecodeError) as exc:
            raise FalhaVerificacao(f"{metodo} {caminho}: resposta JSON inválida.") from exc

    def registrar(self, nome):
        self.relatorio["verificacoes"].append({"verificacao": nome, "resultado": "ok"})


def exemplo(prefixo):
    return {
        "nome": f"{prefixo}-{uuid4().hex}",
        "tipo": "elétrico",
        "hp": 35,
        "ataque": 55,
        "defesa": 40,
        "velocidade": 90,
    }


def criar(verificador, dados):
    item, headers = verificador.json("POST", "/pokemons", 201, dados)
    exigir(isinstance(item, dict), "O cadastro deve retornar um objeto JSON.")
    codigo = item.get("id")
    exigir(type(codigo) is int and codigo > 0, "O cadastro deve retornar um ID positivo.")
    exigir(item == {"id": codigo, **dados}, "Os dados retornados no cadastro estão divergentes.")
    exigir(headers.get("Location") == f"/pokemons/{codigo}", "O cabeçalho Location está incorreto.")
    return item


def conferir_documentacao(verificador):
    saude, _ = verificador.json("GET", "/saude", 200)
    exigir(saude == {"status": "ok"}, "A verificação de saúde não confirmou o banco.")
    html, _ = verificador.requisicao("GET", "/docs", 200)
    exigir(b"swagger-ui" in html.lower(), "A documentação não contém o Swagger UI.")
    contrato, _ = verificador.json("GET", "/openapi.json", 200)
    exigir(isinstance(contrato, dict), "O contrato OpenAPI deve ser um objeto JSON.")
    caminhos = contrato.get("paths", {})
    for caminho, metodos in {
        "/pokemons": {"get", "post"},
        "/pokemons/{pokemon_id}": {"get", "put", "delete"},
    }.items():
        exigir(metodos <= set(caminhos.get(caminho, {})), f"OpenAPI incompleto para {caminho}.")
    verificador.registrar("Swagger UI e contrato OpenAPI das cinco operações")


def conferir_crud(verificador):
    dados = exemplo("Teste-CI")
    item = criar(verificador, dados)
    caminho = f"/pokemons/{item['id']}"
    removido = False
    try:
        consulta, _ = verificador.json("GET", caminho, 200)
        exigir(consulta == item, "A consulta não reproduziu o cadastro.")
        pagina, _ = verificador.json("GET", "/pokemons?inicio=0&limite=100", 200)
        exigir(isinstance(pagina, list), "A listagem deve retornar uma lista.")
        exigir(len(pagina) <= 100, "A listagem não respeitou o limite solicitado.")
        ids = [registro["id"] for registro in pagina]
        exigir(ids == sorted(ids), "A listagem não está ordenada por ID.")
        # Em um catálogo já preenchido, o novo ID pode estar além da primeira página.
        if len(pagina) < 100:
            exigir(item in pagina, "O cadastro não apareceu na listagem.")

        verificador.requisicao("POST", "/pokemons", 409, {**dados, "nome": f"  {dados['nome'].upper()}  "})
        verificador.requisicao("POST", "/pokemons", 422, {**exemplo("Invalido-CI"), "hp": 0})
        depois, _ = verificador.json("GET", caminho, 200)
        exigir(depois == item, "Uma tentativa inválida alterou o registro existente.")
        verificador.registrar("Duplicidade normalizada e entrada inválida sem alterar o cadastro")

        novos = {**dados, "hp": 40}
        atualizado, _ = verificador.json("PUT", caminho, 200, novos)
        exigir(atualizado == {"id": item["id"], **novos}, "A atualização não preservou o ID e os dados esperados.")
        consulta, _ = verificador.json("GET", caminho, 200)
        exigir(consulta == atualizado, "A alteração não foi persistida.")
        corpo, _ = verificador.requisicao("DELETE", caminho, 204)
        removido = True
        exigir(corpo == b"", "A exclusão HTTP 204 deve ter corpo vazio.")
        verificador.requisicao("GET", caminho, 404)
        verificador.requisicao("DELETE", caminho, 404)
        verificador.registrar("CRUD completo e recurso ausente após exclusão")
    finally:
        if not removido:
            # A limpeza é limitada ao ID fictício criado nesta execução.
            try:
                verificador.requisicao("DELETE", caminho, 204)
            except FalhaVerificacao:
                verificador.relatorio["limpeza"] = "Não foi possível remover o registro fictício desta execução."


def preparar_persistencia(verificador, estado):
    item = criar(verificador, exemplo("Persistencia-CI"))
    estado.parent.mkdir(parents=True, exist_ok=True)
    estado.write_text(
        json.dumps({"base_url": verificador.base_url, "pokemon": item}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    verificador.registrar("Registro fictício preparado para conferência após reinício")


def conferir_persistencia(verificador, estado):
    salvo = json.loads(estado.read_text(encoding="utf-8"))
    exigir(salvo.get("base_url") == verificador.base_url, "O estado pertence a outro endereço da API.")
    esperado = salvo.get("pokemon", {})
    codigo = esperado.get("id")
    exigir(type(codigo) is int and codigo > 0, "O estado não contém um ID válido.")
    exigir(str(esperado.get("nome", "")).startswith("Persistencia-CI-"), "O estado não identifica um registro fictício de persistência.")
    caminho = f"/pokemons/{codigo}"
    observado, _ = verificador.json("GET", caminho, 200)
    exigir(observado == esperado, "O registro não foi preservado entre as duas etapas.")
    verificador.registrar("Registro preservado entre prepare e verify")
    corpo, _ = verificador.requisicao("DELETE", caminho, 204)
    exigir(corpo == b"", "A exclusão HTTP 204 deve ter corpo vazio.")
    verificador.requisicao("GET", caminho, 404)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000", help="Endereço local da API de teste.")
    parser.add_argument("--output", type=Path, help="Arquivo JSON com o resultado, também exibido no terminal.")
    parser.add_argument("--phase", choices=("crud", "prepare", "verify"), default="crud")
    parser.add_argument("--state", type=Path, help="Arquivo de estado usado nas etapas prepare e verify.")
    args = parser.parse_args()
    endereco = urlsplit(args.base_url)
    if (
        endereco.scheme != "http"
        or endereco.hostname not in {"127.0.0.1", "localhost", "::1"}
        or endereco.username is not None
        or endereco.password is not None
        or endereco.path not in {"", "/"}
        or endereco.query
        or endereco.fragment
    ):
        parser.error("Use uma URL HTTP local, sem credenciais, caminho, consulta ou fragmento.")
    if args.phase != "crud" and args.state is None:
        parser.error("--state é obrigatório para prepare e verify.")
    if args.phase == "prepare" and args.state.exists():
        parser.error("O arquivo de estado já existe; escolha outro caminho para preservar o registro anterior.")

    relatorio = {
        "fase": args.phase,
        "inicio_utc": datetime.now(timezone.utc).isoformat(),
        "base_url": args.base_url.rstrip("/"),
        "resultado": "falhou",
        "verificacoes": [],
    }
    verificador = Verificador(relatorio["base_url"], relatorio)
    try:
        conferir_documentacao(verificador)
        if args.phase in {"crud", "prepare"}:
            conferir_crud(verificador)
        if args.phase == "prepare":
            preparar_persistencia(verificador, args.state)
        elif args.phase == "verify":
            conferir_persistencia(verificador, args.state)
        relatorio["resultado"] = "aprovado"
    except (FalhaVerificacao, OSError, ValueError, KeyError, TypeError) as exc:
        relatorio["erro"] = str(exc) if isinstance(exc, FalhaVerificacao) else f"Falha de leitura ou formato ({type(exc).__name__})."

    texto = json.dumps(relatorio, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(texto, encoding="utf-8")
    print(texto, end="")
    return 0 if relatorio["resultado"] == "aprovado" else 1


if __name__ == "__main__":
    sys.exit(main())
