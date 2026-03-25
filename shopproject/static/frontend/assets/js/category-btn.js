document.addEventListener("DOMContentLoaded", function () {
    const categoriesButton = document.querySelector(".CategoriesButton-title");
    const categoriesContent = document.querySelector(".CategoriesButton-content");

    console.log(categoriesButton, categoriesContent); // Проверяем, найдены ли элементы

    if (categoriesButton && categoriesContent) {
        categoriesButton.addEventListener("click", function (event) {
            event.stopPropagation();
            console.log("Кнопка нажата!");

            categoriesContent.classList.toggle("active");

            console.log("Текущие классы:", categoriesContent.classList);
        });

        // Закрываем категории при клике вне них
        document.addEventListener("click", function (event) {
            if (!categoriesButton.contains(event.target) && !categoriesContent.contains(event.target)) {
                categoriesContent.classList.remove("active");
                console.log("Категории скрыты");
            }
        });
    }
});
