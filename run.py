from flask import Flask, render_template, request, jsonify, session
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from models import db, User
from functools import wraps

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


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)