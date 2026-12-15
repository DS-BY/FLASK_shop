from flask import Blueprint, jsonify, request

from controllers import auth_controller

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/api/register', methods=['POST'])
def register():
    payload = request.json or {}
    data, status = auth_controller.register_user(
        email=payload.get('email', ''),
        password=payload.get('password', ''),
    )
    return jsonify(data), status


@auth_bp.route('/api/login', methods=['POST'])
def login():
    payload = request.json or {}
    data, status = auth_controller.login_user(
        email=payload.get('email', ''),
        password=payload.get('password', ''),
    )
    return jsonify(data), status
