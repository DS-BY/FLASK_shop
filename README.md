# FLASK_shop — Fullstack Интернет-Магазин (Flask + Vanilla JS)

Минимальное рабочее приложение интернет-магазина с полноценной серверной базой данных, личным кабинетом пользователя и панелью администратора.

## Функционал приложения

1. **Витрина магазина:** Подгрузка каталога товаров из базы данных в реальном времени с выводом актуального остатка на складе.
2. **Динамическая корзина:** Расчет стоимости, группировка одинаковых позиций.
3. **Авторизация:** Регистрация и логин с односторонним хэшированием паролей (`bcrypt`), двухуровневой валидацией (JS `regex` + Flask) и защитой API по ролям через подписанные токены.
4. **История заказов:** Транзакционное оформление покупок с автоматическим списанием остатков со склада. Личный кабинет хранит детализацию по каждому чеку.
5. **Панель администратора:** Полноценный интерфейс для добавления новых позиций (включая физическую загрузку изображений с ПК на сервер) и удаления товаров.

---

## Инструкция по установке и запуску

### 1. Установка зависимостей

В корне проекта создайте виртуальное окружение и установите зависимости:

```bash
python -m venv .venv
source .venv/bin/activate     # macOS / Linux
pip install -r requirements.txt
```

### 2. Запуск приложения (бэкенд + фронтенд)

Приложение единое: Flask отдаёт и REST API, и страницы магазина/админки.

```bash
cd backend
python app.py                 # или без активации venv: ../.venv/bin/python app.py
```

После запуска браузер откроется автоматически на странице витрины (<http://127.0.0.1:5001>) — так можно проверить работу сразу.

Если автооткрытие не нужно, отключите его через переменную окружения:

```bash
cd backend
AUTO_OPEN_BROWSER=0 python app.py
```

Доступные адреса:

- **Витрина магазина:** <http://127.0.0.1:5001>
- **Панель администратора:** <http://127.0.0.1:5001/admin.html>
- **REST API:** <http://127.0.0.1:5001/api/products> (спецификация — `openapi.yaml`)

*При первом запуске в `backend/instance/` создаётся база `shop.db`, наполняется демо-товарами и администратором.*

### 3. Запуск через VS Code (Run and Debug)

В панели **Run and Debug** выберите конфигурацию «Запуск магазина (Flask)» и нажмите запуск — сервер поднимется на <http://127.0.0.1:5001> (авто-релоадер отключён, чтобы не мешать отладчику).

---

## Вход в админ-панель

Панель администратора (`frontend/admin.html`, URL — `http://127.0.0.1:5001/admin.html`) защищена входом по email и паролю (роль `admin`).

При первом запуске (`cd backend && python app.py`) автоматически создаются учётные записи:

Администратор:

- **Email:** `admin@shop.ru`
- **Пароль:** `admin12345`

Демо-пользователь (роль `customer`):

- **Email:** `test@test.com`
- **Пароль:** `test12345`

Пароль хранится в базе в виде bcrypt-хэша. После входа в localStorage сохраняются токен авторизации и данные пользователя (ключи `token`, `userId` / `adminUser`), выход — кнопка «Выйти».

---

## Архитектура Базы Данных (SQLAlchemy)

- `products` — каталог товаров, их цены, остатки (`stock`) и пути к файлам картинок.
- `users` — почта, роль (`customer`/`admin`) и криптографические хэши паролей.
- `orders` — общие сведения о чеках покупателей (дата, итоговая сумма, статус).
- `order_items` — связующая таблица "Многие ко многим", фиксирующая цену и количество конкретного товара в рамках одного заказа.

## Архитектура модулей (взаимодействие)

### Совместная C4-диаграмма (frontend + backend + БД)

```mermaid
flowchart TD
    Customer["Покупатель — Person"]
    Admin["Администратор — Person"]

    subgraph SPA["SPA — Container (frontend/)"]
        Index["index.html — Component — витрина"]
        AdminPage["admin.html — Component — админ-панель"]
        AppJS["app.js — Component — логика витрины"]
        AdminJS["admin.js — Component — логика админки"]
    end

    subgraph Backend["Flask Web App — Container (backend/)"]
        App["app.py — Component — фабрика приложения"]
        Config["config.py — Component — конфигурация"]
        Views["views/ — Component — маршруты (Blueprint)"]
        Controllers["controllers/ — Component — бизнес-логика"]
        Models["models/ — Component — ORM"]
        Auth["auth.py — Component — токены и роли"]
        Utils["utils.py — Component — загрузка файлов"]
        Extensions["extensions.py — Component — db, cors, migrate"]
    end

    Migrations[("migrations/ — Alembic")]

    DB[(SQLite — Container — shop.db)]

    Customer -->|"HTML / JS"| Index
    Admin -->|"HTML / JS"| AdminPage
    Index --> AppJS
    AdminPage --> AdminJS

    AppJS -->|"fetch /api/*"| Views
    AdminJS -->|"fetch /api/*"| Views

    App -->|"Config, init_app"| Config
    App -->|"db, cors, migrate"| Extensions
    App -->|"register blueprints"| Views
    Extensions --> Migrations

    Views -->|"require_role / require_auth"| Auth
    Views -->|"вызывает"| Controllers
    Views -->|"Config.UPLOAD_FOLDER"| Config
    Auth -->|"get_current_user"| Models
    Controllers --> Models
    Controllers -->|"Config"| Config
    Controllers -->|"allowed_file, uploads_url"| Utils
    Models --> Extensions
    Extensions --> DB
```

Как читать:

- **Person** → страницы SPA (`index.html` / `admin.html`).
- страницы → свои скрипты (`app.js` / `admin.js`).
- скрипты `fetch` → `views/` (Flask API, Blueprints).
- `views/` → `controllers/` (бизнес-логика), `auth.py` (токены/роли) и `config.py` (конфигурация).
- `auth.py` → `models/` (`get_current_user` кэширует пользователя в `flask.g`).
- `controllers/` → `models/` (ORM), `config.py` и `utils.py` (`allowed_file`, `uploads_url`).
- `models/` → `extensions.db` → **SQLite** (`shop.db`).
- `app.py` фабрика подключает `db`, `cors`, `migrate` (`extensions.py`) → `migrations/` (Alembic).
- `app.py` регистрирует blueprints из `views/` (маршруты API).

Одна схема закрывает весь путь: от пользователя в браузере до записи в базу.

## REST API (OpenAPI)

Полная спецификация API — в [openapi.yaml](openapi.yaml) (OpenAPI 3.0).

Основные эндпоинты:

- **Products** — `/api/products` (каталог и CRUD товаров, только `admin`);
- **Auth** — `/api/register`, `/api/login` (логин выдаёт Bearer-токен);
- **Orders** — `/api/order`, `/api/users/{id}/orders` (требуют Bearer-токен).

Как посмотреть:

- открыть [Swagger Editor](https://editor.swagger.io/) и вставить содержимое `openapi.yaml`;
- либо открыть файл в VS Code с расширением **OpenAPI (Swagger Editor)** или **Redoc**.
