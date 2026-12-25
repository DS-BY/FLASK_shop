# pyright: reportCallIssue=false
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import selectinload

from extensions import db
from models import Order, OrderItem, Product


def _validate_cart_items(cart_items):
    """Валидация данных корзины: не пуста, корректные product_id/quantity."""
    if not cart_items:
        return {'status': 'error', 'message': 'Корзина пуста'}, 400

    for item in cart_items:
        try:
            int(item['product_id'])
            int(item['quantity'])
            if int(item['quantity']) <= 0:
                raise ValueError
        except (KeyError, TypeError, ValueError):
            return {'status': 'error', 'message': 'Некорректные данные товара в корзине'}, 400

    return None


def _load_product(product_id):
    """Загрузка товара из БД. Возвращает (product, None) или (None, error_tuple)."""
    product = db.session.get(Product, product_id)
    if not product:
        return None, ({'status': 'error', 'message': f'Товар с ID {product_id} не найден'}, 404)
    return product, None


def _check_stock(product, quantity):
    """Проверка остатка товара на складе."""
    if product.stock < quantity:
        return {
            'status': 'error',
            'message': f"Недостаточно товара '{product.name}' на складе",
        }, 400
    return None


def _build_order_item(product, quantity):
    """Уменьшение остатка, расчёт стоимости и создание OrderItem."""
    product.stock -= quantity
    item_total = product.price * quantity
    return OrderItem(product_id=product.id, quantity=quantity, price=product.price), item_total


def _save_order(user_id, order_items, total_price):
    """Сохранение заказа и его позиций в базе данных."""
    order = Order(user_id=user_id, total_price=total_price, status='pending')
    for oi in order_items:
        oi.order = order
        db.session.add(oi)

    db.session.add(order)
    db.session.commit()

    return {
        'status': 'success',
        'message': f'Заказ №{order.id} успешно оформлен! Итого: {total_price:.2f} руб.',
    }, 201


def create_order(user_id, cart_items):
    """Создание заказа из корзины пользователя."""
    error = _validate_cart_items(cart_items)
    if error:
        return error

    try:
        total_price = 0
        order_items = []

        # Batch-load all products in a single IN query to avoid N+1 lookups
        product_ids = [int(item['product_id']) for item in cart_items]
        products = db.session.scalars(db.select(Product).where(Product.id.in_(product_ids))).all()
        products_map = {product.id: product for product in products}

        for item in cart_items:
            product_id = int(item['product_id'])
            quantity = int(item['quantity'])

            product = products_map.get(product_id)
            if product is None:
                return {'status': 'error', 'message': f'Товар с ID {product_id} не найден'}, 404

            error = _check_stock(product, quantity)
            if error:
                return error

            order_item, item_total = _build_order_item(product, quantity)
            total_price += item_total
            order_items.append(order_item)

        return _save_order(user_id, order_items, total_price)

    except SQLAlchemyError:
        db.session.rollback()
        return {'status': 'error', 'message': 'Ошибка сервера при создании заказа'}, 500


def get_user_orders(user_id):
    orders = db.session.scalars(
        db.select(Order)
        .where(Order.user_id == user_id)
        .order_by(Order.created_at.desc())
        .options(
            selectinload(Order.items).joinedload(OrderItem.product)  # type: ignore[arg-type]  # type: ignore[arg-type, attr-defined]
        )
    ).all()

    result = []
    for order in orders:
        items = []
        for item in order.items:
            product = item.product
            items.append(
                {
                    'product_name': product.name if product else 'Товар удален',
                    'quantity': item.quantity,
                    'price': item.price,
                }
            )
        result.append(
            {
                'order_id': order.id,
                'total_price': order.total_price,
                'status': order.status,
                'created_at': order.created_at.strftime('%Y-%m-%d %H:%M'),
                'items': items,
            }
        )

    return result, 200
