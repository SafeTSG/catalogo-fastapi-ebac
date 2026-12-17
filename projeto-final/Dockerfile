FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && mkdir /srv/dados \
    && chown 10001:10001 /srv/dados
COPY api/ ./api/
USER 10001:10001
ENV PYTHONPATH=/srv
WORKDIR /srv/dados
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
