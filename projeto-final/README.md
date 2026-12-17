# Projeto final — Catálogo Pokémon

[Voltar à visão geral do repositório](../README.md)

Projeto de estudo inspirado na PokéAPI. A aplicação FastAPI mantém um catálogo próprio em banco relacional com SQLAlchemy. Cada registro tem nome único, um tipo principal e quatro atributos de base. O catálogo começa vazio e funciona sem consumir um serviço externo.

## Obter o código

Clone o repositório e entre na pasta do projeto final:

```bash
git clone https://github.com/SafeTSG/catalogo-fastapi-ebac.git
cd catalogo-fastapi-ebac/projeto-final
```

Se já clonou o repositório, abra um terminal nessa subpasta. Todos os comandos deste README partem de `projeto-final/`, que contém a aplicação, os testes, os arquivos de dependências, o Dockerfile e o Compose. O catálogo de livros na raiz usa outro ambiente e outra suíte de testes.

## Execução local com Python 3.12

A partir da pasta que contém este arquivo, crie um ambiente virtual e instale as dependências. Em Linux ou macOS, use os comandos abaixo.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m uvicorn api.main:app --reload
```

Em Windows, use o PowerShell na mesma pasta.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m uvicorn api.main:app --reload
```

Sem configuração externa, a aplicação cria o SQLite `catalogo.sqlite3` no diretório de execução. O arquivo mantém os registros após reiniciar a API. A suíte utiliza bancos temporários independentes. Para usar um banco de desenvolvimento próprio, defina `DATABASE_URL` no ambiente ou em `.env` com um endereço SQLAlchemy, usando o dialeto `postgresql+psycopg` para PostgreSQL. As variáveis do sistema têm precedência sobre o arquivo.

## Execução com Docker Compose e PostgreSQL

Use Docker com Compose v2 e Python 3 para gerar as configurações. Encerre o serviço local da seção anterior para liberar a porta 8000. Se o catálogo de livros da raiz estiver usando essa porta, configure `API_PORT=8001` no `.env` deste projeto antes de iniciar os serviços.

```bash
python preparar_env.py
docker compose config --quiet
docker compose up --build -d
docker compose ps
docker compose logs api
```

Se o comando Python estiver disponível como `python3` ou `py`, utilize esse nome na primeira linha. O gerador cria um `.env` privado a partir de `.env.example` com uma senha aleatória. Um arquivo existente é preservado. Para configurar manualmente, copie o modelo para `.env` e preencha `POSTGRES_PASSWORD`. Guarde a configuração enquanto mantiver o volume, pois recriar o arquivo com outra senha não altera a senha já gravada no banco.

Para executar os dois catálogos simultaneamente, altere `API_PORT` no `.env` entre a execução do gerador e o comando `docker compose up`. Com `API_PORT=8001`, a API de Pokémon será acessada em `http://127.0.0.1:8001`. Essa variável vale para o Compose; na execução local com Uvicorn, use `--port 8001` para escolher a mesma porta.

| Campo | Uso |
|---|---|
| `POSTGRES_USER` | Usuário criado na inicialização do banco |
| `POSTGRES_DB` | Banco do catálogo |
| `POSTGRES_PASSWORD` | Senha gerada localmente |
| `API_PORT` | Porta local da API, inicialmente 8000 |
| `POSTGRES_HOST` | O Compose fornece o nome de serviço `db` à API |

O Compose cria o serviço `db` com PostgreSQL 16 e o volume `catalogo_pg`. A verificação de disponibilidade do banco precede a inicialização da API. Somente a porta da API é publicada em `127.0.0.1`. O processo da aplicação usa um usuário sem privilégios. Para encerrar os serviços preservando o volume, execute `docker compose down`. Para conferir a persistência, cadastre um registro, encerre os serviços, execute `docker compose up -d` e consulte o registro novamente.

## Uso e documentação

