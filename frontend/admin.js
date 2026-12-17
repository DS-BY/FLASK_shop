const API_URL = 'http://127.0.0.1:5001/api';
let productsList = [];

function authHeaders(json = false) {
    const headers = {};
    if (json) headers['Content-Type'] = 'application/json';
    const token = localStorage.getItem('token');
    if (token) headers['Authorization'] = 'Bearer ' + token;
    return headers;
}

function handleUnauthorized(response) {
    if (response.status === 401) {
        localStorage.clear();
        showLogin();
        return true;
    }
    return false;
}

function showAdminPanel() {
    document.getElementById('login-block').style.display = 'none';
    document.getElementById('admin-block').style.display = 'block';
}

function showLogin() {
    document.getElementById('admin-block').style.display = 'none';
    document.getElementById('login-block').style.display = 'block';
}

async function adminLogin(event) {
    event.preventDefault();

    const email = document.getElementById('admin-email').value.trim();
    const password = document.getElementById('admin-password').value;
    const errorEl = document.getElementById('admin-login-error');
    errorEl.textContent = '';

    try {
        const response = await fetch(`${API_URL}/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, password })
        });
        const result = await response.json();

        if (response.ok && result.user && result.user.role === 'admin') {
            localStorage.setItem('token', result.token);
            localStorage.setItem('adminUser', JSON.stringify(result.user));
            localStorage.setItem('userId', result.user.id);
            localStorage.setItem('userEmail', result.user.email);
            localStorage.setItem('userRole', result.user.role);
            showAdminPanel();
            loadAdminProducts();
        } else {
            errorEl.textContent = result.message || 'Нет доступа: требуется роль администратора.';
        }
    } catch (error) {
        errorEl.textContent = 'Ошибка соединения с сервером.';
        console.error('Ошибка входа админа:', error);
    }
}

function adminLogout() {
    localStorage.clear();
    document.getElementById('admin-login-form').reset();
    showLogin();
}

async function loadAdminProducts() {
    try {
        const response = await fetch(`${API_URL}/products`, {
            headers: authHeaders()
        });
        const products = await response.json();
        productsList = products;
        const tableBody = document.getElementById('admin-products-table');
        tableBody.innerHTML = '';

        products.forEach(product => {
            const row = document.createElement('tr');
            row.innerHTML = `
                <td>${product.id}</td>
                <td><img src="${product.image}" width="50" height="50" style="object-fit:cover; border-radius:4px;"></td>
                <td>${product.name}</td>
                <td>${product.price} руб.</td>
                <td>${product.stock} шт.</td>
                <td>
                    <button class="btn btn-primary" onclick="openEditModal(${product.id})">Изменить</button>
                    <button class="btn btn-edit" onclick="changeProductImage(${product.id})">Сменить фото</button>
                    <button class="btn btn-delete" onclick="deleteProduct(${product.id})">Удалить</button>
                </td>
            `;
            tableBody.appendChild(row);
        });
    } catch (error) {
        console.error("Ошибка при получении списка товаров:", error);
    }
}

async function createProduct(event) {
    event.preventDefault();

    const nameInput = document.getElementById('name');
    const priceInput = document.getElementById('price');
    const stockInput = document.getElementById('stock');
    const imageInput = document.getElementById('image');

    const name = nameInput.value.trim();
    const price = parseFloat(priceInput.value);
    const stock = Number(stockInput.value);

    if (name.length < 3) {
        alert("Название товара должно содержать не менее 3 символов.");
        nameInput.focus();
        return;
    }

    if (isNaN(price) || price <= 0) {
        alert("Цена должна быть положительным числом.");
        priceInput.focus();
        return;
    }

    if (!Number.isInteger(stock) || stock < 0) {
        alert("Остаток должен быть целым неотрицательным числом.");
        stockInput.focus();
        return;
    }

    const formData = new FormData();
    formData.append('name', name);
    formData.append('price', price);
    formData.append('stock', stock);

    if (imageInput.files.length > 0) {
        formData.append('image', imageInput.files[0]);
    }

    try {
        const response = await fetch(`${API_URL}/products`, {
            method: 'POST',
            headers: authHeaders(),
            body: formData
        });
        if (handleUnauthorized(response)) return;
        const result = await response.json();

        if (response.ok) {
            alert(result.message);
            document.getElementById('add-product-form').reset();
            loadAdminProducts();
        } else {
            alert("Ошибка сервера: " + result.message);
        }
    } catch (error) {
        console.error("Ошибка при добавлении товара:", error);
    }
}

function changeProductImage(id) {
    const input = document.createElement('input');
    input.type = 'file';
    input.accept = 'image/*';
    input.onchange = async () => {
        const file = input.files[0];
        if (!file) return;

        const formData = new FormData();
        formData.append('image', file);

        try {
            const response = await fetch(`${API_URL}/products/${id}/image`, {
                method: 'POST',
                headers: authHeaders(),
                body: formData
            });
            if (handleUnauthorized(response)) return;
            const result = await response.json();

            if (response.ok) {
                alert(result.message);
                loadAdminProducts();
            } else {
                alert('Ошибка: ' + result.message);
            }
        } catch (error) {
            console.error('Ошибка при обновлении фото:', error);
        }
    };
    input.click();
}

function openEditModal(id) {
    const product = productsList.find(p => p.id === id);
    if (!product) return;

    document.getElementById('edit-id').value = product.id;
    document.getElementById('edit-name').value = product.name;
    document.getElementById('edit-price').value = product.price;
    document.getElementById('edit-stock').value = product.stock;
    document.getElementById('edit-description').value = product.description || '';
    document.getElementById('edit-modal').style.display = 'block';
}

function closeEditModal() {
    document.getElementById('edit-modal').style.display = 'none';
}

async function saveProduct() {
    const id = document.getElementById('edit-id').value;
    const name = document.getElementById('edit-name').value.trim();
    const price = document.getElementById('edit-price').value;
    const stock = document.getElementById('edit-stock').value;
    const description = document.getElementById('edit-description').value.trim();

    try {
        const response = await fetch(`${API_URL}/products/${id}`, {
            method: 'PUT',
            headers: authHeaders(true),
            body: JSON.stringify({ name, price, stock, description })
        });
        if (handleUnauthorized(response)) return;
        const result = await response.json();

        if (response.ok) {
            alert(result.message);
            closeEditModal();
            loadAdminProducts();
        } else {
            alert('Ошибка: ' + result.message);
        }
    } catch (error) {
        console.error('Ошибка при сохранении товара:', error);
    }
}

async function deleteProduct(id) {
    if (!confirm(`Вы уверены, что хотите удалить товар с ID ${id}?`)) return;

    try {
        const response = await fetch(`${API_URL}/products/${id}`, {
            method: 'DELETE',
            headers: authHeaders()
        });
        if (handleUnauthorized(response)) return;
        const result = await response.json();

        if (response.ok) {
            alert(result.message);
            loadAdminProducts();
        } else {
            alert("Ошибка: " + result.message);
        }
    } catch (error) {
        console.error("Ошибка при удалении товара:", error);
    }
}

(function initAdmin() {
    const saved = localStorage.getItem('adminUser');
    if (saved) {
        try {
            const user = JSON.parse(saved);
            if (user && user.role === 'admin') {
                showAdminPanel();
                loadAdminProducts();
                return;
            }
        } catch (e) {
            // повреждённая сессия — показываем вход
        }
    }
    showLogin();
})();
