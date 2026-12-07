from functools import wraps

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, redirect_to_login
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import F
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import BrandForm, DeviceForm, LoginForm, RegisterForm, TypeForm
from .models import Basket, BasketDevice, Brand, Device, DeviceInfo, Type

PAGE_SIZE = 9


# ---------- вспомогательное ----------

def _to_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _get_basket(user):
    basket, _ = Basket.objects.get_or_create(user=user)
    return basket


def _safe_next(request, default=None):
    """Адрес возврата из формы; только внутри нашего сайта."""
    target = request.POST.get("next") or request.GET.get("next")
    if target and url_has_allowed_host_and_scheme(
        target, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return target
    return default or reverse("shop")


def shop_admin_required(view):
    @login_required
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_shop_admin:
            raise PermissionDenied
        return view(request, *args, **kwargs)

    return wrapper


def _flash_errors(request, form):
    for field, errors in form.errors.items():
        label = form.fields[field].label if field in form.fields else ""
        for error in errors:
            messages.error(request, f"{label}: {error}" if label else error)


# ---------- каталог ----------

def shop(request):
    devices = Device.objects.select_related("type", "brand")
    type_id = _to_int(request.GET.get("type"))
    brand_id = _to_int(request.GET.get("brand"))
    if type_id:
        devices = devices.filter(type_id=type_id)
    if brand_id:
        devices = devices.filter(brand_id=brand_id)

    paginator = Paginator(devices, PAGE_SIZE)
    page_obj = paginator.get_page(request.GET.get("page"))

    quantities = {}
    if request.user.is_authenticated:
        quantities = dict(
            BasketDevice.objects.filter(
                basket__user=request.user, device__in=list(page_obj.object_list)
            ).values_list("device_id", "quantity")
        )
    for d in page_obj:
        d.in_basket = quantities.get(d.id, 0)

    params = request.GET.copy()
    params.pop("page", None)
    filter_qs = params.urlencode()

    return render(
        request,
        "shop/shop.html",
        {
            "types": Type.objects.all(),
            "brands": Brand.objects.all(),
            "page_obj": page_obj,
            "page_range": paginator.get_elided_page_range(page_obj.number, on_each_side=2, on_ends=1),
            "ellipsis": paginator.ELLIPSIS,
            "selected_type": type_id,
            "selected_brand": brand_id,
            "filter_qs": filter_qs,
        },
    )


def device_detail(request, pk):
    device = get_object_or_404(Device.objects.select_related("type", "brand").prefetch_related("info"), pk=pk)
    in_basket = 0
    if request.user.is_authenticated:
        item = BasketDevice.objects.filter(basket__user=request.user, device=device).first()
        in_basket = item.quantity if item else 0
    return render(request, "shop/device.html", {"device": device, "in_basket": in_basket})


# ---------- корзина ----------

@login_required
def basket_view(request):
    basket = _get_basket(request.user)
    items = basket.items.select_related("device")
    return render(
        request,
        "shop/basket.html",
        {"items": items, "total_count": basket.total_count, "total_price": basket.total_price},
    )


@require_POST
def basket_add(request, device_id):
    back = _safe_next(request)
    if not request.user.is_authenticated:
        messages.info(request, "Войдите в аккаунт, чтобы добавлять товары в корзину")
        return redirect_to_login(back)
    device = get_object_or_404(Device, pk=device_id)
    item, created = BasketDevice.objects.get_or_create(basket=_get_basket(request.user), device=device)
    if not created:
        BasketDevice.objects.filter(pk=item.pk).update(quantity=F("quantity") + 1)
    return redirect(back)


@login_required
@require_POST
def basket_remove_one(request, device_id):
    item = get_object_or_404(BasketDevice, basket__user=request.user, device_id=device_id)
    if item.quantity > 1:
        BasketDevice.objects.filter(pk=item.pk).update(quantity=F("quantity") - 1)
    else:
        item.delete()
    return redirect(_safe_next(request, reverse("basket")))


@login_required
@require_POST
def basket_remove_all(request, device_id):
    BasketDevice.objects.filter(basket__user=request.user, device_id=device_id).delete()
    return redirect(_safe_next(request, reverse("basket")))


# ---------- вход / регистрация ----------

class SdnLoginView(LoginView):
    template_name = "shop/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True


def register(request):
    if request.user.is_authenticated:
        return redirect("shop")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()  # роль всегда USER; администратора назначают через Django-админку
        _get_basket(user)
        login(request, user)
        return redirect(_safe_next(request))
    return render(request, "shop/register.html", {"form": form, "next": request.GET.get("next", "")})


# ---------- админ-панель магазина ----------

@shop_admin_required
def admin_panel(request):
    return render(
        request,
        "shop/admin_panel.html",
        {
            "devices": Device.objects.select_related("type", "brand"),
            "type_form": TypeForm(),
            "brand_form": BrandForm(),
            "device_form": DeviceForm(),
        },
    )


@shop_admin_required
@require_POST
def admin_type_create(request):
    form = TypeForm(request.POST)
    if form.is_valid():
        form.save()
        messages.success(request, "Тип добавлен")
    else:
        _flash_errors(request, form)
    return redirect("admin_panel")


@shop_admin_required
@require_POST
def admin_brand_create(request):
    form = BrandForm(request.POST)
    if form.is_valid():
        form.save()
        messages.success(request, "Бренд добавлен")
    else:
        _flash_errors(request, form)
    return redirect("admin_panel")


@shop_admin_required
@require_POST
def admin_device_create(request):
    form = DeviceForm(request.POST, request.FILES)
    if form.is_valid():
        titles = request.POST.getlist("info_title")
        descriptions = request.POST.getlist("info_description")
        with transaction.atomic():
            device = form.save()
            DeviceInfo.objects.bulk_create(
                [
                    DeviceInfo(device=device, title=t.strip(), description=d.strip())
                    for t, d in zip(titles, descriptions)
                    if t.strip() and d.strip()
                ]
            )
        messages.success(request, "Товар добавлен")
    else:
        _flash_errors(request, form)
    return redirect("admin_panel")


@shop_admin_required
@require_POST
def admin_device_delete(request, pk):
    device = get_object_or_404(Device, pk=pk)
    if device.img:
        device.img.delete(save=False)
    device.delete()
    messages.success(request, "Товар удалён")
    return redirect("admin_panel")
