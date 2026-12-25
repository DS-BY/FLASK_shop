# Pyright/Pylance: ложные reportCallIssue на конструкторах моделей (динамические kwargs SQLAlchemy)
# pyright: reportCallIssue=false
import os
import threading
import webbrowser
from decimal import Decimal

import bcrypt
from flask import Flask
from flask.json.provider import DefaultJSONProvider

from config import Config
from extensions import cors, db, migrate
from models import Product, User
from views import register_views


class MoneyJSONProvider(DefaultJSONProvider):
    """Сериализует Decimal как число, чтобы денежные суммы оставались числами в JSON."""

    @staticmethod
    def default(o):
        if isinstance(o, Decimal):
            return float(o)
        return DefaultJSONProvider.default(o)


def create_app():
    """Фабрика приложения."""
    app = Flask(__name__)
    app.config.from_object(Config)
    app.json = MoneyJSONProvider(app)  # поддержка Decimal-значений денег

    db.init_app(app)
    cors.init_app(app)
    migrate.init_app(app, db)

    os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
    register_views(app)

    return app


app = create_app()


DEFAULT_PRODUCTS = [
    {
        'name': 'Смартфон iPhone 15 128 ГБ',
        'price': Decimal('79990.00'),
        'stock': 12,
        'description': 'Apple iPhone 15, память 128 ГБ, чёрный',
    },
    {
        'name': 'Смартфон Samsung Galaxy S24',
        'price': Decimal('74990.00'),
        'stock': 0,
        'description': 'Samsung Galaxy S24 256 ГБ, графит',
    },
    {
        'name': 'Ноутбук MacBook Air 13 M2',
        'price': Decimal('109990.00'),
        'stock': 6,
        'description': 'Apple MacBook Air 13, чип M2, 8/256 ГБ',
    },
    {
        'name': 'Ноутбук Lenovo IdeaPad 3',
        'price': Decimal('54990.00'),
        'stock': 9,
        'description': 'Lenovo IdeaPad 3 15.6", Ryzen 5, 16/512 ГБ',
    },
    {
        'name': 'Планшет iPad 10.9 2022',
        'price': Decimal('42990.00'),
        'stock': 7,
        'description': 'Apple iPad 10.9, 64 ГБ, Wi-Fi',
    },
    {
        'name': 'Наушники Sony WH-1000XM5',
        'price': Decimal('29990.00'),
        'stock': 15,
        'description': 'Беспроводные наушники Sony с шумоподавлением',
    },
    {
        'name': 'Наушники AirPods Pro 2',
        'price': Decimal('24990.00'),
        'stock': 20,
        'description': 'Apple AirPods Pro 2, разъём USB-C',
    },
    {
        'name': 'Клавиатура Logitech MX Keys',
        'price': Decimal('11990.00'),
        'stock': 25,
        'description': 'Беспроводная клавиатура Logitech MX Keys',
    },
    {
        'name': 'Мышь Logitech MX Master 3S',
        'price': Decimal('9990.00'),
        'stock': 18,
        'description': 'Беспроводная мышь Logitech MX Master 3S',
    },
    {
        'name': 'Монитор LG 27UP850-W',
        'price': Decimal('32990.00'),
        'stock': 10,
        'description': 'Монитор LG 27", 4K UHD, IPS',
    },
    {
        'name': 'Внешний SSD Samsung T7 1 ТБ',
        'price': Decimal('10990.00'),
        'stock': 30,
        'description': 'Внешний SSD Samsung T7, 1 ТБ, USB 3.2',
    },
    {
        'name': 'Роутер TP-Link Archer AX55',
        'price': Decimal('6490.00'),
        'stock': 22,
        'description': 'Роутер TP-Link Archer AX55, Wi-Fi 6',
    },
    {
        'name': 'Умная колонка Яндекс Станция 2',
        'price': Decimal('10990.00'),
        'stock': 14,
        'description': 'Умная колонка Яндекс Станция 2 с Алисой',
    },
    {
        'name': 'Фитнес-браслет Xiaomi Smart Band 8',
        'price': Decimal('3490.00'),
        'stock': 40,
        'description': 'Фитнес-браслет Xiaomi Smart Band 8',
    },
]


def seed_database():
    """Идемпотентно наполняет БД стартовым каталогом, администратором и демо-пользователем.

    Каждый товар добавляется только если ещё не существует (по названию),
    поэтому повторный запуск не дублирует записи и не пересоздаёт базу.
    """
    for item in DEFAULT_PRODUCTS:
        if not Product.query.filter_by(name=item['name']).first():
            db.session.add(Product(**item))
    db.session.commit()

    if not User.query.filter_by(email=Config.ADMIN_EMAIL).first():
        db.session.add(
            User(
                email=Config.ADMIN_EMAIL,
                password_hash=bcrypt.hashpw(
                    Config.ADMIN_PASSWORD.encode('utf-8'), bcrypt.gensalt()
                ).decode('utf-8'),
                role='admin',
            )
        )
        db.session.commit()

    if not User.query.filter_by(email=Config.DEMO_EMAIL).first():
        db.session.add(
            User(
                email=Config.DEMO_EMAIL,
                password_hash=bcrypt.hashpw(
                    Config.DEMO_PASSWORD.encode('utf-8'), bcrypt.gensalt()
                ).decode('utf-8'),
                role='customer',
            )
        )
        db.session.commit()


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        seed_database()

    # Автооткрытие витрины в браузере при запуске (отключить: AUTO_OPEN_BROWSER=0).
    if os.environ.get('AUTO_OPEN_BROWSER', '1') != '0':
        threading.Timer(1.5, webbrowser.open, args=('http://127.0.0.1:5001',)).start()

    # Релоадер мешает отладчику (VS Code Run and Debug) — отключается через переменную окружения.
    use_reloader = os.environ.get('FLASK_USE_RELOADER', '1') != '0'
    app.run(debug=True, port=5001, use_reloader=use_reloader)
