"""Авторизация: подписанные токены и декораторы для защиты API по ролям."""

from functools import wraps

from flask import g, jsonify, request
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from config import Config
from extensions import db
from models import User


def _serializer():
    return URLSafeTimedSerializer(Config.SECRET_KEY, salt='auth-token')


def generate_token(user_id):
    """Выпускает подписанный токен, по которому можно восстановить user_id."""
    return _serializer().dumps({'user_id': user_id})


def get_current_user():
    """Возвращает текущего пользователя по заголовку Authorization или None.

    Пользователь кэшируется в flask.g на время запроса, чтобы избежать
    повторных запросов к базе данных при многократных вызовах.
    """
    if getattr(g, 'current_user', None) is not None:
        return g.current_user

    auth_header = request.headers.get('Authorization', '')
    if not auth_header.startswith('Bearer '):
        return None

    token = auth_header[len('Bearer ') :].strip()
    if not token:
        return None

    try:
        data = _serializer().loads(token, max_age=Config.TOKEN_MAX_AGE)
    except (BadSignature, SignatureExpired):
        return None

    user_id = data.get('user_id')
    if not user_id:
        return None

    current_user = db.session.get(User, user_id)
    g.current_user = current_user
    return current_user


def require_role(*roles):
    """Декоратор-фабрика: требует авторизацию и наличие одной из указанных ролей.

    Если роли не переданы — проверяется только факт авторизации (любая роль).
    """

    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            user = get_current_user()
            if user is None:
                return jsonify({'status': 'error', 'message': 'Требуется авторизация'}), 401
            if roles and user.role not in roles:
                return jsonify({'status': 'error', 'message': 'Недостаточно прав'}), 403
            return view(*args, **kwargs)

        return wrapped

    return decorator


def require_auth(view):
    """Декоратор: требует авторизацию пользователем любой роли."""
    return require_role()(view)
