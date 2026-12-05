# Определение жанра фильма по описанию

Модель получает русскоязычное описание фильма и определяет один из пяти жанров:
драма, триллер, боевик, фантастика или мультфильм.

Вход модели — текст из столбца `description`.
Целевая метка — жанр из столбца `genres`.


## Установка и восстановление проекта

Понадобятся Git, Python 3.12 и Poetry. Для запуска контейнеров также
понадобится Docker Desktop с Docker Compose.

Откройте PowerShell в корне клонированного репозитория и выполните:

```powershell
poetry env use 3.12
poetry install
.\.venv\Scripts\Activate.ps1
```

Poetry восстановит зависимости из `poetry.lock`. После активации
окружения команды `python`, `dvc` и `mlflow` доступны напрямую.

### Данные и модель

Для приватного хранилища Backblaze B2 нужен ключ с доступом на чтение.
Сохраните `keyID` и `applicationKey` в профиле `[backblaze]` файла
`%USERPROFILE%\.aws\credentials` под именами `aws_access_key_id`
и `aws_secret_access_key` соответственно.

В каждом новом клоне один раз выберите этот профиль и скачайте файлы:

```powershell
dvc remote modify --local storage profile backblaze
dvc pull
dvc status
```

DVC восстановит `kinopoisk_top5.csv`, `split_indices.csv` и `genre-model`.
Для одного запуска API достаточно `dvc pull genre-model.dvc`.

### Тесты

```powershell
python -m pytest tests -q --cov=app --cov=text_preprocessing --cov-fail-under=80
```

Тесты загружают модель из `genre-model`. Команда запускается из корня проекта.

### Воспроизведение обучения

Откройте `mlops_curs.ipynb` в VS Code и выберите ядро Python из `.venv`.
Выполните чтение CSV, общую очистку и загрузку сохранённого
`split_indices.csv`. Затем запустите ячейку обучения нужной модели.
Для сравнения используется `validation_macro_f1` на общей валидационной
выборке. Тестовая выборка используется для итоговой оценки победителя.

Для записи новых запусков откройте отдельный PowerShell в корне проекта
с активированной `.venv` и запустите MLflow:

```powershell
mlflow server --host 127.0.0.1 --port 5000 --backend-store-uri sqlite:///mlflow.db --artifacts-destination ./mlflow-artifacts
```

Интерфейс MLflow доступен по адресу http://127.0.0.1:5000.
После запуска сервера можно выполнить ячейки записи экспериментов.

### Просмотр сохранённых экспериментов

Для просмотра исходных запусков скачайте архив через DVC:

```powershell
dvc pull mlflow-review.zip.dvc
```

Распакуйте `mlflow-review.zip` в отдельную папку. Внутри должны быть
`mlflow.db` и `mlflow-artifacts`. Откройте PowerShell в распакованной
папке с активированным окружением проекта и выполните:

```powershell
mlflow server --host 127.0.0.1 --port 5001 --backend-store-uri sqlite:///mlflow.db --artifacts-destination ./mlflow-artifacts
```

Откройте http://127.0.0.1:5001 и выберите эксперимент
`kinopoisk-genre-classification`. В нём доступны три запуска:
`baseline-count-nb`, `tfidf-logistic-regression` и `tfidf-linear-svc`.

Идентификатор запуска и URI итоговой модели находятся в
[evaluation.json](evaluation.json).

### Конфигурация

В `project.toml` секция `train` содержит пути к данным и параметры итоговой
модели, а секция `inference` — пути к артефакту и отчёту. Путь к модели можно
переопределить переменной `MODEL_PATH`. Пример значения есть в `.env.example`.


## Запуск в Docker

Запустите Docker Desktop и откройте PowerShell в корне проекта. Для скачивания модели потребуется настроенный доступ DVC к хранилищу Backblaze B2.

### 1. Скачайте модель

В активированном окружении Poetry выполните:

```powershell
dvc pull genre-model.dvc
```

DVC восстановит папку `genre-model` с обученным пайплайном. Сервер MLflow для запуска в Docker не требуется.

### 2. Соберите образ

```powershell
docker build -t kinopoisk-genre-api:0.1.0 .
```

### 3. Запустите контейнер

```powershell
docker run --rm --name kinopoisk-api -p 127.0.0.1:8001:8000 --mount "type=bind,source=${PWD}\genre-model,target=/app/genre-model,readonly" kinopoisk-genre-api:0.1.0
```

Папка с моделью подключается в режиме только для чтения. Сервис доступен на порту `8001`. После сообщения `Application startup complete` откройте [документацию API](http://127.0.0.1:8001/docs). В ней можно выполнить `GET /health` и `POST /predict`.

### 4. Выполните smoke-тест

Оставьте контейнер запущенным. Откройте **отдельный терминал** в корне проекта и выполните:

```powershell
python smoke_test.py
```

Скрипт проверяет `/health` и отправляет описание фильма на `/predict`. При успехе он выводит `Smoke test passed`. Адрес в `BASE_URL` скрипта должен совпадать с адресом контейнера, в этом примере `http://127.0.0.1:8001`.

Чтобы остановить контейнер, нажмите **Ctrl+C** в терминале, где выполняется `docker run`.

## Архитектура проекта

```mermaid
flowchart LR
    A["Исходный CSV"] --> B["Общая очистка и фиксированное разбиение"]
    B --> C["Обучение трёх моделей"]
    C --> D["Сравнение по macro-F1 на валидации в MLflow"]
    D --> E["Выбор логистической регрессии и проверка на тесте"]
    E --> F["Артефакт модели в DVC / Backblaze B2"]
    F --> G["FastAPI: /health и /predict"]
    H["Веб-форма"] --> I["Nginx"]
    I --> G
```

Git хранит код, настройки и указатели DVC. DVC хранит версии датасета,
разбиения и артефакта модели. MLflow связывает запуски с параметрами,
метриками, контрольными суммами данных и Git SHA.

Подробнее см. [карточку данных](DATASET_CARD.md),
[карточку модели](MODEL_CARD.md) и [результаты оценки](evaluation.json).

## GitHub Actions

CI запускается для pull request в `main`, обновлений `main` и версионных
тегов. Отчёты pytest и покрытия доступны в артефакте `test-reports`
на странице запуска.

```mermaid
flowchart LR
    A["Установка зависимостей"] --> B["Ruff: код и форматирование"]
    B --> C["Скачивание модели через DVC"]
    C --> D["pytest и покрытие от 80%"]
    D --> E["Сборка Docker-образа"]
    E --> F["Smoke-тест /health и /predict"]
    F --> G["Удаление временного контейнера"]
```

[Успешный запуск CI на main](https://github.com/LukyanovD/kinopoisk-genre-mlops/actions/runs/47369904210)  
Commit SHA: `1eb46fb6abb3b6bf5764f1d86c2ecf42f1e26346`.


