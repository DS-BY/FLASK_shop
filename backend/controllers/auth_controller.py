# pyright: reportCallIssue=false
import re

import bcrypt

from decorators import generate_token
from extensions import db
from models import User

# Правила валидации, зеркалящие клиентскую проверку в frontend/app.js
EMAIL_REGEX = r'^[^\s@]+@[^\s@]+\.[^\s@]+$'
MIN_PASSWORD_LENGTH = 6


def _validate_credentials(email, password):
    """Общая серверная валидация email и пароля.

    Возвращает (payload, status) при ошибке, иначе None.
    """
    email = (email or '').strip()
    password = password or ''

    if not email or not password:
        return {'status': 'error', 'message': 'Email и пароль обязательны'}, 400

    if not re.match(EMAIL_REGEX, email):
        return {'status': 'error', 'message': 'Некорректный формат Email'}, 400

    if len(password) < MIN_PASSWORD_LENGTH:
        return {
            'status': 'error',
            'message': f'Пароль должен быть минимум {MIN_PASSWORD_LENGTH} символов',
        }, 400

    return None


def register_user(email, password):
    email = (email or '').strip()
    password = password or ''

    error = _validate_credentials(email, password)
    if error:
        return error

    if User.query.filter_by(email=email).first():
        return {'status': 'error', 'message': 'Этот email уже зарегистрирован'}, 400

    hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    user = User(email=email, password_hash=hashed)
    db.session.add(user)
    db.session.commit()

    return {'status': 'success', 'message': 'Вы успешно зарегистрировались!'}, 201


def login_user(email, password):
    email = (email or '').strip()
    password = password or ''

    error = _validate_credentials(email, password)
    if error:
        return error

    user = User.query.filter_by(email=email).first()
    if user and bcrypt.checkpw(password.encode('utf-8'), user.password_hash.encode('utf-8')):
        return {
            'status': 'success',
            'message': 'Вход выполнен успешно!',
            'token': generate_token(user.id),
            'user': {'id': user.id, 'email': user.email, 'role': user.role},
        }, 200

    return {'status': 'error', 'message': 'Неверный email или пароль'}, 401
