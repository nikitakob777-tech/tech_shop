import io
import shutil
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .models import Basket, BasketDevice, Brand, Device, DeviceInfo, Type, User


def make_devices(count=12):
    t = Type.objects.create(name="Смартфоны")
    b = Brand.objects.create(name="Samsung")
    t2 = Type.objects.create(name="Телевизоры")
    b2 = Brand.objects.create(name="LG")
    for i in range(count):
        Device.objects.create(name=f"Phone {i}", price=1000 + i, type=t, brand=b)
    Device.objects.create(name="TV 1", price=5000, type=t2, brand=b2)
    return t, b, t2, b2


class AuthTests(TestCase):
    def test_registration_creates_user_role_and_logs_in(self):
        resp = self.client.post(
            reverse("register"),
            {"email": "New@Example.com", "password1": "Str0ng-pass-123", "password2": "Str0ng-pass-123"},
        )
        self.assertRedirects(resp, reverse("shop"))
        user = User.objects.get(email="new@example.com")
        self.assertEqual(user.role, "USER")
        self.assertTrue(Basket.objects.filter(user=user).exists())

    def test_cannot_register_as_admin(self):
        self.client.post(
            reverse("register"),
            {"email": "x@example.com", "password1": "Str0ng-pass-123", "password2": "Str0ng-pass-123", "role": "ADMIN"},
        )
        self.assertEqual(User.objects.get(email="x@example.com").role, "USER")

    def test_login_by_email(self):
        User.objects.create_user("a@example.com", "Str0ng-pass-123")
        resp = self.client.post(reverse("login"), {"username": "a@example.com", "password": "Str0ng-pass-123"})
        self.assertRedirects(resp, reverse("shop"))

    def test_logout_requires_post(self):
        User.objects.create_user("a@example.com", "Str0ng-pass-123")
        self.client.login(username="a@example.com", password="Str0ng-pass-123")
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)
        self.assertRedirects(self.client.post(reverse("logout")), reverse("shop"))


class CatalogTests(TestCase):
    def setUp(self):
        self.t, self.b, self.t2, self.b2 = make_devices(12)

    def test_pagination_nine_per_page(self):
        r1 = self.client.get(reverse("shop"))
        self.assertEqual(len(r1.context["page_obj"]), 9)
        r2 = self.client.get(reverse("shop"), {"page": 2})
        self.assertEqual(len(r2.context["page_obj"]), 4)  # 13 товаров всего

    def test_filters(self):
        r = self.client.get(reverse("shop"), {"type": self.t2.id})
        self.assertEqual([d.name for d in r.context["page_obj"]], ["TV 1"])
        r = self.client.get(reverse("shop"), {"type": self.t.id, "brand": self.b2.id})
        self.assertEqual(len(r.context["page_obj"]), 0)

    def test_bad_filter_values_are_ignored(self):
        self.assertEqual(self.client.get(reverse("shop"), {"type": "abc", "page": "zzz"}).status_code, 200)

    def test_device_page_shows_info(self):
        d = Device.objects.first()
        DeviceInfo.objects.create(device=d, title="Память", description="256 ГБ")
        resp = self.client.get(reverse("device", args=[d.id]))
        self.assertContains(resp, "256 ГБ")
        self.assertEqual(self.client.get(reverse("device", args=[99999])).status_code, 404)


