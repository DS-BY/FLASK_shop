"""Тесты контроллера заказов: create_order и извлечённые хелперы."""

from controllers.order_controller import (
    _build_order_item,
    _check_stock,
    _load_product,
    _save_order,
    _validate_cart_items,
    create_order,
)
from extensions import db
from models import Product


class TestValidateCartItems:
    """Тесты _validate_cart_items."""

    def test_empty_cart_returns_error(self):
        result = _validate_cart_items([])
        assert result == ({'status': 'error', 'message': 'Корзина пуста'}, 400)

    def test_valid_cart_returns_none(self):
        result = _validate_cart_items([{'product_id': '1', 'quantity': '2'}])
        assert result is None

    def test_missing_product_id_returns_error(self):
        result = _validate_cart_items([{'quantity': '2'}])
        assert result == (
            {'status': 'error', 'message': 'Некорректные данные товара в корзине'},
            400,
        )

    def test_missing_quantity_returns_error(self):
        result = _validate_cart_items([{'product_id': '1'}])
        assert result == (
            {'status': 'error', 'message': 'Некорректные данные товара в корзине'},
            400,
        )

    def test_zero_quantity_returns_error(self):
        result = _validate_cart_items([{'product_id': '1', 'quantity': '0'}])
        assert result == (
            {'status': 'error', 'message': 'Некорректные данные товара в корзине'},
            400,
        )

    def test_negative_quantity_returns_error(self):
        result = _validate_cart_items([{'product_id': '1', 'quantity': '-1'}])
        assert result == (
            {'status': 'error', 'message': 'Некорректные данные товара в корзине'},
            400,
        )

    def test_non_numeric_quantity_returns_error(self):
        result = _validate_cart_items([{'product_id': '1', 'quantity': 'abc'}])
        assert result == (
            {'status': 'error', 'message': 'Некорректные данные товара в корзине'},
            400,
        )


class TestLoadProduct:
    """Тесты _load_product."""

    def test_existing_product_returns_product(self, app):
        with app.app_context():
            product = Product(name='Test', price=100, stock=5)
            db.session.add(product)
            db.session.commit()
            result, error = _load_product(product.id)
            assert error is None
            assert result is not None
            assert result.id == product.id
            assert result.name == 'Test'

    def test_missing_product_returns_404(self, app):
        with app.app_context():
            result, error = _load_product(99999)
            assert result is None
            assert error == ({'status': 'error', 'message': 'Товар с ID 99999 не найден'}, 404)


class TestCheckStock:
    """Тесты _check_stock."""

    def test_enough_stock_returns_none(self, app):
        with app.app_context():
            product = Product(name='Test', price=100, stock=10)
            result = _check_stock(product, 5)
            assert result is None

    def test_insufficient_stock_returns_400(self, app):
        with app.app_context():
            product = Product(name='Test', price=100, stock=2)
            result = _check_stock(product, 5)
            assert result == (
                {
                    'status': 'error',
                    'message': "Недостаточно товара 'Test' на складе",
                },
                400,
            )


class TestBuildOrderItem:
    """Тесты _build_order_item."""

    def test_creates_order_item_and_decrements_stock(self, app):
        with app.app_context():
            product = Product(name='Test', price=100, stock=10)
            order_item, item_total = _build_order_item(product, 3)
            assert order_item.product_id == product.id
            assert order_item.quantity == 3
            assert order_item.price == 100
            assert item_total == 300
            assert product.stock == 7


class TestSaveOrder:
    """Тесты _save_order."""

    def test_saves_order_and_returns_success(self, app, admin_user):
        from models import OrderItem

        with app.app_context():
            order_item = OrderItem(product_id=1, quantity=2, price=100)
            result, status = _save_order(admin_user.id, [order_item], 200)
            assert status == 201
            assert result['status'] == 'success'
            assert 'Заказ №' in result['message']
            assert '200.00 руб.' in result['message']


class TestCreateOrder:
    """Интеграционные тесты create_order."""

    def test_empty_cart_returns_400(self):
        result, status = create_order(1, [])
        assert status == 400
        assert result['status'] == 'error'

    def test_invalid_cart_item_returns_400(self):
        result, status = create_order(1, [{'product_id': 'abc', 'quantity': '2'}])
        assert status == 400
        assert result['status'] == 'error'

    def test_missing_product_returns_404(self, app):
        with app.app_context():
            result, status = create_order(1, [{'product_id': '99999', 'quantity': '1'}])
            assert status == 404
            assert result['status'] == 'error'

    def test_insufficient_stock_returns_400(self, app):
        with app.app_context():
            product = Product(name='Test', price=100, stock=1)
            db.session.add(product)
            db.session.commit()
            result, status = create_order(1, [{'product_id': str(product.id), 'quantity': '2'}])
            assert status == 400
            assert result['status'] == 'error'
