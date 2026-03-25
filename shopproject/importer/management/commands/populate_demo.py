import random
from datetime import timedelta
from tempfile import NamedTemporaryFile

import requests
from account.models import Profile, User
from core.models import Banner
from django.core.files import File
from django.core.management.base import BaseCommand
from django.utils import timezone
from faker import Faker
from product.models import (
    BundleDiscount,
    CartDiscount,
    Category,
    Product,
    ProductDiscount,
    ProductPrice,
)


class Command(BaseCommand):
    help = "Fill DB with test data"

    def handle(self, *args, **options):
        fake = Faker("ru_RU")

        # --- Категории ---
        category_names = ["Phones", "Канцелярия", "Игрушки", "Книги", "Одежда"]
        categories = []
        for name in category_names:
            category, _ = Category.objects.get_or_create(name=name)
            categories.append(category)

        # Генерация пользователей
        sellers = []
        customers = []

        for _ in range(30):
            # Создаем пользователя
            user = User.objects.create_user(
                email=fake.unique.email(),
                username=fake.user_name(),
                password="123456",
                is_active=True,
            )

            # Определяем роль (50% продавцов, 50% покупателей)
            role = random.choice(["seller", "customer"])

            profile = user.profile
            profile.first_name = fake.first_name()
            profile.last_name = fake.last_name()
            profile.phone = fake.msisdn()[1:11]
            profile.roles = role

            # Для продавцов добавляем магазин
            if role == "seller":
                profile.shop_name = fake.company()
                profile.shop_description = fake.text()
                sellers.append(user)
            else:
                customers.append(user)

            # Добавляем аватарку
            avatar_url = f"https://i.pravatar.cc/300?u={user.email}"
            img_temp = NamedTemporaryFile(delete=True)
            img_temp.write(requests.get(avatar_url).content)
            img_temp.flush()
            profile.avatar.save(f"avatar_{user.id}.jpg", File(img_temp))
            profile.save()

        # --- Товары ---
        products = []
        product_names = [
            "iPhone 14 Pro Max",
            "Samsung Galaxy S23",
            "Xiaomi Redmi Note 12",
            "Ноутбук HP Pavilion",
            "Калькулятор Citizen",
            "Мышь Logitech G102",
            "МФУ Canon Pixma",
            "Клавиатура Redragon",
            "Монитор LG UltraWide",
            "Принтер Epson L3150",
            "Блокнот A5",
            "Ручка Parker",
            "Шкаф офисный",
            "Смартфон Realme C55",
            "Lenovo ThinkPad X1",
            "Мышка Apple Magic Mouse",
            "Планшет Samsung Tab A8",
            "Стиральная машина LG",
            "Холодильник Bosch",
            "Кофеварка DeLonghi",
            "Папка-регистратор",
            "USB флешка Kingston 64GB",
            "Скрепки металлические",
            "Чайник электрический Polaris",
            "Смарт-часы Amazfit",
        ]
        for name in random.sample(product_names, 25):
            product = Product.objects.create(
                name=name,
                description=fake.text(200),
                brand=fake.company(),
                category=random.choice(categories),
                is_active=True,
            )
            image_url = (
                f"https://picsum.photos/800/600?random={random.randint(1, 10000)}"
            )
            img_temp = NamedTemporaryFile(delete=True)
            img_temp.write(requests.get(image_url).content)
            img_temp.flush()
            product.image.save(f"product_{product.id}.jpg", File(img_temp))

            # Привязка к продавцам
            for seller in random.sample(sellers, min(3, len(sellers))):
                ProductPrice.objects.create(
                    product=product,
                    seller=seller,
                    price=random.randint(100, 10000),
                    stock=random.randint(1, 50),
                    is_active=True,
                )
            products.append(product)

        # --- Баннеры ---
        banner_products = random.sample(products, 3)
        for p in banner_products:
            Banner.objects.create(description=fake.sentence(), product=p)

        # --- Скидки ---
        now = timezone.now()
        week = timedelta(days=7)

        # ✅ Скидки на отдельные товары
        for _ in range(3):
            discount = ProductDiscount.objects.create(
                title=fake.catch_phrase(),
                description=fake.text(100),
                start_date=timezone.now(),
                end_date=timezone.now() + timezone.timedelta(days=30),
                discount_type=random.choice(["percent", "amount", "fixed_price"]),
                value=random.randint(5, 50),
            )
            discount.products.add(random.choice(products))

        # ✅ Скидки на наборы товаров (BundleDiscount)
        for _ in range(2):
            bundle = BundleDiscount.objects.create(
                title="Набор выгодный",
                description="Скидка при покупке вместе",
                start_date=timezone.now(),
                end_date=timezone.now() + timezone.timedelta(days=15),
                discount_type="percent",
                value=15,
            )
            bundle.group1_products.add(random.choice(products))
            bundle.group2_products.add(random.choice(products))

        # ✅ Скидка на корзину (CartDiscount)
        CartDiscount.objects.create(
            title="Скидка на корзину от 5000₽",
            description="Получите 10% при покупке от 5000₽",
            start_date=timezone.now(),
            end_date=timezone.now() + timezone.timedelta(days=7),
            discount_type="percent",
            value=10,
            min_total_price=5000,
            min_items_count=2,
        )

        self.stdout.write(self.style.SUCCESS("🎉 Данные успешно сгенерированы."))
