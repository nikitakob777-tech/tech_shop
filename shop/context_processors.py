from django.db.models import Sum

from .models import BasketDevice


def basket(request):
    """Количество товаров в корзине для бейджа в навбаре."""
    count = 0
    if request.user.is_authenticated:
        count = (
            BasketDevice.objects.filter(basket__user=request.user).aggregate(s=Sum("quantity"))["s"] or 0
        )
    return {"basket_count": count}
