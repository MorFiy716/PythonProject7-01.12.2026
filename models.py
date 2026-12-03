from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

# Создаем объект SQLAlchemy для работы с базой данных
db = SQLAlchemy()


# Модель пользователя (таблица users)
class User(db.Model):
    __tablename__ = 'users'

    # Основные поля
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='worker')  # admin, manager, worker

    # Связи: один пользователь может иметь много проектов, задач и комментариев
    projects = db.relationship('Project', backref='manager', lazy=True)
    tasks = db.relationship('Task', backref='assignee', lazy=True)
    comments = db.relationship('Comment', backref='author', lazy=True)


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