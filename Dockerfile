FROM python:3.12.12-slim-bookworm AS builder

WORKDIR /app

ENV POETRY_VIRTUALENVS_IN_PROJECT=true
ENV POETRY_REQUESTS_TIMEOUT=120

RUN pip install --no-cache-dir poetry==2.5.1

COPY pyproject.toml poetry.lock ./

RUN poetry install --only main --no-root --no-interaction


FROM python:3.12.12-slim-bookworm

WORKDIR /app

ENV PATH="/app/.venv/bin:$PATH"

RUN useradd --create-home --uid 10001 appuser

COPY --from=builder /app/.venv /app/.venv
COPY app.py text_preprocessing.py evaluation.json project.toml ./

USER appuser

EXPOSE 8000

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]