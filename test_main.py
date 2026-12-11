from fastapi.testclient import TestClient
from main import app

def test_health(monkeypatch):
    monkeypatch.setenv("APP_ENV", "teste")
    with TestClient(app) as client:
        resposta = client.get("/health")
        assert resposta.status_code == 200
        assert resposta.json() == {"status": "ok", "ambiente": "teste"}

def test_livro():
    with TestClient(app) as client:
        assert client.get("/livros").json() == [{"id": 1, "titulo": "Dom Casmurro"}]
