import requests
import json

base_url = "http://127.0.0.1:5000"

def print_response(title, response):
    print(f"\n--- {title} ---")
    print(f"Статус: {response.status_code}")
    try:
        print("Ответ:", json.dumps(response.json(), indent=2, ensure_ascii=False))
    except:
        print("Ответ:", response.text)

# 1. Успешный вход (Получаем токен)
login_data = {"username": "admin", "password": "admin123"}
resp_login = requests.post(f"{base_url}/api/login", json=login_data)
print_response("1. Успешный вход (Получение токена)", resp_login)

# Извлекаем токен из ответа
token = resp_login.json().get('token')

# 2. Ошибка 401 без токена
print("\n--- 2. Запрос без токена (Ожидаем 401) ---")
resp_no_token = requests.get(f"{base_url}/api/tasks")
print(f"Статус: {resp_no_token.status_code}")
print("Ответ:", resp_no_token.json())

# 3. Успешный запрос с токеном
print("\n--- 3. Запрос С токеном (Ожидаем 200) ---")
headers = {"Authorization": f"Bearer {token}"}
resp_with_token = requests.get(f"{base_url}/api/tasks?per_page=2", headers=headers)
print_response("Успешный запрос задач", resp_with_token)