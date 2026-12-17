const API_URL = 'http://127.0.0.1:5001/api';

// Правила валидации, зеркалящие серверную проверку в backend/controllers/auth_controller.py
const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const MIN_PASSWORD_LENGTH = 6;

// Корзина: [{ id, name, price, stock, quantity }]
let cart = [];

function authHeaders(json = false) {
    const headers = {};
    if (json) headers['Content-Type'] = 'application/json';
    const token = localStorage.getItem('token');
    if (token) headers['Authorization'] = 'Bearer ' + token;
    return headers;
}

function checkAuth() {
    // Сброс устаревших сессий, созданных до появления поля userRole.
    if (localStorage.getItem('userId') && !localStorage.getItem('userRole')) {
        localStorage.clear();
    }

    const userId = localStorage.getItem('userId');
    const userEmail = localStorage.getItem('userEmail');
    const userRole = localStorage.getItem('userRole');
    const authStatus = document.getElementById('auth-status');
    const authBlock = document.getElementById('auth-block');
    const ordersBlock = document.getElementById('orders-block');

    if (userId) {
        const adminBadge = userRole === 'admin' ? ' <span class="admin-badge">АВТОРИЗОВАН</span>' : '';
        authStatus.innerHTML = `Вы вошли как: <b>${userEmail}</b>${adminBadge} <button class="btn-secondary" onclick="logout()" style="padding:4px 8px; margin-left:10px;">Выйти</button>`;
        authBlock.style.display = 'none';
        ordersBlock.style.display = 'block';
        loadUserOrders(userId);
    } else {
        authStatus.innerHTML = "Вы не авторизованы.";
        authBlock.style.display = 'block';
        ordersBlock.style.display = 'none';
    }
}

