document.addEventListener("DOMContentLoaded", function () {
    const phoneInput = document.querySelector('input[name="phone"]');
    if (!phoneInput) return;

    phoneInput.addEventListener("input", function () {
        let raw = phoneInput.value.replace(/\D/g, "");

        // Удаляем лишнюю первую 7/8, если введена
        if (raw.startsWith("7") || raw.startsWith("8")) {
            raw = raw.slice(1);
        }

        // Ограничиваем длину до 10 цифр
        raw = raw.slice(0, 10);

        // Формируем маску
        let formatted = "+7 ";
        if (raw.length > 0) formatted += "(" + raw.substring(0, 3);
        if (raw.length >= 4) formatted += ") " + raw.substring(3, 6);
        if (raw.length >= 7) formatted += "-" + raw.substring(6, 8);
        if (raw.length >= 9) formatted += "-" + raw.substring(8, 10);

        phoneInput.value = formatted;
    });
});
