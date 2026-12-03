import requests

# Адрес нашего сервера
url = "http://127.0.0.1:5000/api/login"

# 1. Успешный вход
print("--- 1. УСПЕШНЫЙ ВХОД ---")
payload_success = {"username": "admin", "password": "admin123"}
response = requests.post(url, json=payload_success)

print(f"Статус: {response.status_code}")
print(f"Ответ: {response.text}")
# Выводим Cookie (сервер должен их отдать)
print(f"Cookie (Set-Cookie): {response.headers.get('Set-Cookie')}")


# 2. Ошибка (неверный пароль)
print("\n--- 2. ОШИБКА (НЕВЕРНЫЙ ПАРОЛЬ) ---")
payload_fail = {"username": "admin", "password": "wrong_password"}
response_fail = requests.post(url, json=payload_fail)

print(f"Статус: {response_fail.status_code}")
print(f"Ответ: {response_fail.text}")