import requests
import json

# Функция для вывода
def print_response(title, response):
    print(f"\n--- {title} ---")
    print(f"URL: {response.url}")
    print(f"Статус: {response.status_code}")
    # Выводим ответ в формате JSON
    try:
        print("Ответ:", json.dumps(response.json(), indent=2, ensure_ascii=False))
    except:
        print("Ответ (текст):", response.text)

base_url = "http://127.0.0.1:5000"

# 1. Логинимся как менеджер, чтобы видеть все задачи
session = requests.Session()
login_data = {"username": "ivan_manager", "password": "manager123"}
session.post(f"{base_url}/api/login", json=login_data)

# 2. Запрос 1: Получаем первую страницу задач (по 5 штук)
resp1 = session.get(f"{base_url}/api/tasks?page=1&per_page=5")
print_response("Страница 1, по 5 задач", resp1)

# 3. Запрос 2: Получаем вторую страницу задач
resp2 = session.get(f"{base_url}/api/tasks?page=2&per_page=5")
print_response("Страница 2, по 5 задач", resp2)

# 4. Запрос 3: Фильтрация по статусу 'done'
resp3 = session.get(f"{base_url}/api/tasks?status=done")
print_response("Фильтр: только выполненные (done)", resp3)

# 5. Запрос 4: Проверка ограничения доступа (логин как worker)
session_worker = requests.Session()
login_worker = {"username": "petr_worker", "password": "worker123"}
session_worker.post(f"{base_url}/api/login", json=login_worker)

resp4 = session_worker.get(f"{base_url}/api/tasks")
print_response("Запрос задач как worker (видит только свои)", resp4)

# 6. Запрос 5: Ошибка 404 (несуществующий URL)
resp5 = session.get(f"{base_url}/api/unknown")
print_response("Ошибка 404 (JSON вместо HTML)", resp5)