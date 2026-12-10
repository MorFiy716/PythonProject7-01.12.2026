from flask import Flask, render_template, request, jsonify
from models import db, User, Project, Task
from repositories.task_repo import TaskRepository
from functools import wraps
import jwt
import datetime
import threading
import time
import logging
import webbrowser
from threading import Timer
import sys
import os

# --- НАСТРОЙКА ЛОГИРОВАНИЯ ---
logging.basicConfig(
    filename='app.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    encoding='utf-8'
)

# --- ФОНОВАЯ ОТПРАВКА УВЕДОМЛЕНИЙ ---
def send_notification_async(task_title, new_status):

    def worker():
        # Имитируем долгую работу (например, отправку Email)
        time.sleep(2)
        log_message = f"[УВЕДОМЛЕНИЕ] Задача '{task_title}' изменила статус на '{new_status}'"
        print(log_message)
        # Записываем в файл, чтобы можно было сделать скриншот логов
        with open("notifications.log", "a", encoding="utf-8") as f:
            f.write(log_message + "\n")

    thread = threading.Thread(target=worker)
    thread.start()


# --- НАСТРОЙКА ПУТЕЙ ДЛЯ PYINSTALLER ---
if getattr(sys, 'frozen', False):
    # Если мы запущены как .exe
    template_folder = os.path.join(sys._MEIPASS, 'templates')
    static_folder = os.path.join(sys._MEIPASS, 'static')
    app = Flask(__name__, template_folder=template_folder, static_folder=static_folder)

    # База данных создается РЯДОМ с .exe файлом
    db_path = os.path.join(os.path.dirname(sys.executable), 'crm.db')
    app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{db_path}'
else:
    # Если мы запущены как обычный Python-скрипт
    app = Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///crm.db'

# Общие настройки для обоих режимов
app.config['SECRET_KEY'] = 'super-secret-key-for-crm'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

# --- ДЕКОРАТОР ДЛЯ ПРОВЕРКИ JWT-ТОКЕНА ---
def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        # Ищем токен в заголовке Authorization: Bearer <token>
        if 'Authorization' in request.headers:
            auth_header = request.headers['Authorization']
            if auth_header.startswith('Bearer '):
                token = auth_header.split(" ")[1]

        if not token:
            return jsonify({'error': 'Токен отсутствует. Доступ запрещен.'}), 401

        try:
            # Расшифровываем токен
            data = jwt.decode(token, app.config['SECRET_KEY'], algorithms=["HS256"])
            current_user = User.query.get(data['user_id'])
            if not current_user:
                return jsonify({'error': 'Пользователь не найден'}), 401
        except jwt.ExpiredSignatureError:
            return jsonify({'error': 'Токен истек. Войдите снова.'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'error': 'Неверный токен.'}), 401

        # Передаем пользователя в функцию
        return f(current_user, *args, **kwargs)
    return decorated

# --- ДЕКОРАТОР ДЛЯ ПРОВЕРКИ РОЛЕЙ (JWT) ---
def role_required(role_name):
    def decorator(f):
        @wraps(f)
        def decorated_function(current_user, *args, **kwargs):
            if current_user.role != role_name:
                return jsonify({"error": "Доступ запрещен. Недостаточно прав."}), 403
            return f(current_user, *args, **kwargs)
        return decorated_function
    return decorator

# --- МАРШРУТЫ ---

@app.route('/')
def hello_world():
    return render_template('index.html')


# 1. Регистрация (для теста создадим пользователя через API)
@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    if not data or not data.get('username') or not data.get('password'):
        return jsonify({"error": "Нужны username и password"}), 400

    if User.query.filter_by(username=data['username']).first():
        return jsonify({"error": "Пользователь уже существует"}), 400

    user = User(username=data['username'], role=data.get('role', 'worker'))
    user.set_password(data['password'])  # Хэшируем пароль
    db.session.add(user)
    db.session.commit()
    return jsonify({"message": "Пользователь создан"}), 201


