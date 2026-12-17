from flask import Blueprint, jsonify, request, send_from_directory

from config import Config
from controllers import product_controller
from decorators import require_role

product_bp = Blueprint('product', __name__)


@product_bp.route('/static/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(Config.UPLOAD_FOLDER, filename)


@product_bp.route('/api/products', methods=['GET'])
def get_products():
    data, status = product_controller.list_products()
    return jsonify(data), status


@product_bp.route('/api/products', methods=['POST'])
@require_role('admin')
def add_product():
    data, status = product_controller.add_product(
        name=request.form.get('name', ''),
        price_raw=request.form.get('price'),
        stock_raw=request.form.get('stock'),
        description=request.form.get('description', ''),
        image_file=request.files.get('image'),
    )
    return jsonify(data), status


@product_bp.route('/api/products/<int:product_id>', methods=['PUT'])
@require_role('admin')
def update_product(product_id):
    payload = request.json or {}
    data, status = product_controller.update_product(
        product_id,
        name=payload.get('name'),
        price_raw=payload.get('price'),
        stock_raw=payload.get('stock'),
        description=payload.get('description'),
    )
    return jsonify(data), status


@product_bp.route('/api/products/<int:product_id>', methods=['DELETE'])
@require_role('admin')
def delete_product(product_id):
    data, status = product_controller.delete_product(product_id)
    return jsonify(data), status


@product_bp.route('/api/products/<int:product_id>/image', methods=['POST'])
@require_role('admin')
def update_product_image(product_id):
    data, status = product_controller.update_product_image(product_id, request.files.get('image'))
    return jsonify(data), status
