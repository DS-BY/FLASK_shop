# Pyright/Pylance: конструкторы моделей SQLAlchemy создаются динамически,
# поэтому анализатор не видит их kwargs (ложные reportCallIssue).
# pyright: reportCallIssue=false
import os
from decimal import Decimal, InvalidOperation
from typing import Any
from uuid import uuid4

from werkzeug.utils import secure_filename

from config import Config
from extensions import db
from models import Product
from utils import allowed_file, uploads_url


def _to_dict(product: Product) -> dict[str, Any]:
    return {
        'id': product.id,
        'name': product.name,
        'price': product.price,
        'image': product.image,
        'stock': product.stock,
        'description': product.description,
    }


def list_products():
    products = Product.query.order_by(Product.id).all()
    return [_to_dict(p) for p in products], 200


def add_product(name, price_raw, stock_raw, description, image_file):
    name = (name or '').strip()
    description = (description or '').strip()

    if not name or not price_raw:
        return {'status': 'error', 'message': 'Название и цена товара обязательны'}, 400
    if len(name) < 3:
        return {'status': 'error', 'message': 'Название товара слишком короткое'}, 400

    try:
        price = Decimal(str(price_raw))
        if price <= 0:
            raise ValueError
    except (TypeError, ValueError, InvalidOperation):
        return {'status': 'error', 'message': 'Цена должна быть положительным числом'}, 400

    try:
        stock = int(stock_raw or 10)
        if stock < 0:
            raise ValueError
    except (TypeError, ValueError):
        return {
            'status': 'error',
            'message': 'Остаток должен быть целым неотрицательным числом',
        }, 400

    image_url = Config.DEFAULT_PRODUCT_IMAGE
    if image_file and image_file.filename:
        original_name = image_file.filename or ''
        if allowed_file(original_name):
            filename = f'{uuid4().hex}_{secure_filename(original_name)}'
            image_file.save(os.path.join(Config.UPLOAD_FOLDER, filename))
            image_url = uploads_url(filename)

    product = Product(name=name, price=price, image=image_url, description=description, stock=stock)
    db.session.add(product)
    db.session.commit()

    return {'status': 'success', 'message': 'Товар успешно добавлен', 'id': product.id}, 201


def _load_product(product_id):
    """Загрузка товара из БД. Возвращает (product, None) или (None, error_tuple)."""
    product = db.session.get(Product, product_id)
    if not product:
        return None, ({'status': 'error', 'message': 'Товар не найден'}, 404)
    return product, None


def _validate_product_update_input(name, price_raw, stock_raw, description):
    """Валидация и очистка входных данных обновления товара."""
    name = (name or '').strip()
    description = (description or '').strip()

    if name and len(name) < 3:
        return {'status': 'error', 'message': 'Название товара слишком короткое'}, 400

    price = None
    if price_raw is not None:
        try:
            price = Decimal(str(price_raw))
            if price <= 0:
                raise ValueError
        except (TypeError, ValueError, InvalidOperation):
            return {'status': 'error', 'message': 'Цена должна быть положительным числом'}, 400

    stock = None
    if stock_raw is not None:
        try:
            stock = int(stock_raw)
            if stock < 0:
                raise ValueError
        except (TypeError, ValueError):
            return {
                'status': 'error',
                'message': 'Остаток должен быть целым неотрицательным числом',
            }, 400

    return {
        'name': name,
        'price': price,
        'stock': stock,
        'description': description,
    }, None


def _apply_product_updates(product, validated):
    """Применение валидированных полей к модели товара."""
    name = validated['name']
    price = validated['price']
    stock = validated['stock']
    description = validated['description']

    if name:
        product.name = name

    if price is not None:
        product.price = price

    if stock is not None:
        product.stock = stock

    if description:
        product.description = description


def _save_product(product: Product) -> tuple[dict[str, Any], int]:
    """Сохранение товара в базе данных и возврат ответа."""
    db.session.commit()
    return {'status': 'success', 'message': 'Товар обновлен', 'product': _to_dict(product)}, 200


def update_product(
    product_id: int,
    name: str | None,
    price_raw: str | None,
    stock_raw: str | None,
    description: str | None,
) -> tuple[dict[str, Any], int]:
    product, error = _load_product(product_id)
    if error:
        return error
    assert product is not None

    validated, error = _validate_product_update_input(name, price_raw, stock_raw, description)
    if error is not None:
        return validated, error

    _apply_product_updates(product, validated)

    return _save_product(product)


def update_product_image(product_id, image_file):
    product = db.session.get(Product, product_id)
    if not product:
        return {'status': 'error', 'message': 'Товар не найден'}, 404

    if not image_file or not image_file.filename:
        return {'status': 'error', 'message': 'Файл изображения не выбран'}, 400

    original_name = image_file.filename or ''
    if not allowed_file(original_name):
        return {
            'status': 'error',
            'message': 'Недопустимый формат файла (png, jpg, jpeg, gif, webp)',
        }, 400

    filename = f'{uuid4().hex}_{secure_filename(original_name)}'
    image_file.save(os.path.join(Config.UPLOAD_FOLDER, filename))

    # Удаляем старое загруженное изображение с диска
    old_url = product.image or ''
    if '/uploads/' in old_url:
        old_name = old_url.rsplit('/', 1)[-1]
        old_path = os.path.join(Config.UPLOAD_FOLDER, old_name)
        if os.path.exists(old_path) and old_path != os.path.join(Config.UPLOAD_FOLDER, filename):
            os.remove(old_path)

    product.image = uploads_url(filename)
    db.session.commit()
    return {'status': 'success', 'message': 'Фото товара обновлено', 'image': product.image}, 200


def delete_product(product_id):
    product = db.session.get(Product, product_id)
    if not product:
        return {'status': 'error', 'message': 'Товар не найден'}, 404

    db.session.delete(product)
    db.session.commit()
    return {'status': 'success', 'message': f'Товар с ID {product_id} удален'}, 200
