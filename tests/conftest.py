"""Конфигурация и фикстуры для тестов FLASK_shop."""

import os
import sys
import tempfile

import bcrypt
import pytest
from flask import Flask

# Backend-папка — корень импортов (config, extensions, models, auth, app).
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'backend')))

from auth import generate_token

from config import Config
from extensions import cors, db, migrate
from models import User
from views import register_views


def _hash(password: str = 'testpass123') -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')


@pytest.fixture
def app():
    """Flask-приложение с временной SQLite-БД для тестов."""
    db_fd, db_path = tempfile.mkstemp()

    flask_app = Flask(__name__)
    flask_app.config.from_object(Config)
    flask_app.config.update(
        SQLALCHEMY_DATABASE_URI=f'sqlite:///{db_path}',
        TESTING=True,
        UPLOAD_FOLDER=tempfile.mkdtemp(),
    )

    db.init_app(flask_app)
    cors.init_app(flask_app)
    migrate.init_app(flask_app, db)
    register_views(flask_app)

    with flask_app.app_context():
        db.create_all()
        # Создаём тестовых пользователей
        admin = User(
            email='admin@test.com',
            password_hash=_hash('admin12345'),
            role='admin',
        )
        customer = User(
            email='customer@test.com',
            password_hash=_hash('customer123'),
            role='customer',
        )
        db.session.add_all([admin, customer])
        db.session.commit()

    yield flask_app

    os.close(db_fd)
    os.unlink(db_path)


@pytest.fixture
def client(app):
    """Тестовый клиент Flask."""
    return app.test_client()


@pytest.fixture
def admin_user(app):
    """Администратор из тестовой БД."""
    with app.app_context():
        return User.query.filter_by(email='admin@test.com').first()


@pytest.fixture
def customer_user(app):
    """Покупатель из тестовой БД."""
    with app.app_context():
        return User.query.filter_by(email='customer@test.com').first()


@pytest.fixture
def admin_token(app, admin_user):
    """Валидный Bearer-токен для администратора."""
    return generate_token(admin_user.id)


@pytest.fixture
def customer_token(app, customer_user):
    """Валидный Bearer-токен для покупателя."""
    return generate_token(customer_user.id)


@pytest.fixture
def admin_auth_headers(admin_token):
    """Заголовки с токеном администратора."""
    return {'Authorization': f'Bearer {admin_token}'}


@pytest.fixture
def customer_auth_headers(customer_token):
    """Заголовки с токеном покупателя."""
    return {'Authorization': f'Bearer {customer_token}'}
