import os


class Config:
    """Настройки приложения."""

    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

    SQLALCHEMY_DATABASE_URI = 'sqlite:///shop.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

    # Локальная заглушка для товаров без фото (внешние сервисы могут быть недоступны)
    DEFAULT_PRODUCT_IMAGE = 'http://127.0.0.1:5001/static/placeholder.svg'

    # Учётные данные администратора по умолчанию (создаются при первом запуске)
    ADMIN_EMAIL = 'admin@shop.ru'
    ADMIN_PASSWORD = 'admin12345'