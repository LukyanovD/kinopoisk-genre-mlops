import json
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory

import mlflow
from mlflow.artifacts import download_artifacts


if __name__ == "__main__":
    evaluation = json.loads(
        Path("evaluation.json").read_text(encoding="utf-8")
    )

    mlflow.set_tracking_uri("http://127.0.0.1:5000")

    with TemporaryDirectory() as temp_dir:
        downloaded = download_artifacts(
            artifact_uri=evaluation["model_uri"],
            dst_path=temp_dir,
        )
        copytree(downloaded, "genre-model")

    print("Модель сохранена в папку genre-model")