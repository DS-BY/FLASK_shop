from config import Config


def allowed_file(filename):
    """Проверяет, что у файла допустимое расширение изображения."""
    if '.' not in filename:
        return False
    ext = filename.rsplit('.', 1)[1].lower()
    return ext in Config.ALLOWED_EXTENSIONS


def uploads_url(filename):
    """Собирает публичный URL загруженного файла."""
    return f'http://127.0.0.1:5001/static/uploads/{filename}'
