FROM python:3.12-slim
ENV POETRY_VIRTUALENVS_CREATE=false PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN pip install --no-cache-dir poetry==2.5.3
COPY pyproject.toml poetry.lock ./
RUN poetry install --only main --no-root --no-interaction
COPY main.py ./
USER 10001
EXPOSE 8000
CMD ["uvicorn","main:app","--host","0.0.0.0","--port","8000"]
