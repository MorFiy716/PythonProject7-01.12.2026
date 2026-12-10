import pytest
from unittest.mock import patch, MagicMock
from run import app, User, Task


# --- НАСТРОЙКА ТЕСТОВОГО КЛИЕНТА ---
@pytest.fixture
def client():
    app.config['TESTING'] = True
    # Добавляем app.app_context() для работы с БД
    with app.app_context():
        with app.test_client() as client:
            yield client


# --- ТЕСТ 1: Неудачный вход (неверный пароль) ---
@patch('run.User.query')
def test_login_wrong_password(mock_query, client):
    mock_query.filter_by.return_value.first.return_value = None
    response = client.post('/api/login', json={'username': 'test', 'password': 'wrong'})
    assert response.status_code == 401
    assert b"error" in response.data


# --- ТЕСТ 2: Успешный вход (с моком пользователя) ---
@patch('run.User.query')
def test_login_success(mock_query, client):
    mock_user = MagicMock()
    mock_user.id = 1
    mock_user.username = 'test'
    mock_user.role = 'worker'
    mock_user.check_password.return_value = True
    mock_query.filter_by.return_value.first.return_value = mock_user

    response = client.post('/api/login', json={'username': 'test', 'password': 'correct'})
    assert response.status_code == 200
    assert 'token' in response.json


# --- ТЕСТ 3: Доступ без токена (Ошибка 401) ---
def test_access_without_token(client):
    response = client.get('/api/tasks')
    assert response.status_code == 401
    assert b"error" in response.data


# --- ТЕСТ 4: Проверка обработки ошибок (404) ---
def test_404_error(client):
    response = client.get('/api/non-existent-route')
    assert response.status_code == 404
    assert response.json['error'] == "Ресурс не найден (404)"


# --- ТЕСТ 5: Регистрация с пустыми полями ---
def test_register_empty_fields(client):
    response = client.post('/api/register', json={})
    assert response.status_code == 400
    assert b"error" in response.data