from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin  # Добавляем для интеграции с Flask-Login

db = SQLAlchemy()


# Наследуемся от UserMixin, чтобы Flask-Login понимал, что это пользователь
class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)  # Увеличили длину под хэш
    role = db.Column(db.String(20), nullable=False, default='worker')

    projects = db.relationship('Project', backref='manager', lazy=True)
    tasks = db.relationship('Task', backref='assignee', lazy=True)
    comments = db.relationship('Comment', backref='author', lazy=True)

    # Метод для установки пароля (хэширует его)
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    # Метод для проверки пароля при входе
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


# Модель проекта (таблица projects)
class Project(db.Model):
    __tablename__ = 'projects'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=True)

    # Внешний ключ на менеджера, создавшего проект
    manager_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)

    # Связь: в одном проекте может быть много задач
    tasks = db.relationship('Task', backref='project', lazy=True)


# Модель задачи (таблица tasks)
class Task(db.Model):
    __tablename__ = 'tasks'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), default='todo')  # todo, in_progress, done
    deadline = db.Column(db.DateTime, nullable=True)

    # Внешние ключи: к какому проекту относится и кто исполнитель
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=False)
    assignee_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)

    # Связь: у одной задачи может быть много комментариев
    comments = db.relationship('Comment', backref='task', lazy=True)


# Модель комментария (таблица comments)
class Comment(db.Model):
    __tablename__ = 'comments'

    id = db.Column(db.Integer, primary_key=True)
    text = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Внешние ключи: к какой задаче относится и кто автор
    task_id = db.Column(db.Integer, db.ForeignKey('tasks.id'), nullable=False)
    author_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)