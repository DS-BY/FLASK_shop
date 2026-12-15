from config import Config
from extensions import db


class Product(db.Model):
    __tablename__ = 'products'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    price = db.Column(db.Numeric(10, 2), nullable=False)
    image = db.Column(db.String(255), default=Config.DEFAULT_PRODUCT_IMAGE)
    description = db.Column(db.Text, nullable=True)
    stock = db.Column(db.Integer, default=10)

    order_items = db.relationship('OrderItem', backref='product', lazy=True)