# 2. Вход (Логин)
@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    user = User.query.filter_by(username=data.get('username')).first()

    if user and user.check_password(data.get('password')):
        # Генерируем JWT-токен (живет 2 часа)
        token = jwt.encode({
            'user_id': user.id,
            'role': user.role,
            'exp': datetime.datetime.utcnow() + datetime.timedelta(hours=2)
        }, app.config['SECRET_KEY'], algorithm="HS256")

        logging.info(f"Успешный вход пользователя: {user.username}")

        return jsonify({"token": token, "role": user.role}), 200

    logging.warning(f"Неудачная попытка входа с логином: {data.get('username')}")

    return jsonify({"error": "Неверный логин или пароль"}), 401


# 5. Админский маршрут (только для роли admin)
@app.route('/api/admin/users')
@token_required
@role_required('admin')
def get_all_users(current_user):
    users = User.query.all()
    return jsonify([{"id": u.id, "username": u.username, "role": u.role} for u in users])

# --- Обработчик ошибок (JSON вместо HTML) ---
@app.errorhandler(404)
def not_found_error(error):
    return jsonify({"error": "Ресурс не найден (404)"}), 404


@app.errorhandler(500)
def internal_error(error):
    return jsonify({"error": "Внутренняя ошибка сервера (500)"}), 500


# --- API ДЛЯ ПРОЕКТОВ С ПАГИНАЦИЕЙ ---
@app.route('/api/projects', methods=['GET'])
@token_required
def get_projects(current_user):
    # Получаем номер страницы из URL (по умолчанию 1)
    page = request.args.get('page', 1, type=int)
    # Получаем количество элементов на странице (по умолчанию 10)
    per_page = request.args.get('per_page', 10, type=int)

    # Используем встроенную пагинацию SQLAlchemy
    pagination = Project.query.paginate(page=page, per_page=per_page, error_out=False)

    projects = []
    for project in pagination.items:
        projects.append({
            "id": project.id,
            "name": project.name,
            "description": project.description,
            "manager_id": project.manager_id
        })

    return jsonify({
        "data": projects,
        "meta": {
            "page": page,
            "per_page": per_page,
            "total": pagination.total,
            "pages": pagination.pages
        }
    }), 200


# --- API для задач с фильтрацией и пагинацией ---
@app.route('/api/tasks', methods=['GET'])
@token_required
def get_tasks(current_user):
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    status_filter = request.args.get('status')

    # Определяем, чьи задачи показывать
    assignee_filter = current_user.id if current_user.role == 'worker' else None

    # ОБРАЩАЕМСЯ К РЕПОЗИТОРИЮ, А НЕ К МОДЕЛИ НАПРЯМУЮ
    query = TaskRepository.get_all_filtered(status=status_filter, assignee_id=assignee_filter)

    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    tasks = []
    for task in pagination.items:
        tasks.append({
            "id": task.id,
            "title": task.title,
            "status": task.status,
            "deadline": task.deadline.isoformat() if task.deadline else None,
            "project_id": task.project_id,
            "assignee_id": task.assignee_id
        })

    return jsonify({
        "data": tasks,
        "meta": {
            "page": page,
            "per_page": per_page,
            "total": pagination.total,
            "pages": pagination.pages
        }
    }), 200


# API для обновления статуса задачи (нужно для Drag-and-Drop)
@app.route('/api/tasks/<int:task_id>', methods=['PUT'])
@token_required
def update_task_status(current_user, task_id):
    # ИСПОЛЬЗУЕМ РЕПОЗИТОРИЙ
    task = TaskRepository.get_by_id(task_id)
    if not task:
        return jsonify({"error": "Задача не найдена"}), 404

    if current_user.role == 'worker' and task.assignee_id != current_user.id:
        return jsonify({"error": "Вы не можете менять чужую задачу"}), 403

    data = request.get_json()
    if 'status' in data:
        # ИСПОЛЬЗУЕМ РЕПОЗИТОРИЙ ДЛЯ ОБНОВЛЕНИЯ
        TaskRepository.update_status(task, data['status'])

        logging.info(f"Задача '{task.title}' (ID: {task.id}) изменена на статус: {task.status}")

        # ЗАПУСКАЕМ УВЕДОМЛЕНИЕ В ФОНЕ (не блокирует ответ)
        send_notification_async(task.title, task.status)

        return jsonify({"message": "Статус обновлен", "new_status": task.status}), 200

    return jsonify({"error": "Не передан новый статус"}), 400


