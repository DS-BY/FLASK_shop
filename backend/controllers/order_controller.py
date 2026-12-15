# pyright: reportCallIssue=false
from sqlalchemy.exc import SQLAlchemyError

from extensions import db
from models import Order, OrderItem, Product


def create_order(user_id, cart_items):
    if not cart_items:
        return {'status': 'error', 'message': 'Корзина пуста'}, 400

    try:
        total_price = 0
        order_items = []

        for item in cart_items:
            try:
                product_id = int(item['product_id'])
                quantity = int(item['quantity'])
                if quantity <= 0:
                    raise ValueError
            except (KeyError, TypeError, ValueError):
                return {'status': 'error', 'message': 'Некорректные данные товара в корзине'}, 400

            product = db.session.get(Product, product_id)
            if not product:
                return {'status': 'error', 'message': f'Товар с ID {product_id} не найден'}, 404

            if product.stock < quantity:
                return {
                    'status': 'error',
                    'message': f"Недостаточно товара '{product.name}' на складе",
                }, 400

            product.stock -= quantity
            item_total = product.price * quantity
            total_price += item_total

            order_items.append(
                OrderItem(product_id=product.id, quantity=quantity, price=product.price)
            )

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

    except SQLAlchemyError:
        db.session.rollback()
        return {'status': 'error', 'message': 'Ошибка сервера при создании заказа'}, 500


def get_user_orders(user_id):
    orders = Order.query.filter_by(user_id=user_id).order_by(Order.created_at.desc()).all()

    result = []
    for order in orders:
        items = []
        for item in order.items:
            product = db.session.get(Product, item.product_id)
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
