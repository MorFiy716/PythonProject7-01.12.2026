# CRM-система для управления задачами

## 1. Инструкция по установке

1. Клонируйте репозиторий:
   git clone <URL_РЕПОЗИТОРИЯ>
2. Создайте и активируйте виртуальное окружение:
   python -m venv .venv
   .venv\Scripts\activate
3. Установите зависимости:
   pip install -r requirements.txt

## 2. Инструкция по запуску

1. Заполните БД тестовыми данными:
   python seed.py
2. Запустите сервер:
   python run.py
   (Браузер откроется автоматически: http://127.0.0.1:5000/login)

Данные для входа:
- Admin: admin / admin123
- Manager: manager / manager123
- Worker: worker / worker123

## 3. Сборка в .exe

1. Выполните команду:
   pyinstaller --noconfirm --onefile --windowed --add-data "templates;templates" run.py
2. Файл run.exe появится в папке dist/.
3. При первом запуске .exe автоматически создаст и заполнит базу crm.db.

## 4. Архитектурная схема

- run.py — маршруты API, JWT, логика запуска.
- models.py — модели SQLAlchemy (User, Project, Task, Comment).
- repositories/ — слой работы с БД (паттерн Репозиторий).
- templates/ — HTML-шаблоны (base.html, login.html, dashboard.html, admin.html).
- tests/ — тесты PyTest.
- seed.py — скрипт заполнения БД.
- Dockerfile — конфигурация Docker.
- requirements.txt — зависимости проекта.