from run import app
from models import db, User, Project, Task, Comment
from datetime import datetime, timedelta


def seed_data():
    # Работаем внутри контекста приложения, чтобы SQLAlchemy знала о подключении
    with app.app_context():
        # Пересоздаем таблицы с нуля (удаляем старые, если были)
        db.drop_all()
        db.create_all()

        # 1. Создаем пользователей с разными ролями и ХЭШИРОВАННЫМИ паролями
        admin = User(username='admin', role='admin')
        admin.set_password('admin123')

        manager1 = User(username='ivan_manager', role='manager')
        manager1.set_password('manager123')

        manager2 = User(username='anna_manager', role='manager')
        manager2.set_password('manager123')

        worker1 = User(username='petr_worker', role='worker')
        worker1.set_password('worker123')

        worker2 = User(username='olga_worker', role='worker')
        worker2.set_password('worker123')

        # Добавляем всех пользователей в сессию и сохраняем в БД
        db.session.add_all([admin, manager1, manager2, worker1, worker2])
        db.session.commit()

        # 2. Создаем проекты (привязываем к менеджерам)
        project1 = Project(name='Разработка CRM', description='Создание системы управления', manager_id=manager1.id)
        project2 = Project(name='Маркетинг', description='Реклама продукта', manager_id=manager2.id)

        db.session.add_all([project1, project2])
        db.session.commit()

        # 3. Создаем задачи (привязываем к проектам и исполнителям)
        # Устанавливаем дедлайны на будущее
        task1 = Task(title='Спроектировать БД', status='done',
                     deadline=datetime.utcnow() + timedelta(days=1),
                     project_id=project1.id, assignee_id=worker1.id)

        task2 = Task(title='Написать API', status='in_progress',
                     deadline=datetime.utcnow() + timedelta(days=3),
                     project_id=project1.id, assignee_id=worker2.id)

        task3 = Task(title='Подготовить баннеры', status='todo',
                     deadline=datetime.utcnow() + timedelta(days=5),
                     project_id=project2.id, assignee_id=worker1.id)

        db.session.add_all([task1, task2, task3])
        db.session.commit()

        # 4. Создаем комментарии (привязываем к задачам и авторам)
        comment1 = Comment(text='БД готова, проверьте', task_id=task1.id, author_id=worker1.id)
        comment2 = Comment(text='Отлично, продолжаем', task_id=task1.id, author_id=manager1.id)

        db.session.add_all([comment1, comment2])
        db.session.commit()

        # Выводим сообщение об успехе в консоль
        print("База данных успешно заполнена тестовыми данными!")


if __name__ == '__main__':
    seed_data()