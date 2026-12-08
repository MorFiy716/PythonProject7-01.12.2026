from flask import Flask, render_template, request, jsonify, session
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from models import db, User, Project, Task, Comment
from functools import wraps
import math # Для округления страниц


app = Flask(__name__)
# Секретный ключ нужен для шифрования сессионных cookie
app.config['SECRET_KEY'] = 'super-secret-key-for-crm'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///crm.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

# Настройка менеджера сессий
login_manager = LoginManager()
login_manager.init_app(app)


# Функция, которая говорит Flask-Login, как загружать пользователя из БД по ID
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# --- ДЕКОРАТОР ДЛЯ ПРОВЕРКИ РОЛЕЙ ---
# Этот декоратор проверяет, авторизован ли пользователь и совпадает ли его роль
def role_required(role_name):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Если не авторизован - ошибка 401
            if not current_user.is_authenticated:
                return jsonify({"error": "Неавторизован. Пожалуйста, войдите."}), 401
            # Если роль не совпадает - ошибка 403
            if current_user.role != role_name:
                return jsonify({"error": "Доступ запрещен. Недостаточно прав."}), 403
            return f(*args, **kwargs)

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

    # Проверяем, существует ли пользователь и совпадает ли пароль
    if user and user.check_password(data.get('password')):
        login_user(user)  # Создаем сессию (устанавливаем Cookie)
        return jsonify({"message": f"Успешный вход. Привет, {user.username}!", "role": user.role}), 200

    return jsonify({"error": "Неверный логин или пароль"}), 401


# 3. Выход
@app.route('/api/logout')
@login_required  # Только для авторизованных
def logout():
    logout_user()  # Очищаем сессию
    return jsonify({"message": "Вы вышли из системы"}), 200


# 4. Закрытый маршрут (только для авторизованных)
@app.route('/api/profile')
@login_required
def profile():
    return jsonify({"message": f"Это ваш профиль: {current_user.username}", "role": current_user.role})


# 5. Админский маршрут (только для роли admin)
@app.route('/api/admin/users')
@role_required('admin')
def get_all_users():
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
@login_required
def get_projects():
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
@login_required
def get_tasks():
    # 1. Параметры пагинации
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)

    # 2. Параметры фильтрации (например, ?status=done)
    status_filter = request.args.get('status')

    # Базовый запрос
    query = Task.query

    # 3. Ограничение доступа по ролям
    # Если текущий пользователь - исполнитель (worker), он видит только свои задачи
    if current_user.role == 'worker':
        query = query.filter(Task.assignee_id == current_user.id)

    # Применяем фильтр по статусу, если он передан
    if status_filter:
        query = query.filter(Task.status == status_filter)

    # Выполняем запрос с пагинацией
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
@login_required
def update_task_status(task_id):
    task = Task.query.get(task_id)
    if not task:
        return jsonify({"error": "Задача не найдена"}), 404

    # Проверка прав: исполнитель может менять только свои задачи
    if current_user.role == 'worker' and task.assignee_id != current_user.id:
        return jsonify({"error": "Вы не можете менять чужую задачу"}), 403

    data = request.get_json()
    if 'status' in data:
        task.status = data['status']
        db.session.commit()
        return jsonify({"message": "Статус обновлен", "new_status": task.status}), 200

    return jsonify({"error": "Не передан новый статус"}), 400

# --- Маршруты для отображения страниц D05---
@app.route('/login')
def login_page():
    return render_template('login.html')

@app.route('/dashboard')
@login_required
def dashboard_page():
    return render_template('dashboard.html')

@app.route('/admin')
@login_required
def admin_page():
    return render_template('admin.html')
# -------------------------------------------

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)