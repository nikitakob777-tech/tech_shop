from django.contrib.auth.views import LogoutView
from django.urls import path

from . import views

urlpatterns = [
    path("", views.shop, name="shop"),
    path("device/<int:pk>/", views.device_detail, name="device"),
    path("basket/", views.basket_view, name="basket"),
    path("basket/add/<int:device_id>/", views.basket_add, name="basket_add"),
    path("basket/remove-one/<int:device_id>/", views.basket_remove_one, name="basket_remove_one"),
    path("basket/remove/<int:device_id>/", views.basket_remove_all, name="basket_remove_all"),
    path("login/", views.SdnLoginView.as_view(), name="login"),
    path("registration/", views.register, name="register"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("admin-panel/", views.admin_panel, name="admin_panel"),
    path("admin-panel/type/", views.admin_type_create, name="admin_type_create"),
    path("admin-panel/brand/", views.admin_brand_create, name="admin_brand_create"),
    path("admin-panel/device/", views.admin_device_create, name="admin_device_create"),
    path("admin-panel/device/<int:pk>/delete/", views.admin_device_delete, name="admin_device_delete"),
]
