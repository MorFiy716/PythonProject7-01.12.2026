from run import app
from models import db, User, Project, Task

def show_data():
    with app.app_context():
        print("--- СПИСОК ТАБЛИЦ ---")
        # Получаем список всех таблиц в базе
        inspector = db.inspect(db.engine)
        tables = inspector.get_table_names()
        for table in tables:
            print(f"Таблица: {table}")

        print("\n--- ДАННЫЕ ИЗ ТАБЛИЦЫ users ---")
        users = User.query.all()
        for u in users:
            print(f"ID: {u.id}, Логин: {u.username}, Роль: {u.role}")

        print("\n--- ДАННЫЕ ИЗ ТАБЛИЦЫ tasks ---")
        tasks = Task.query.all()
        for t in tasks:
            print(f"ID: {t.id}, Задача: {t.title}, Статус: {t.status}, Исполнитель: {t.assignee.username}")

if __name__ == '__main__':
    show_data()