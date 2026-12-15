from flask import Blueprint, jsonify, request

from controllers import order_controller
from decorators import get_current_user, require_auth

order_bp = Blueprint('order', __name__)


@order_bp.route('/api/order', methods=['POST'])
@require_auth
def create_order():
    payload = request.json or {}
    # user_id берём из токена, а не из тела запроса — это защита от подмены.
    user = get_current_user()
    if user is None:
        return jsonify({'status': 'error', 'message': 'Требуется авторизация'}), 401
    data, status = order_controller.create_order(
        user_id=user.id,
        cart_items=payload.get('items', []),
    )
    return jsonify(data), status


@order_bp.route('/api/users/<int:user_id>/orders', methods=['GET'])
@require_auth
def get_user_orders(user_id):
    user = get_current_user()
    if user is None:
        return jsonify({'status': 'error', 'message': 'Требуется авторизация'}), 401
    # Свои заказы может смотреть сам пользователь, чужие — только администратор.
    if user.role != 'admin' and user.id != user_id:
        return jsonify({'status': 'error', 'message': 'Недостаточно прав'}), 403
    data, status = order_controller.get_user_orders(user_id)
    return jsonify(data), status
