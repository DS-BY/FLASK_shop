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

После запуска откройте в браузере:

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

### Модули бэкенда

```mermaid
flowchart TD
    Client[Браузер / curl] -->|HTTP| App[app.py — Flask + CORS]

    subgraph Backend
        App --> Views[views/ — маршруты-блюпринты]
        Views -->|вызывает| Controllers[controllers/ — бизнес-логика]
        Views -->|декоратор| Decorators[decorators.py — токены и роли]
        Controllers --> Models[models/ — SQLAlchemy-модели]
        Decorators -->|get_current_user| Models
        Models --> DB[extensions.py — db]
    end

    DB --> Sqlite[(SQLite — backend/instance/shop.db)]
```

### Поток операции «Покупка»

```mermaid
sequenceDiagram
    participant B as Браузер
    participant V as views/order.py
    participant D as decorators.py
    participant C as controllers/order_controller.py
    participant DB as models + extensions.db

    B->>V: POST /api/order (token, items)
    V->>D: require_auth -> get_current_user()
    D->>DB: db.session.get(User, user_id)
    DB-->>D: User (customer/admin)
    alt нет токена
        D-->>V: 401
    end
    D-->>V: user
    V->>C: create_order(user.id, items)
    loop каждый товар
        C->>DB: db.session.get(Product, id)
        DB-->>C: product
        C->>C: stock -= quantity
    end
    C->>DB: Order + OrderItem, commit()
    C-->>V: dict, 201
    V-->>B: jsonify(dict), 201
```

## REST API (OpenAPI)

Полная спецификация API — в [openapi.yaml](openapi.yaml) (OpenAPI 3.0).

Основные эндпоинты:

- **Products** — `/api/products` (каталог и CRUD товаров, только `admin`);
- **Auth** — `/api/register`, `/api/login` (логин выдаёт Bearer-токен);
- **Orders** — `/api/order`, `/api/users/{id}/orders` (требуют Bearer-токен).

Как посмотреть:

- открыть [Swagger Editor](https://editor.swagger.io/) и вставить содержимое `openapi.yaml`;
- либо открыть файл в VS Code с расширением **OpenAPI (Swagger Editor)** или **Redoc**.
