"""Тесты контроллера товаров: update_product и извлечённые хелперы."""

from decimal import Decimal

from controllers.product_controller import (
    _apply_product_updates,
    _load_product,
    _save_product,
    _validate_product_update_input,
    update_product,
)
from extensions import db
from models import Product


class TestLoadProduct:
    """Тесты _load_product."""

    def test_existing_product_returns_product(self, app):
        """Существующий товар — возвращает объект."""
        with app.app_context():
            product = Product(name='Test', price=100, stock=5)
            db.session.add(product)
            db.session.commit()

            result, error = _load_product(product.id)
            assert error is None
            assert result is not None
            assert result.id == product.id

    def test_missing_product_returns_404(self, app):
        """Несуществующий товар — ошибка 404."""
        with app.app_context():
            result, error = _load_product(99999)
            assert result is None
            assert error == ({'status': 'error', 'message': 'Товар не найден'}, 404)


class TestValidateProductUpdateInput:
    """Тесты _validate_product_update_input."""

    def test_valid_input_returns_cleaned_dict(self):
        """Валидные входные данные — очищенный словарь."""
        validated, error = _validate_product_update_input('Test Product', '100', '5', 'Description')
        assert error is None
        assert validated['name'] == 'Test Product'
        assert validated['price'] == Decimal(100)
        assert validated['stock'] == 5
        assert validated['description'] == 'Description'

    def test_short_name_returns_400(self):
        """Слишком короткое название — ошибка 400."""
        result, error = _validate_product_update_input('ab', '100', '5', 'Description')
        assert error is not None
        assert result == {'status': 'error', 'message': 'Название товара слишком короткое'}
        assert error == 400

    def test_invalid_price_returns_400(self):
        """Некорректная цена — ошибка 400."""
        result, error = _validate_product_update_input('Test Product', 'abc', '5', 'Description')
        assert error is not None
        assert result == {'status': 'error', 'message': 'Цена должна быть положительным числом'}
        assert error == 400

    def test_negative_price_returns_400(self):
        """Отрицательная цена — ошибка 400."""
        result, error = _validate_product_update_input('Test Product', '-10', '5', 'Description')
        assert error is not None
        assert result == {'status': 'error', 'message': 'Цена должна быть положительным числом'}
        assert error == 400

    def test_invalid_stock_returns_400(self):
        """Некорректный остаток — ошибка 400."""
        result, error = _validate_product_update_input('Test Product', '100', 'abc', 'Description')
        assert error is not None
        assert result == {
            'status': 'error',
            'message': 'Остаток должен быть целым неотрицательным числом',
        }
        assert error == 400

    def test_negative_stock_returns_400(self):
        """Отрицательный остаток — ошибка 400."""
        result, error = _validate_product_update_input('Test Product', '100', '-5', 'Description')
        assert error is not None
        assert result == {
            'status': 'error',
            'message': 'Остаток должен быть целым неотрицательным числом',
        }
        assert error == 400

    def test_optional_fields_are_none(self):
        """Опциональные поля, не переданные — None."""
        validated, error = _validate_product_update_input('Test Product', None, None, None)
        assert error is None
        assert validated['name'] == 'Test Product'
        assert validated['price'] is None
        assert validated['stock'] is None
        assert validated['description'] == ''


class TestApplyProductUpdates:
    """Тесты _apply_product_updates."""

    def test_applies_all_fields(self, app):
        """Применяет все валидированные поля к товару."""
        with app.app_context():
            product = Product(name='Old', price=100, stock=10, description='Old desc')
            db.session.add(product)
            db.session.commit()

            validated = {
                'name': 'New Name',
                'price': Decimal(200),
                'stock': 20,
                'description': 'New desc',
            }
            _apply_product_updates(product, validated)

            assert product.name == 'New Name'
            assert product.price == Decimal(200)
            assert product.stock == 20
            assert product.description == 'New desc'

    def test_applies_only_name(self, app):
        """Применяет только название, остальные поля не меняются."""
        with app.app_context():
            product = Product(name='Old', price=100, stock=10, description='Old desc')
            db.session.add(product)
            db.session.commit()

            validated = {
                'name': 'New Name',
                'price': None,
                'stock': None,
                'description': '',
            }
            _apply_product_updates(product, validated)

            assert product.name == 'New Name'
            assert product.price == 100
            assert product.stock == 10
            assert product.description == 'Old desc'


class TestSaveProduct:
    """Тесты _save_product."""

    def test_saves_and_returns_success(self, app, admin_user):
        """Сохраняет товар и возвращает success."""
        with app.app_context():
            product = Product(name='Test', price=100, stock=5)
            db.session.add(product)
            db.session.commit()

            result, status = _save_product(product)

            assert status == 200
            assert result['status'] == 'success'
            assert result['message'] == 'Товар обновлен'
            assert result['product']['id'] == product.id
            assert result['product']['name'] == 'Test'


class TestUpdateProduct:
    """Интеграционные тесты update_product."""

    def test_missing_product_returns_404(self, app):
        """Товар не найден — 404."""
        with app.app_context():
            result, status = update_product(99999, 'Name', '100', '5', 'Desc')
            assert status == 404
            assert result['status'] == 'error'

    def test_short_name_returns_400(self, app):
        """Слишком короткое название — 400."""
        with app.app_context():
            product = Product(name='Existing', price=100, stock=5)
            db.session.add(product)
            db.session.commit()

            result, status = update_product(product.id, 'ab', '100', '5', 'Desc')
            assert status == 400
            assert result['status'] == 'error'

    def test_successful_update(self, app):
        """Успешное обновление товара — 200."""
        with app.app_context():
            product = Product(name='Old', price=100, stock=5, description='Old desc')
            db.session.add(product)
            db.session.commit()

            result, status = update_product(product.id, 'New Name', '200', '10', 'New desc')
            assert status == 200
            assert result['status'] == 'success'
            assert result['product']['name'] == 'New Name'
            assert result['product']['price'] == 200
            assert result['product']['stock'] == 10
            assert result['product']['description'] == 'New desc'

    def test_update_only_name(self, app):
        """Обновление только названия, остальные поля без изменений."""
        with app.app_context():
            product = Product(name='Old', price=100, stock=5, description='Old desc')
            db.session.add(product)
            db.session.commit()

            result, status = update_product(product.id, 'New Name', None, None, None)
            assert status == 200
            assert result['product']['name'] == 'New Name'
            assert result['product']['price'] == 100
            assert result['product']['stock'] == 5
            assert result['product']['description'] == 'Old desc'