Com o serviço em execução, abra o [Swagger UI](http://127.0.0.1:8000/docs), o [ReDoc](http://127.0.0.1:8000/redoc) ou o [contrato OpenAPI](http://127.0.0.1:8000/openapi.json). Ajuste a porta se necessário. O endpoint [de saúde](http://127.0.0.1:8000/saude) faz uma consulta ao banco. Também há uma [cópia do contrato](evidencias/openapi.json) e um [ciclo de requisições e respostas](evidencias/ciclo-crud.json) exportados do cliente de testes.

| Operação | Resultado | Erros previstos |
|---|---|---|
| `POST /pokemons` | 201, cadastro e cabeçalho Location | 409 para nome repetido, 422 para entrada inválida |
| `GET /pokemons?inicio=0&limite=20` | 200, lista por ID crescente | 422 para início negativo ou limite fora de 1 a 100 |
| `GET /pokemons/{pokemon_id}` | 200, registro | 404 se ausente, 422 para ID inválido |
| `PUT /pokemons/{pokemon_id}` | 200, substituição completa | 404 se ausente, 409 para nome repetido, 422 para entrada inválida |
| `DELETE /pokemons/{pokemon_id}` | 204, sem corpo | 404 se ausente, 422 para ID inválido |

No Swagger, escolha `POST /pokemons`, clique em **Try it out**, use o JSON abaixo e clique em **Execute**.

```json
{
  "nome": "Pikachu",
  "tipo": "elétrico",
  "hp": 35,
  "ataque": 55,
  "defesa": 40,
  "velocidade": 90
}
```

A resposta inclui todos esses campos e um `id` gerado pelo banco. Use o ID recebido para consultar o cadastro. Faça o PUT com todos os campos acima, alterando `hp` para 40. Confira o novo valor com GET, remova o registro e repita a consulta para verificar o 404.

O nome deve ter de 1 a 64 caracteres e conter uma letra. A comparação normaliza espaços e ignora a diferença entre maiúsculas e minúsculas. O contrato lista os 18 tipos aceitos em português. Cada atributo exige um inteiro de 1 a 255. Campos desconhecidos geram erro de validação. O projeto é uma demonstração local sem autenticação.

## Organização do código

- `api/main.py` registra as rotas, descreve o contrato, converte falhas conhecidas em respostas HTTP e controla o ciclo de vida da aplicação.
- `api/schemas.py` valida as entradas e define os campos públicos.
- `api/models.py` define a tabela, os limites dos atributos e a restrição que evita dois registros com a mesma chave de nome.
- `api/catalogo.py` consulta e altera os registros. Em caso de conflito, desfaz a transação antes de informar o erro.
- `api/database.py` cria o mecanismo de conexão e fornece uma sessão por requisição.
- `tests/` separa testes das regras, configuração e integração HTTP com SQLite.

A criação inicial da tabela usa `create_all`. Alterações futuras em tabelas já existentes podem exigir migrações.

## Verificação

Na preparação desta estrutura, os 33 testes do projeto final passaram com Python 3.12.16, executados dentro de `projeto-final/`. A suíte cobre as operações REST, a validação dos dados, os conflitos de nomes, a paginação, a documentação e a persistência em SQLite. Na revisão anterior da mesma API, um ciclo de requisições HTTP com Uvicorn confirmou o CRUD, os retornos 409, 422 e 404, o acesso à documentação e a persistência após reiniciar a aplicação com SQLite. Execute `python -m pytest -q` para conferir a suíte no seu ambiente. Os dados usados nos testes são fictícios e os bancos de teste são isolados.

As alterações publicadas podem ser consultadas na interface do GitHub. Para filtrar o histórico desta pasta a partir da raiz do repositório, use `git log --oneline -- projeto-final/`.

### Validação da aplicação com PostgreSQL e Docker

O workflow [Validação do projeto final](../.github/workflows/projeto-final.yml) fica na pasta `.github/workflows/` da raiz do repositório e foi preparado para execução manual na aba **Actions**. Seus comandos trabalham dentro de `projeto-final/`. Ele executa esta suíte de testes, constrói a imagem e inicia os serviços do Compose para verificar a API com PostgreSQL. A verificação cobre o ciclo CRUD, cadastros duplicados, entradas inválidas, documentação e persistência após reiniciar os serviços.

Em 16/12/2026, a [execução nº 1](https://github.com/SafeTSG/catalogo-fastapi-ebac/actions/runs/49944338799) terminou com sucesso no commit `9b21236`. Os 33 testes passaram, a imagem foi construída e os serviços da API e do PostgreSQL ficaram saudáveis. A fase `prepare` aprovou 19 verificações; depois de remover e recriar os contêineres preservando o volume, a fase `verify` aprovou mais 8. O cadastro foi recuperado com os mesmos dados, removido ao final e sua consulta retornou 404. Os logs da execução registram essas etapas e o encerramento dos serviços.

Para repetir somente o ciclo HTTP em uma API local já iniciada, execute:

```bash
python scripts/verificar_api.py --base-url http://127.0.0.1:8000
```

O script usa registros fictícios próprios e os remove ao concluir o ciclo. As fases `prepare` e `verify`, usadas pelo workflow, permitem conferir a preservação de um registro entre duas inicializações.

## Referências

Para aprofundar o projeto, consulte as referências do [FastAPI com bancos relacionais](https://fastapi.tiangolo.com/tutorial/sql-databases/), de [conexões no SQLAlchemy](https://docs.sqlalchemy.org/en/20/core/engines.html), do [Docker com FastAPI](https://fastapi.tiangolo.com/deployment/docker/) e de [ordem de inicialização no Compose](https://docs.docker.com/compose/how-tos/startup-order/).
