from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve
from django.conf import settings

urlpatterns = [
    path("django-admin/", admin.site.urls),
    # Загруженные картинки товаров. Для учебного проекта отдаём их самим Django;
    # в «боевом» варианте это делает nginx или облачное хранилище.
    re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT}),
    path("", include("shop.urls")),
]
