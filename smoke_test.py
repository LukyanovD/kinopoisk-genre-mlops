import json
from urllib.request import Request, urlopen


BASE_URL = "http://127.0.0.1:8001"

with urlopen(f"{BASE_URL}/health", timeout=10) as response:
    health = json.load(response)

assert health["status"] == "ok"

body = json.dumps({
    "description": "Экипаж космического корабля получает сигнал с далёкой планеты."
}).encode("utf-8")

request = Request(
    f"{BASE_URL}/predict",
    data=body,
    headers={"Content-Type": "application/json"},
    method="POST",
)

with urlopen(request, timeout=10) as response:
    prediction = json.load(response)

assert prediction["genre"] in {
    "драма", "триллер", "боевик", "фантастика", "мультфильм"
}
assert prediction["model_version"] == health["model_version"]

print("Smoke test passed")
print("Жанр:", prediction["genre"])
print("Версия модели:", prediction["model_version"])