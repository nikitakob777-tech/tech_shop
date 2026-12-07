from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.db.models import F, Sum


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(self, email, password, **extra):
        if not email:
            raise ValueError("Email обязателен")
        user = self.model(email=self.normalize_email(email).lower(), **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra):
        extra.setdefault("is_staff", False)
        extra.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra)

    def create_superuser(self, email, password=None, **extra):
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        extra.setdefault("role", User.Role.ADMIN)
        return self._create_user(email, password, **extra)


class User(AbstractUser):
    """Пользователь входит по email. Роль: USER (покупатель) или ADMIN."""

    class Role(models.TextChoices):
        USER = "USER", "Покупатель"
        ADMIN = "ADMIN", "Администратор"

    username = None
    email = models.EmailField("Email", unique=True)
    role = models.CharField("Роль", max_length=10, choices=Role.choices, default=Role.USER)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = UserManager()

    @property
    def is_shop_admin(self):
        return self.role == self.Role.ADMIN or self.is_superuser

    def __str__(self):
        return self.email


class Type(models.Model):
    name = models.CharField("Название", max_length=100, unique=True)

    class Meta:
        verbose_name = "тип"
        verbose_name_plural = "типы"
        ordering = ["id"]

    def __str__(self):
        return self.name


class Brand(models.Model):
    name = models.CharField("Название", max_length=100, unique=True)

    class Meta:
        verbose_name = "бренд"
        verbose_name_plural = "бренды"
        ordering = ["id"]

    def __str__(self):
        return self.name


class Device(models.Model):
    name = models.CharField("Название", max_length=200, unique=True)
    price = models.PositiveIntegerField("Цена, ₽")
    rating = models.PositiveSmallIntegerField("Рейтинг", default=0)
    img = models.ImageField("Изображение", upload_to="devices/", blank=True)
    type = models.ForeignKey(Type, verbose_name="Тип", on_delete=models.PROTECT, related_name="devices")
    brand = models.ForeignKey(Brand, verbose_name="Бренд", on_delete=models.PROTECT, related_name="devices")

    class Meta:
        verbose_name = "товар"
        verbose_name_plural = "товары"
        ordering = ["id"]

    def __str__(self):
        return self.name


class DeviceInfo(models.Model):
    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name="info")
    title = models.CharField("Характеристика", max_length=200)
    description = models.CharField("Значение", max_length=500)

    class Meta:
        verbose_name = "характеристика"
        verbose_name_plural = "характеристики"
        ordering = ["id"]

    def __str__(self):
        return f"{self.title}: {self.description}"


class Basket(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="basket")

    class Meta:
        verbose_name = "корзина"
        verbose_name_plural = "корзины"

    @property
    def total_count(self):
        return self.items.aggregate(s=Sum("quantity"))["s"] or 0

    @property
    def total_price(self):
        return self.items.aggregate(s=Sum(F("quantity") * F("device__price")))["s"] or 0

    def __str__(self):
        return f"Корзина {self.user}"


class BasketDevice(models.Model):
    basket = models.ForeignKey(Basket, on_delete=models.CASCADE, related_name="items")
    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name="basket_items")
    quantity = models.PositiveIntegerField("Количество", default=1)

    class Meta:
        verbose_name = "товар в корзине"
        verbose_name_plural = "товары в корзине"
        constraints = [
            models.UniqueConstraint(fields=["basket", "device"], name="unique_device_in_basket"),
        ]
        ordering = ["id"]

    @property
    def subtotal(self):
        return self.quantity * self.device.price

    def __str__(self):
        return f"{self.device} × {self.quantity}"
