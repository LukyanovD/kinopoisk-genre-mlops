import json
import os
import tomllib
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

import mlflow.sklearn
from fastapi import FastAPI, Request
from pydantic import BaseModel, StringConstraints


class PredictionRequest(BaseModel):
    description: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=1,
            max_length=10_000,
        ),
    ]


class PredictionResponse(BaseModel):
    genre: str
    model_version: str


@asynccontextmanager
async def lifespan(app: FastAPI):
    config = tomllib.loads(Path("project.toml").read_text(encoding="utf-8"))[
        "inference"
    ]

    model_path = Path(os.getenv("MODEL_PATH", config["model_path"]))
    evaluation_path = Path(config["evaluation_path"])

    if not (model_path / "MLmodel").is_file():
        raise RuntimeError(f"Модель не найдена в {model_path}. Выполни dvc pull.")

    evaluation = json.loads(evaluation_path.read_text(encoding="utf-8"))

    app.state.model = mlflow.sklearn.load_model(str(model_path.resolve()))
    app.state.model_version = evaluation["model_uri"]
    yield


app = FastAPI(title="Определение жанра фильма", lifespan=lifespan)


@app.get("/health")
def health(request: Request):
    return {
        "status": "ok",
        "model_version": request.app.state.model_version,
    }


@app.post("/predict", response_model=PredictionResponse)
def predict(data: PredictionRequest, request: Request):
    genre = request.app.state.model.predict([data.description])[0]

    return PredictionResponse(
        genre=str(genre),
        model_version=request.app.state.model_version,
    )
