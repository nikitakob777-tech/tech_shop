from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .forms import RegisterForm
from .models import Basket, BasketDevice, Brand, Device, DeviceInfo, Type, User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    ordering = ("email",)
    list_display = ("email", "role", "is_staff", "is_active")
    list_filter = ("role", "is_staff", "is_active")
    search_fields = ("email",)
    add_form = RegisterForm
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Права", {"fields": ("role", "is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Даты", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = ((None, {"classes": ("wide",), "fields": ("email", "password1", "password2")}),)


class DeviceInfoInline(admin.TabularInline):
    model = DeviceInfo
    extra = 1


@admin.register(Device)
class DeviceAdmin(admin.ModelAdmin):
    list_display = ("name", "type", "brand", "price")
    list_filter = ("type", "brand")
    search_fields = ("name",)
    inlines = [DeviceInfoInline]


class BasketDeviceInline(admin.TabularInline):
    model = BasketDevice
    extra = 0


@admin.register(Basket)
class BasketAdmin(admin.ModelAdmin):
    inlines = [BasketDeviceInline]


admin.site.register(Type)
admin.site.register(Brand)
