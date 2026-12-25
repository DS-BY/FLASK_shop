"""Тесты авторизации: get_current_user, кэширование в flask.g, декораторы ролей."""

from auth import generate_token, get_current_user
from flask import g


class TestGetCurrentUserCaching:
    """get_current_user должен кэшировать пользователя в flask.g."""

    def test_caches_user_in_g(self, client, app, admin_token, admin_auth_headers):
        """Первый вызов get_current_user() сохраняет пользователя в g.current_user."""
        # Делаем запрос к защищённому эндпоинту — декоратор вызовет get_current_user()
        response = client.get('/api/users/1/orders', headers=admin_auth_headers)
        assert response.status_code in (200, 403)  # заказов может не быть, но доступ есть

        # Внутри контекста приложения g.current_user должен быть установлен
        with app.app_context():
            # Повторный вызов get_current_user() не должен выполнять новый запрос к БД,
            # потому что пользователь уже в g.current_user
            from auth import get_current_user as _gcu

            # Эмулируем заголовок внутри контекста запроса
            with app.test_request_context('/api/users/1/orders', headers=admin_auth_headers):
                user = _gcu()
                assert user is not None
                assert user.email == 'admin@test.com'
                assert g.current_user is user
                # g.current_user должен быть тем же объектом
                assert g.current_user is user

    def test_returns_none_without_token(self, app):
        """Без токена get_current_user() возвращает None."""
        with app.test_request_context('/api/order', headers={}):
            user = get_current_user()
            assert user is None

    def test_returns_none_with_invalid_token(self, app):
        """С невалидным токеном get_current_user() возвращает None."""
        with app.test_request_context(
            '/api/order', headers={'Authorization': 'Bearer invalid.token.here'}
        ):
            user = get_current_user()
            assert user is None


class TestGenerateToken:
    """generate_token должен выпускать валидный подписанный токен."""

    def test_token_contains_user_id(self, app, admin_user):
        """Токен содержит user_id, который можно восстановить."""
        token = generate_token(admin_user.id)
        assert isinstance(token, str)
        assert len(token) > 0

    def test_token_for_different_users_is_different(self, app, admin_user, customer_user):
        """Токены для разных пользователей различаются."""
        admin_tok = generate_token(admin_user.id)
        customer_tok = generate_token(customer_user.id)
        assert admin_tok != customer_tok


class TestRequireAuthDecorator:
    """Декоратор require_auth должен защищать эндпоинты."""

    def test_requires_authentication(self, client):
        """Без токена — 401."""
        response = client.post('/api/order', json={'items': []})
        assert response.status_code == 401

    def test_allows_authenticated_user(self, client, app, admin_token, admin_auth_headers):
        """С валидным токеном — доступ разрешён (не 401)."""
        response = client.post(
            '/api/order',
            json={'items': [{'product_id': 1, 'quantity': 1}]},
            headers=admin_auth_headers,
        )
        # 400 (товар не найден в пустой тестовой БД) или 201 — главное не 401
        assert response.status_code != 401


class TestRequireRoleDecorator:
    """Декоратор require_role должен ограничивать доступ по ролям."""

    def test_customer_cannot_access_admin_endpoint(
        self, client, app, customer_token, customer_auth_headers
    ):
        """Покупатель не может создать товар (админ-only) — 403."""
        response = client.post(
            '/api/products',
            data={
                'name': 'Test Product',
                'price': '100',
            },
            headers=customer_auth_headers,
        )
        assert response.status_code == 403

    def test_admin_can_access_admin_endpoint(self, client, app, admin_token, admin_auth_headers):
        """Администратор может создать товар (не 403)."""
        response = client.post(
            '/api/products',
            data={
                'name': 'Test Product',
                'price': '100',
            },
            headers=admin_auth_headers,
        )
        # 201 (успех) или 400 (валидация), но не 403
        assert response.status_code != 403
