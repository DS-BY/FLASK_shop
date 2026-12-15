from views.auth import auth_bp
from views.frontend import frontend_bp
from views.order import order_bp
from views.product import product_bp


def register_views(app):
    app.register_blueprint(product_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(order_bp)
    app.register_blueprint(frontend_bp)
