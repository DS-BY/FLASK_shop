"""Отдача файлов фронтенда, чтобы проект работал как единое приложение."""

import os

from flask import Blueprint, send_from_directory

from config import Config

# Папка frontend лежит на один уровень выше backend (в корне проекта).
FRONTEND_DIR = os.path.join(os.path.dirname(Config.BASE_DIR), 'frontend')

frontend_bp = Blueprint('frontend', __name__)


@frontend_bp.route('/')
def index():
    return send_from_directory(FRONTEND_DIR, 'index.html')


@frontend_bp.route('/index.html')
def index_html():
    return send_from_directory(FRONTEND_DIR, 'index.html')


@frontend_bp.route('/admin')
def admin():
    return send_from_directory(FRONTEND_DIR, 'admin.html')


@frontend_bp.route('/admin.html')
def admin_html():
    return send_from_directory(FRONTEND_DIR, 'admin.html')


@frontend_bp.route('/app.js')
def app_js():
    return send_from_directory(FRONTEND_DIR, 'app.js')


@frontend_bp.route('/admin.js')
def admin_js():
    return send_from_directory(FRONTEND_DIR, 'admin.js')


@frontend_bp.after_request
def no_cache(response):
    """Запрет кэширования статики фронтенда во время разработки."""
    response.headers['Cache-Control'] = 'no-store'
    return response