# --- ИИ-АССИСТЕНТ ---
@app.route('/api/ai-advice', methods=['GET'])
@token_required
def get_ai_advice(current_user):
    # 1. Собираем задачи пользователя в работе
    query = TaskRepository.get_all_filtered(status='in_progress', assignee_id=current_user.id)
    tasks = query.all()

    if not tasks:
        return jsonify({
                           "advice": "У вас нет активных задач в работе."}), 200

    # 2. Имитация работы нейросети (анализ приоритетов)
    # В реальности здесь был бы вызов API LLM (например, OpenAI или локальной Ollama)
    task_titles = [t.title for t in tasks]
    # Простая логика: советуем начать с той, у которой есть дедлайн, иначе с первой

    # Формируем красивый ответ
    advice_text = f"Привет, {current_user.username}! Я проанализировал твои {len(tasks)} активные задачи.\n\n"
    advice_text += "Мой совет: начни день с задачи «" + task_titles[0] + "», так как она требует концентрации. "
    if len(tasks) > 1:
        advice_text += f"После неё переключись на «{task_titles[1]}». "
    advice_text += "\n\nНе забывай делать перерывы каждые 45 минут!"

    return jsonify({"advice": advice_text, "tasks_analyzed": len(tasks)}), 200

@app.route('/api/shutdown', methods=['POST'])
def shutdown():
    # Эта функция завершит работу сервера
    os._exit(0)


# --- Маршруты для отображения страниц D05---
@app.route('/login')
def login_page():
    return render_template('login.html')

@app.route('/dashboard')
def dashboard_page():
    return render_template('dashboard.html')

@app.route('/admin')
def admin_page():
    return render_template('admin.html')
# -------------------------------------------

# --- ФУНКЦИЯ АВТОМАТИЧЕСКОГО НАПОЛНЕНИЯ БАЗЫ (ДЛЯ .EXE) ---
def init_db():
    """Создает таблицы и наполняет БД тестовыми данными, если она пуста"""
    with app.app_context():
        db.create_all()

        # Проверяем, есть ли уже пользователи
        if not User.query.first():
            print("База данных пуста. Создаем тестовые данные...")

            # Создаем пользователей
            admin = User(username='admin', role='admin')
            admin.set_password('admin123')

            manager = User(username='manager', role='manager')
            manager.set_password('manager123')

            worker = User(username='worker', role='worker')
            worker.set_password('worker123')

            db.session.add_all([admin, manager, worker])
            db.session.commit()

            # Создаем проект
            project = Project(name='Тестовый проект', description='Для демонстрации', manager_id=manager.id)
            db.session.add(project)
            db.session.commit()

            # Создаем задачи
            task1 = Task(title='Спроектировать БД', status='done', project_id=project.id, assignee_id=worker.id)
            task2 = Task(title='Написать API', status='in_progress', project_id=project.id, assignee_id=worker.id)
            task3 = Task(title='Сделать верстку', status='todo', project_id=project.id, assignee_id=worker.id)
            db.session.add_all([task1, task2, task3])
            db.session.commit()

            print("Тестовые данные успешно созданы!")
        else:
            print("База данных уже содержит данные.")


if __name__ == '__main__':
    # 1. Инициализируем базу данных (создаем таблицы и тестовые данные, если нужно)
    init_db()


    # 2. Функция для открытия браузера
    def open_browser():
        webbrowser.open_new('http://127.0.0.1:5000/login')


    # 3. Запускаем таймер (через 1.5 секунды откроется браузер)
    Timer(1.5, open_browser).start()

    # 4. Запускаем сервер
    app.run(debug=False, host='0.0.0.0', port=5000)