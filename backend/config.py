import os


class Config:
    """Настройки приложения."""

    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

    SQLALCHEMY_DATABASE_URI = 'sqlite:///shop.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Секретный ключ для подписи токенов авторизации.
    # В продакшене задавайте через переменную окружения SECRET_KEY.
    SECRET_KEY = 'flask-shop-dev-secret-change-me'
    # Время жизни токена авторизации в секундах (7 дней).
    TOKEN_MAX_AGE = 60 * 60 * 24 * 7

    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
    ALLOWED_EXTENSIONS = frozenset({'png', 'jpg', 'jpeg', 'gif', 'webp'})

    # Локальная заглушка для товаров без фото (внешние сервисы могут быть недоступны)
    DEFAULT_PRODUCT_IMAGE = 'http://127.0.0.1:5001/static/placeholder.svg'

    # Учётные данные администратора по умолчанию (создаются при первом запуске)
    ADMIN_EMAIL = 'admin@shop.ru'
    ADMIN_PASSWORD = 'admin12345'

    # Учётные данные демо-пользователя для тестов (создаются при первом запуске)
    DEMO_EMAIL = 'test@test.com'
    DEMO_PASSWORD = 'test12345'
