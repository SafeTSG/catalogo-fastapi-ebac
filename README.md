# Back-end Python — catálogos com FastAPI

Repositório da trilha Back-end Python da EBAC. O projeto final é uma API de catálogo de Pokémon, organizada na pasta `projeto-final/`. Os exercícios anteriores do catálogo de livros permanecem na raiz.

| Projeto | Localização | Funcionalidade |
|---|---|---|
| [Projeto final — Catálogo Pokémon](projeto-final/README.md) | `projeto-final/` | CRUD completo, persistência com SQLAlchemy, validação de dados e configuração de PostgreSQL com Docker Compose |
| Catálogo de livros | Raiz do repositório | Rotas de saúde e listagem de livros, com Poetry, testes e Docker |

## Obter o código

```bash
git clone https://github.com/SafeTSG/catalogo-fastapi-ebac.git
cd catalogo-fastapi-ebac
```

## Projeto final — Catálogo Pokémon

As [instruções completas do projeto final](projeto-final/README.md) incluem execução com Python 3.12 em Linux, macOS e Windows, configuração do banco, testes, documentação dos endpoints e exemplos de requisições.

Para iniciar com Docker Compose v2 e PostgreSQL, execute a partir da raiz do repositório:

```bash
cd projeto-final
python preparar_env.py
docker compose config --quiet
docker compose up --build -d
docker compose ps
```

Use `python3` ou `py` na primeira linha de execução Python se esse for o nome disponível na sua máquina. O gerador cria um `.env` privado com senha aleatória, preservando um arquivo já existente. A documentação interativa fica em [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

Os comandos dessa API devem ser executados dentro de `projeto-final/`. Ela possui seus próprios arquivos de dependências, testes, Dockerfile e Compose.

## Catálogo de livros — exercícios anteriores

Execute os comandos desta seção na raiz `catalogo-fastapi-ebac/`.

### Testes e execução local

Use Python 3.12 e Poetry 2.5.3. Se estiver com o ambiente virtual do projeto final ativado, execute `deactivate` antes de usar o Poetry para o catálogo de livros.

```bash
poetry install --no-root --no-interaction
poetry run pytest -q test_main.py
poetry run uvicorn main:app --reload
```

A rota `/health` informa o estado da aplicação e o ambiente configurado. A rota `/livros` apresenta uma lista fixa de livros. Os testes desse exemplo estão em `test_main.py`.

### Execução com Docker

Encerre a execução local anterior para liberar a porta 8000 e use:

```bash
docker compose up --build -d
docker compose ps
curl --fail http://127.0.0.1:8000/health
curl --fail http://127.0.0.1:8000/livros
docker compose down
```

O Compose define `APP_ENV=desenvolvimento`, restringe a porta à máquina local e monta `main.py` em modo de leitura. A execução pelo Compose recarrega a aplicação após alterações no arquivo. A imagem Docker isolada utiliza o código copiado durante a construção.

## Executar os dois projetos na mesma máquina

Os dois exemplos usam a porta 8000 por padrão. Para mantê-los ativos ao mesmo tempo, configure `API_PORT=8001` no arquivo `projeto-final/.env` antes de iniciar o Compose do projeto final. Nesse caso, a documentação do catálogo de Pokémon estará em `http://127.0.0.1:8001/docs`, enquanto o catálogo de livros continuará na porta 8000.

`API_PORT` configura a publicação de porta do Compose. Na execução direta com Uvicorn, escolha a outra porta com `--port 8001`.

## Testes e workflows separados

| Projeto | Como executar os testes | Workflow |
|---|---|---|
| Catálogo de livros | Na raiz: `poetry run pytest -q test_main.py` | [Verificar catálogo](.github/workflows/python-app.yml), acionado por push na branch `main` |
| Projeto final | Em `projeto-final/`, com seu ambiente ativo: `python -m pytest -q` | [Validação do projeto final](.github/workflows/projeto-final.yml), acionado manualmente |

Cada suíte utiliza as dependências do próprio projeto. O workflow do catálogo de livros verifica seus testes e sua imagem Docker. O workflow do projeto final executa os testes, inicia API e PostgreSQL pelo Compose e confere o ciclo CRUD e a preservação de registros após reiniciar os serviços.

Na validação de 16/12/2026, os [33 testes do projeto final](https://github.com/SafeTSG/catalogo-fastapi-ebac/actions/runs/49944338799) passaram. A mesma execução construiu a imagem, iniciou API e PostgreSQL e aprovou as 27 verificações do ciclo HTTP, incluindo a preservação de um cadastro após recriar os serviços. A [validação do catálogo de livros](https://github.com/SafeTSG/catalogo-fastapi-ebac/actions/runs/49944197070) também passou, com seus dois testes, construção da imagem e consulta de saúde no contêiner. Ambas conferiram o código integrado no commit `9b21236`.