async function handleAuth(type) {
    const emailInput = document.getElementById('auth-email');
    const passwordInput = document.getElementById('auth-password');
    const email = emailInput.value.trim();
    const password = passwordInput.value;

    if (!email || !password) {
        alert("Пожалуйста, заполните все поля формы.");
        return;
    }

    if (!EMAIL_REGEX.test(email)) {
        alert("Введите корректный адрес электронной почты.");
        emailInput.focus();
        return;
    }

    if (password.length < MIN_PASSWORD_LENGTH) {
        alert(`Пароль должен содержать минимум ${MIN_PASSWORD_LENGTH} символов.`);
        passwordInput.focus();
        return;
    }

    const endpoint = type === 'login' ? '/login' : '/register';

    try {
        const response = await fetch(`${API_URL}${endpoint}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, password })
        });
        const result = await response.json();

        if (response.ok) {
            alert(result.message);
            if (type === 'login') {
                localStorage.setItem('token', result.token);
                localStorage.setItem('userId', result.user.id);
                localStorage.setItem('userEmail', result.user.email);
                localStorage.setItem('userRole', result.user.role);
                checkAuth();
            }
        } else {
            alert("Ошибка: " + result.message);
        }
    } catch (error) {
        console.error("Ошибка авторизации:", error);
    }
}

function logout() {
    localStorage.clear();
    checkAuth();
}

async function loadProducts() {
    try {
        const response = await fetch(`${API_URL}/products`);
        const products = await response.json();
        const catalogContainer = document.getElementById('catalog');
        catalogContainer.innerHTML = '';

        products.forEach(product => {
            const card = document.createElement('div');
            card.className = 'product-card';
            const outOfStock = product.stock <= 0;
            card.innerHTML = `
                <img src="${product.image}" alt="${product.name}" style="width:100px; height:100px; object-fit:cover;">
                <h4>${product.name}</h4>
                <p>${product.price} руб.</p>
                <p><small>Остаток: ${product.stock} шт.</small></p>
                <button ${outOfStock ? 'disabled' : ''} onclick="addToCart(${product.id}, '${product.name}', ${product.price}, ${product.stock})">
                    ${outOfStock ? 'Нет в наличии' : 'В корзину'}
                </button>
            `;
            catalogContainer.appendChild(card);
        });
    } catch (error) {
        console.error("Ошибка загрузки каталога:", error);
    }
}

async function loadUserOrders(userId) {
    try {
        const response = await fetch(`${API_URL}/users/${userId}/orders`, {
            headers: authHeaders()
        });
        if (response.status === 401) {
            logout();
            return;
        }
        const orders = await response.json();
        const ordersList = document.getElementById('orders-list');

        if (orders.length === 0) {
            ordersList.innerHTML = "У вас пока нет заказов.";
            return;
        }

        ordersList.innerHTML = '';
        orders.forEach(order => {
            const div = document.createElement('div');
            div.className = 'order-box';
            let itemsHtml = order.items.map(i => `<li>${i.product_name} x ${i.quantity} (${i.price} руб.)</li>`).join('');
            div.innerHTML = `
                <p><b>Заказ №${order.order_id}</b> от ${order.created_at}</p>
                <p>Статус: <span>${order.status}</span></p>
                <ul>${itemsHtml}</ul>
                <p><b>Итого:</b> ${order.total_price} руб.</p>
            `;
            ordersList.appendChild(div);
        });
    } catch (error) {
        console.error("Ошибка загрузки заказов:", error);
    }
}

function addToCart(id, name, price, stock) {
    const existing = cart.find(item => item.id === id);

    if (existing) {
        if (existing.quantity >= stock) {
            alert(`Недостаточно товара «${name}» на складе (остаток: ${stock} шт.).`);
            return;
        }
        existing.quantity += 1;
    } else {
        if (stock <= 0) {
            alert(`Товар «${name}» сейчас отсутствует на складе.`);
            return;
        }
        cart.push({ id, name, price, stock, quantity: 1 });
    }

    updateCartUI();
}

function changeCartQty(id, delta) {
    const item = cart.find(el => el.id === id);
    if (!item) return;

    const newQty = item.quantity + delta;
    if (newQty < 1) {
        removeFromCart(id);
        return;
    }
    if (newQty > item.stock) {
        alert(`Недостаточно товара «${item.name}» на складе (остаток: ${item.stock} шт.).`);
        return;
    }

    item.quantity = newQty;
    updateCartUI();
}

function removeFromCart(id) {
    cart = cart.filter(item => item.id !== id);
    updateCartUI();
}

function updateCartUI() {
    const cartList = document.getElementById('cart-items');
    const cartTotal = document.getElementById('cart-total');
    cartList.innerHTML = '';
    let total = 0;

    if (cart.length === 0) {
        const empty = document.createElement('li');
        empty.textContent = 'Корзина пуста.';
        empty.style.listStyle = 'none';
        cartList.appendChild(empty);
    }

    cart.forEach(item => {
        total += item.price * item.quantity;

        const li = document.createElement('li');
        li.style.display = 'flex';
        li.style.justifyContent = 'space-between';
        li.style.alignItems = 'center';
        li.style.gap = '8px';
        li.style.marginTop = '4px';
        li.style.listStyle = 'none';

        const label = document.createElement('span');
        label.textContent = `${item.name} — ${item.price} руб. × ${item.quantity}`;

        const controls = document.createElement('span');

        const minusBtn = document.createElement('button');
        minusBtn.textContent = '−';
        minusBtn.className = 'btn-secondary';
        minusBtn.style.padding = '4px 8px';
        minusBtn.onclick = () => changeCartQty(item.id, -1);

        const plusBtn = document.createElement('button');
        plusBtn.textContent = '+';
        plusBtn.style.padding = '4px 8px';
        plusBtn.onclick = () => changeCartQty(item.id, 1);

        const removeBtn = document.createElement('button');
        removeBtn.textContent = '✕';
        removeBtn.className = 'btn-secondary';
        removeBtn.style.padding = '4px 8px';
        removeBtn.style.marginLeft = '4px';
        removeBtn.onclick = () => removeFromCart(item.id);

        controls.appendChild(minusBtn);
        controls.appendChild(plusBtn);
        controls.appendChild(removeBtn);

        li.appendChild(label);
        li.appendChild(controls);
        cartList.appendChild(li);
    });

    cartTotal.textContent = total.toFixed(2);
}

async function checkout() {
    if (cart.length === 0) {
        alert("Корзина пуста!");
        return;
    }

    const items = cart.map(item => ({ product_id: item.id, quantity: item.quantity }));

    const userId = localStorage.getItem('userId');
    if (!userId || !localStorage.getItem('token')) {
        alert("Пожалуйста, войдите, чтобы оформить заказ.");
        return;
    }

    try {
        const response = await fetch(`${API_URL}/order`, {
            method: 'POST',
            headers: authHeaders(true),
            body: JSON.stringify({ items })
        });
        const result = await response.json();

        if (response.ok) {
            alert(result.message);
            cart = [];
            updateCartUI();
            loadProducts();
            loadUserOrders(userId);
        } else {
            alert("Ошибка: " + result.message);
        }
    } catch (error) {
        console.error("Ошибка оформления заказа:", error);
    }
}

loadProducts();
checkAuth();
