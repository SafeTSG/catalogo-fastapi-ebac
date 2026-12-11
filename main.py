import os
from fastapi import FastAPI

app = FastAPI(title="Serviço de catálogo")

@app.get("/health")
def health():
    return {"status": "ok", "ambiente": os.getenv("APP_ENV", "local")}

@app.get("/livros")
def livros():
    return [{"id": 1, "titulo": "Dom Casmurro"}]
