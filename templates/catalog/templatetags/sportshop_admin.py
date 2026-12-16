
from django import template
from django.contrib.auth import get_user_model

register = template.Library()


@register.simple_tag(takes_context=True)
def sportshop_dashboard_stats(context):
    request = context.get("request")
    user = getattr(request, "user", None)

    data = {
        "can_products": False,
        "can_orders": False,
        "can_users": False,
        "products": 0,
        "orders": 0,
        "pending": 0,
        "customers": 0,
        "recent_orders": [],
    }

    if (
        user is None
        or not user.is_authenticated
        or not user.is_staff
    ):
        return data

    # Thong ke san pham
    if (
        user.has_perm("catalog.view_product")
        or user.has_perm("catalog.change_product")
    ):
        from catalog.models import Product

        data["can_products"] = True
        data["products"] = Product.objects.count()

    # Thong ke don hang
    if (
        user.has_perm("orders.view_order")
        or user.has_perm("orders.change_order")
    ):
        from orders.models import Order

        data["can_orders"] = True
        data["orders"] = Order.objects.count()

        data["pending"] = Order.objects.filter(
            status=Order.Status.PENDING
        ).count()

        data["recent_orders"] = (
            Order.objects.order_by("-created_at")[:5]
        )

    # Thong ke tai khoan khach hang
    user_model = get_user_model()

    app_label = user_model._meta.app_label
    model_name = user_model._meta.model_name

    can_view_users = (
        user.has_perm(
            f"{app_label}.view_{model_name}"
        )
        or user.has_perm(
            f"{app_label}.change_{model_name}"
        )
    )

    if can_view_users:
        data["can_users"] = (
            user_model._meta.label_lower == "auth.user"
        )

        if data["can_users"]:
            data["customers"] = (
                user_model.objects.filter(
                    is_staff=False
                ).count()
            )

    return data
