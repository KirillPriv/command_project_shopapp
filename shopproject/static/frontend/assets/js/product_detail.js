$(document).ready(function() {
    function activateTab(hash) {
        // Убираем активные классы
        $('.Tabs-link').removeClass('Tabs-link_ACTIVE');
        $('.Tabs-block').removeClass('Tabs-block_ACTIVE');

        // Добавляем активные классы
        var activeLink = $('.Tabs-link[href="' + hash + '"]');
        var activeBlock = $(hash);
        if (activeLink.length && activeBlock.length) {
            activeLink.addClass('Tabs-link_ACTIVE');
            activeBlock.addClass('Tabs-block_ACTIVE');
        }
    }

    // При загрузке страницы
    var initialHash = window.location.hash || '#description';
    activateTab(initialHash);

    // При клике на таб
    $('.Tabs-link').click(function(event) {
        event.preventDefault();
        var hash = $(this).attr('href');
        history.replaceState(null, null, hash);
        activateTab(hash);
    });

    // При смене хеша
    $(window).on('popstate', function() {
        var hash = window.location.hash || '#description';
        activateTab(hash);
    });
});

document.addEventListener('DOMContentLoaded', function() {
    const buyForm = document.getElementById('buy-form');
    const sellerSelect = document.getElementById('seller-select');
    const quantityInput = document.getElementById('quantity-input');
    const modal = document.getElementById('modal_open');
    const modalClose = document.getElementById('modal-close');
    const decreaseButton = document.getElementById('decrease-quantity');
    const increaseButton = document.getElementById('increase-quantity');

    function getMaxStock() {
        const selectedOption = sellerSelect.options[sellerSelect.selectedIndex];
        return parseInt(selectedOption.getAttribute('data-stock'), 10) || 0;
    }

    // Валидация количества при ручном вводе
    quantityInput.addEventListener('input', function() {
        quantityInput.value = Math.min(getMaxStock(), Math.max(1, parseInt(quantityInput.value) || 1));
    });

    // Уменьшение количества с ограничением снизу 1
    decreaseButton.addEventListener('click', function() {
        let value = parseInt(quantityInput.value, 10);
        if (isNaN(value)) value = 1;
        if (value > 1) {
            quantityInput.value = value - 1;
        }
    });

    // Увеличение количества с ограничением сверху maxStock
    increaseButton.addEventListener('click', function() {
        let value = parseInt(quantityInput.value, 10);
        const maxStock = getMaxStock();
        if (isNaN(value)) value = 1;
        if (value < maxStock) {
            quantityInput.value = value + 1;
        }
    });

    // При смене продавца корректируем количество по остатку
    sellerSelect.addEventListener('change', function() {
        let value = parseInt(quantityInput.value, 10);
        const maxStock = getMaxStock();
        if (isNaN(value) || value < 1) value = 1;
        if (value > maxStock) value = maxStock;
        quantityInput.value = value;
    });

    // Обработка отправки формы покупки с валидацией и AJAX-запросом
    buyForm.addEventListener('submit', function(e) {
        e.preventDefault();
        const quantity = parseInt(quantityInput.value, 10);
        const maxStock = getMaxStock();

        if (quantity > maxStock) {
            alert(`Максимальное количество для выбранного продавца: ${maxStock}`);
            quantityInput.value = maxStock;
            return;
        }

        const sellerId = sellerSelect.value;
        const csrfToken = buyForm.querySelector('[name=csrfmiddlewaretoken]').value;
        const langPrefix = window.location.pathname.match(/^\/([a-z]{2})(\/|$)/);
        const prefix = langPrefix ? `/${langPrefix[1]}` : '';

        fetch(`${prefix}/cart/add/${sellerId}/`, {
            method: 'POST',
            headers: {
                'X-CSRFToken': csrfToken,
                'X-Requested-With': 'XMLHttpRequest',
                'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8'
            },
            body: `quantity=${quantity}&update=false`
        })
        .then(response => {
            if (!response.ok) {
                return response.json().then(data => {
                    throw new Error(data.error || 'Ошибка добавления в корзину');
                });
            }
            return response.json();
        })
        .then(data => {
            if (data.success) {
                modal.style.display = 'block';
            } else if (data.redirect_url) {
                window.location.href = data.redirect_url;
            } else {
                alert(data.error || 'Ошибка добавления в корзину');
            }
        })
        .catch(error => alert(error.message));
    });

    // Закрытие модального окна
    modalClose.addEventListener('click', function(e) {
        e.preventDefault();
        modal.style.display = 'none';
    });

    window.onclick = function(event) {
        if (event.target === modal) {
            modal.style.display = 'none';
        }
    };

    // Инициализация значения количества при загрузке страницы
    quantityInput.value = Math.min(getMaxStock(), Math.max(1, parseInt(quantityInput.value) || 1));
});