class BasketTests(TestCase):
    def setUp(self):
        make_devices(2)
        self.device = Device.objects.first()
        self.user = User.objects.create_user("u@example.com", "Str0ng-pass-123")

    def test_anonymous_add_redirects_to_login(self):
        resp = self.client.post(reverse("basket_add", args=[self.device.id]))
        self.assertEqual(resp.status_code, 302)
        self.assertIn(reverse("login"), resp.url)
        self.assertEqual(BasketDevice.objects.count(), 0)

    def test_add_increment_decrement_remove(self):
        self.client.force_login(self.user)
        add = reverse("basket_add", args=[self.device.id])
        self.client.post(add)
        self.client.post(add)
        item = BasketDevice.objects.get()
        self.assertEqual(item.quantity, 2)
        one = reverse("basket_remove_one", args=[self.device.id])
        self.client.post(one)
        item.refresh_from_db()
        self.assertEqual(item.quantity, 1)
        self.client.post(one)
        self.assertEqual(BasketDevice.objects.count(), 0)
        self.client.post(add)
        self.client.post(reverse("basket_remove_all", args=[self.device.id]))
        self.assertEqual(BasketDevice.objects.count(), 0)

    def test_totals_and_isolation_between_users(self):
        self.client.force_login(self.user)
        self.client.post(reverse("basket_add", args=[self.device.id]))
        self.client.post(reverse("basket_add", args=[self.device.id]))
        resp = self.client.get(reverse("basket"))
        self.assertEqual(resp.context["total_count"], 2)
        self.assertEqual(resp.context["total_price"], 2 * self.device.price)
        other = User.objects.create_user("o@example.com", "Str0ng-pass-123")
        self.client.force_login(other)
        self.assertEqual(self.client.get(reverse("basket")).context["total_count"], 0)

    def test_open_redirect_is_blocked(self):
        self.client.force_login(self.user)
        resp = self.client.post(reverse("basket_add", args=[self.device.id]), {"next": "https://evil.example/"})
        self.assertEqual(resp.url, reverse("shop"))

    def test_basket_requires_login(self):
        self.assertEqual(self.client.get(reverse("basket")).status_code, 302)


class AdminPanelTests(TestCase):
    def setUp(self):
        self.media = tempfile.mkdtemp()
        self.override = override_settings(MEDIA_ROOT=self.media)
        self.override.enable()
        self.addCleanup(shutil.rmtree, self.media, True)
        self.addCleanup(self.override.disable)
        self.user = User.objects.create_user("u@example.com", "Str0ng-pass-123")
        self.admin = User.objects.create_user("adm@example.com", "Str0ng-pass-123", role="ADMIN")

    def _image(self):
        buf = io.BytesIO()
        Image.new("RGB", (10, 10), "red").save(buf, "PNG")
        return SimpleUploadedFile("p.png", buf.getvalue(), content_type="image/png")

    def test_regular_user_gets_403_anonymous_gets_redirect(self):
        self.assertEqual(self.client.get(reverse("admin_panel")).status_code, 302)
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse("admin_panel")).status_code, 403)
        self.assertEqual(self.client.post(reverse("admin_type_create"), {"name": "X"}).status_code, 403)
        self.assertEqual(Type.objects.count(), 0)

    def test_admin_creates_type_brand_and_device_with_info(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse("admin_panel")).status_code, 200)
        self.client.post(reverse("admin_type_create"), {"name": "Смартфоны"})
        self.client.post(reverse("admin_brand_create"), {"name": "Samsung"})
        t, b = Type.objects.get(), Brand.objects.get()
        resp = self.client.post(
            reverse("admin_device_create"),
            {
                "name": "Galaxy", "price": 100, "type": t.id, "brand": b.id, "img": self._image(),
                "info_title": ["Память", ""], "info_description": ["256", "пусто"],
            },
        )
        self.assertRedirects(resp, reverse("admin_panel"))
        device = Device.objects.get()
        self.assertEqual(list(device.info.values_list("title", "description")), [("Память", "256")])

    def test_device_without_image_is_rejected(self):
        self.client.force_login(self.admin)
        t = Type.objects.create(name="T")
        b = Brand.objects.create(name="B")
        self.client.post(reverse("admin_device_create"), {"name": "N", "price": 1, "type": t.id, "brand": b.id})
        self.assertEqual(Device.objects.count(), 0)

    def test_admin_deletes_device(self):
        self.client.force_login(self.admin)
        t, b, *_ = make_devices(1)
        d = Device.objects.first()
        self.client.post(reverse("admin_device_delete", args=[d.id]))
        self.assertFalse(Device.objects.filter(pk=d.id).exists())

    def test_create_superuser_gets_admin_role(self):
        su = User.objects.create_superuser("root@example.com", "Str0ng-pass-123")
        self.assertTrue(su.is_shop_admin and su.is_staff and su.role == "ADMIN")
