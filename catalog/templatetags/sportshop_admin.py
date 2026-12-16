
from django import template
from django.contrib.auth import get_user_model
from django.db.models import Count, Sum

from datetime import datetime

from django.utils import timezone
from django.db.models.functions import TruncMonth

register = template.Library()


@register.filter
def sportshop_vnd(value):
    try:
        return f"{int(value):,}".replace(",", ".") + " ₫"
    except (TypeError, ValueError):
        return "0 ₫"


@register.simple_tag(takes_context=True)
def sportshop_dashboard_stats(context):
    request = context.get("request")
    user = getattr(request, "user", None)

    data = {
        "can_products": False,
        "can_orders": False,
        "can_users": False,
        "can_stock": False,
        "products": 0,
        "orders": 0,
        "pending": 0,
        "customers": 0,
        "completed_amount": 0,
        "low_stock_count": 0,
        "low_stock_items": [],
        "status_bars": [],
        "recent_orders": [],
        "monthly_revenue": [],
        "revenue_this_month": 0,
        "revenue_last_month": 0,
        "revenue_12_months": 0,

    }

    if not user or not user.is_authenticated or not user.is_staff:
        return data

    # 1. SAN PHAM
    if (
        user.has_perm("catalog.view_product")
        or user.has_perm("catalog.change_product")
    ):
        from catalog.models import Product

        data["can_products"] = True
        data["products"] = Product.objects.count()

    # 2. TON KHO SKU
    if (
        user.has_perm("catalog.view_productvariant")
        or user.has_perm("catalog.change_productvariant")
    ):
        from catalog.models import ProductVariant

        data["can_stock"] = True

        low_stock = ProductVariant.objects.filter(
            is_active=True,
            product__is_active=True,
            stock__lte=5,
        )

        data["low_stock_count"] = low_stock.count()

        data["low_stock_items"] = (
            low_stock
            .select_related("product")
            .order_by("stock", "sku")[:5]
        )

    # 3. DON HANG
    if (
        user.has_perm("orders.view_order")
        or user.has_perm("orders.change_order")
    ):
        from orders.models import Order

        data["can_orders"] = True

        counts = {
            row["status"]: row["total"]
            for row in (
                Order.objects
                .values("status")
                .annotate(total=Count("id"))
            )
        }

        total_orders = sum(counts.values())

        data["orders"] = total_orders
        data["pending"] = counts.get(
            Order.Status.PENDING, 0
        )

        # Gia tri cac don da hoan tat.
        # Khong dong nghia tien da thuc thu.
        completed = Order.objects.filter(
            status=Order.Status.COMPLETED
        )

        data["completed_amount"] = (
            completed.aggregate(
                amount=Sum("total")
            )["amount"] or 0
        )
        
        # =========================================
        # DOANH THU THEO THANG - 12 THANG GAN NHAT
        # =========================================

        now = timezone.now()
        today = timezone.localdate()
        tz = timezone.get_current_timezone()

        # Tao danh sach 12 thang, ke ca thang chua co don.
        current_index = today.year * 12 + today.month - 1

        months = []

        for offset in range(11, -1, -1):
            index = current_index - offset
            year, month_zero = divmod(index, 12)
            months.append((year, month_zero + 1))

        first_year, first_month = months[0]

        start_time = timezone.make_aware(
            datetime(first_year, first_month, 1),
            tz
        )

        # Chi tinh don hoan tat va da xac nhan thu tien.
        revenue_orders = Order.objects.filter(
            status=Order.Status.COMPLETED,
            payment_status=Order.PaymentStatus.PAID,
            payment_confirmed_at__gte=start_time,
            payment_confirmed_at__lte=now,
        )

        # Nhom theo thang xac nhan thanh toan.
        revenue_rows = (
            revenue_orders
            .annotate(
                month=TruncMonth(
                    "payment_confirmed_at",
                    tzinfo=tz
                )
            )
            .values("month")
            .annotate(
                amount=Sum("total"),
                orders=Count("id"),
            )
            .order_by("month")
        )

        revenue_lookup = {
            (row["month"].year, row["month"].month): row
            for row in revenue_rows
        }

        monthly_data = []

        for year, month in months:
            row = revenue_lookup.get((year, month), {})

            monthly_data.append({
                "label": f"{month:02d}/{year}",
                "amount": int(row.get("amount") or 0),
                "orders": row.get("orders", 0),
            })

        # Tinh chieu dai cot cho bieu do.
        max_amount = max(
            (item["amount"] for item in monthly_data),
            default=0
        )

        for item in monthly_data:
            if max_amount > 0 and item["amount"] > 0:
                item["percent"] = max(
                    2,
                    round(item["amount"] * 100 / max_amount)
                )
            else:
                item["percent"] = 0

        data["monthly_revenue"] = monthly_data

        data["revenue_this_month"] = (
            monthly_data[-1]["amount"]
        )

        data["revenue_last_month"] = (
            monthly_data[-2]["amount"]
        )

        data["revenue_12_months"] = sum(
            item["amount"] for item in monthly_data
        )


        data["recent_orders"] = (
            Order.objects
            .order_by("-created_at")[:5]
        )

        statuses = [
            (
                Order.Status.PENDING,
                "Chờ xác nhận",
                "pending",
            ),
            (
                Order.Status.CONFIRMED,
                "Đã xác nhận",
                "confirmed",
            ),
            (
                Order.Status.SHIPPING,
                "Đang giao",
                "shipping",
            ),
            (
                Order.Status.COMPLETED,
                "Hoàn tất",
                "completed",
            ),
            (
                Order.Status.CANCELLED,
                "Đã hủy",
                "cancelled",
            ),
        ]

        for key, label, css_class in statuses:
            count = counts.get(key, 0)

            percent = (
                round(count * 100 / total_orders)
                if total_orders
                else 0
            )

            data["status_bars"].append({
                "label": label,
                "count": count,
                "percent": percent,
                "css_class": css_class,
            })

    # 4. KHACH HANG
    User = get_user_model()

    if (
        User._meta.label_lower == "auth.user"
        and (
            user.has_perm("auth.view_user")
            or user.has_perm("auth.change_user")
        )
    ):
        data["can_users"] = True

        data["customers"] = User.objects.filter(
            is_staff=False
        ).count()

    return data
