import requests

url = "http://127.0.0.1:5000/api/register"
payload = {"username": "admin", "password": "admin123", "role": "admin"}

response = requests.post(url, json=payload)
print("Статус:", response.status_code)
print("Ответ:", response.json())