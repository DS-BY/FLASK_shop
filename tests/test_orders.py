"""Тесты заказов: create_order использует g.current_user, без дублирующих запросов к БД."""

from unittest.mock import patch

from models import User


class TestCreateOrder:
    """POST /api/order должен читать пользователя из g.current_user."""

    def test_requires_authentication(self, client):
        """Без токена — 401."""
        response = client.post('/api/order', json={'items': []})
        assert response.status_code == 401

    def test_creates_order_for_authenticated_user(
        self, client, app, admin_token, admin_auth_headers
    ):
        """С валидным токеном заказ создаётся (не 401, не 403)."""
        response = client.post(
            '/api/order',
            json={'items': [{'product_id': 1, 'quantity': 1}]},
            headers=admin_auth_headers,
        )
        data = response.get_json()
        assert response.status_code != 401
        assert response.status_code != 403
        # Товар с id=1 не существует в тестовой БД — ожидаем 404
        assert response.status_code == 404
        assert data['status'] == 'error'

    def test_uses_g_current_user_without_duplicate_db_lookup(
        self, client, app, admin_token, admin_auth_headers
    ):
        """
        create_order() должен читать пользователя из g.current_user,
        а не Performing второй запрос к БД.

        Мы подменяем db.session.get так, чтобы при втором вызове упасть с исключением.
        Если create_order() вызовет get_current_user() повторно — исключение сработает.
        """
        from extensions import db

        original_get = db.session.get
        call_count = {'n': 0}

        def counting_get(model, ident):
            # Считаем только запросы к таблице User — для Product допустимы повторные вызовы
            if model is User:
                call_count['n'] += 1
                if call_count['n'] > 1:
                    raise AssertionError(
                        'db.session.get(User, ...) вызван более одного раза — '
                        'g.current_user не используется!'
                    )
            return original_get(model, ident)

        with patch.object(db.session, 'get', side_effect=counting_get):
            response = client.post(
                '/api/order',
                json={'items': [{'product_id': 1, 'quantity': 1}]},
                headers=admin_auth_headers,
            )
        # Декоратор require_auth вызывает get_current_user() один раз (db.session.get — 1 раз).
        # create_order() читает g.current_user — db.session.get не вызывается повторно.
        assert call_count['n'] == 1
        assert response.status_code == 404  # товара нет в тестовой БД


class TestGetUserOrders:
    """GET /api/users/<id>/orders — доступ к своим и чужим заказам."""

    def test_customer_can_see_own_orders(
        self, client, app, customer_token, customer_auth_headers, customer_user
    ):
        """Покупатель видит свои заказы — 200."""
        response = client.get(
            f'/api/users/{customer_user.id}/orders',
            headers=customer_auth_headers,
        )
        assert response.status_code == 200

    def test_customer_cannot_see_another_users_orders(
        self, client, app, customer_token, customer_auth_headers, admin_user
    ):
        """Покупатель не видит заказы администратора — 403."""
        response = client.get(
            f'/api/users/{admin_user.id}/orders',
            headers=customer_auth_headers,
        )
        assert response.status_code == 403

    def test_admin_can_see_any_users_orders(
        self, client, app, admin_token, admin_auth_headers, customer_user
    ):
        """Администратор видит заказы любого пользователя — 200."""
        response = client.get(
            f'/api/users/{customer_user.id}/orders',
            headers=admin_auth_headers,
        )
        assert response.status_code == 200
