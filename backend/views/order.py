from flask import Blueprint, jsonify, request

from controllers import order_controller

order_bp = Blueprint('order', __name__)


@order_bp.route('/api/order', methods=['POST'])
def create_order():
    payload = request.json or {}
    data, status = order_controller.create_order(
        user_id=payload.get('user_id'),
        cart_items=payload.get('items', []),
    )
    return jsonify(data), status


@order_bp.route('/api/users/<int:user_id>/orders', methods=['GET'])
def get_user_orders(user_id):
    data, status = order_controller.get_user_orders(user_id)
    return jsonify(data), status