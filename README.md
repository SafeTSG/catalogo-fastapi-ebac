# Catálogo com FastAPI e Poetry

Projeto de estudo da trilha Back-end Python da EBAC. Uma API mínima expõe a rota de saúde e uma lista de livros. Os testes são executados com pytest.

Para obter o código, use `git clone https://github.com/SafeTSG/catalogo-fastapi-ebac.git` e depois `cd catalogo-fastapi-ebac`.

## Integração contínua

O workflow do módulo 36 roda a cada push na branch principal. Ele instala as dependências usando o arquivo de lock e executa os testes. O módulo 37 acrescenta a construção da imagem e a verificação da resposta HTTP no contêiner. A aba Actions registra o resultado de cada etapa.

## Executar com Docker

```sh
docker compose up --build -d
docker compose ps
curl --fail http://localhost:8000/health
curl --fail http://localhost:8000/livros
docker compose down
```

Quando o comando instalado for `docker-compose`, use `docker-compose up --build -d` e `docker-compose down`. A rota de saúde deve retornar o estado ok e o ambiente desenvolvimento. A documentação interativa fica em `http://localhost:8000/docs`. A porta 8000 fica restrita à máquina local. O Compose define APP_ENV e monta main.py em modo de leitura. Ao editar esse arquivo, o Uvicorn recarrega o serviço. A imagem isolada usa o arquivo copiado na construção, sem recarga automática.

## Testar sem contêiner

Com Python 3.12 e Poetry 2.5.3 instalados, rode `poetry install --no-root --no-interaction` e `poetry run pytest`. Cada resposta de saúde e o catálogo são verificados com TestClient.

Utilizei a IA como ferramenta de apoio nesta atividade, inclusive na revisão dos testes das rotas /health e /livros e da configuração do contêiner.
