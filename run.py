from flask import Flask, render_template
from models import db  # Импортируем объект БД из нашего файла моделей

app = Flask(__name__)

# Настройка подключения к базе данных SQLite (файл crm.db)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///crm.db'
# Отключаем отслеживание модификаций для экономии ресурсов
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Инициализируем базу данных с нашим приложением
db.init_app(app)

# Главная страница
@app.route('/')
def hello_world():
    return render_template('index.html')

if __name__ == '__main__':
    # Создаем все таблицы в БД перед запуском сервера (если их еще нет)
    with app.app_context():
        db.create_all()
    app.run(debug=True)