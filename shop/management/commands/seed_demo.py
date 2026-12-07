from django.core.management.base import BaseCommand

from shop.models import Brand, Device, DeviceInfo, Type

TYPES = ["Смартфоны", "Холодильники", "Телевизоры", "Ноутбуки"]
BRANDS = ["Samsung", "Apple", "Indesit", "LG"]

# (название, цена, тип, бренд, характеристики)
DEVICES = [
    ("Samsung Galaxy S24", 79990, "Смартфоны", "Samsung", [("Память", "256 ГБ"), ("Экран", "6.2″ AMOLED")]),
    ("Samsung Galaxy A55", 36990, "Смартфоны", "Samsung", [("Память", "128 ГБ")]),
    ("iPhone 15", 84990, "Смартфоны", "Apple", [("Память", "128 ГБ"), ("Чип", "A16 Bionic")]),
    ("iPhone 14", 62990, "Смартфоны", "Apple", [("Память", "128 ГБ")]),
    ("Indesit DF 5200 S", 38990, "Холодильники", "Indesit", [("Объём", "322 л"), ("No Frost", "Да")]),
    ("Indesit ITR 4200 W", 29990, "Холодильники", "Indesit", [("Объём", "325 л")]),
    ("LG GA-B459", 45990, "Холодильники", "LG", [("Объём", "341 л")]),
    ("LG OLED55C3", 119990, "Телевизоры", "LG", [("Диагональ", "55″"), ("Матрица", "OLED")]),
    ("LG 43UR78", 32990, "Телевизоры", "LG", [("Диагональ", "43″")]),
    ("Samsung QE50Q60", 49990, "Телевизоры", "Samsung", [("Диагональ", "50″"), ("Матрица", "QLED")]),
    ("MacBook Air 13", 109990, "Ноутбуки", "Apple", [("Чип", "M2"), ("ОЗУ", "8 ГБ")]),
    ("LG gram 16", 99990, "Ноутбуки", "LG", [("ОЗУ", "16 ГБ"), ("Вес", "1.2 кг")]),
]


class Command(BaseCommand):
    help = "Заполняет каталог демонстрационными типами, брендами и товарами (без картинок)."

    def handle(self, *args, **options):
        types = {n: Type.objects.get_or_create(name=n)[0] for n in TYPES}
        brands = {n: Brand.objects.get_or_create(name=n)[0] for n in BRANDS}
        created = 0
        for name, price, type_name, brand_name, info in DEVICES:
            device, is_new = Device.objects.get_or_create(
                name=name, defaults={"price": price, "type": types[type_name], "brand": brands[brand_name]}
            )
            if is_new:
                created += 1
                DeviceInfo.objects.bulk_create(
                    [DeviceInfo(device=device, title=t, description=d) for t, d in info]
                )
        self.stdout.write(self.style.SUCCESS(f"Готово: добавлено товаров — {created}"))
