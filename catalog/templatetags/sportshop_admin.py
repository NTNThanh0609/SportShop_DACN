
from datetime import datetime

from django import template
from django.contrib.auth import get_user_model
from django.db.models import Count, Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone


register = template.Library()


# ==========================================
# 1. DINH DANG TIEN VIET NAM
# ==========================================

@register.filter
def sportshop_vnd(value):
    try:
        return f"{int(value):,}".replace(",", ".") + " ₫"
    except (TypeError, ValueError):
        return "0 ₫"


# ==========================================
# 2. DU LIEU DASHBOARD SPORTSHOP
# ==========================================

@register.simple_tag(takes_context=True)
def sportshop_dashboard_stats(context):

    request = context.get("request")
    user = getattr(request, "user", None)

    # Du lieu mac dinh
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

        # Doanh thu theo nam V4
        "monthly_revenue": [],
        "selected_year": None,
        "year_options": [],

        "revenue_year_total": 0,
        "revenue_year_orders": 0,

        "compare_current_label": "",
        "compare_previous_label": "",

        "compare_current_amount": 0,
        "compare_previous_amount": 0,

        "revenue_growth_text": "Chưa có dữ liệu",
        "revenue_growth_class": "none",
    }

    # Chi cho phep nhan vien quan tri
    if (
        not user
        or not user.is_authenticated
        or not user.is_staff
    ):
        return data

    # ==========================================
    # 3. THONG KE SAN PHAM
    # ==========================================

    if (
        user.has_perm("catalog.view_product")
        or user.has_perm("catalog.change_product")
    ):

        from catalog.models import Product

        data["can_products"] = True

        data["products"] = (
            Product.objects.count()
        )

    # ==========================================
    # 4. THONG KE TON KHO SKU
    # ==========================================

    if (
        user.has_perm("catalog.view_productvariant")
        or user.has_perm("catalog.change_productvariant")
    ):

        from catalog.models import ProductVariant

        data["can_stock"] = True

        # Chi lay SKU dang kinh doanh
        # va co so luong ton <= 5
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

    # ==========================================
    # 5. THONG KE DON HANG
    # ==========================================

    if (
        user.has_perm("orders.view_order")
        or user.has_perm("orders.change_order")
    ):

        from orders.models import (
            Order,
            OrderStatusHistory,
        )

        data["can_orders"] = True

        # Dem don hang theo trang thai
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
            Order.Status.PENDING,
            0
        )

        # ======================================
        # 6. GIA TRI DON HANG DA HOAN TAT
        # ======================================

        completed = Order.objects.filter(
            status=Order.Status.COMPLETED
        )

        data["completed_amount"] = (
            completed.aggregate(
                amount=Sum("total")
            )["amount"] or 0
        )

        # ======================================
        # 7. SPORTSHOP V4
        # THONG KE DOANH THU THEO NAM
        # ======================================

        today = timezone.localdate()

        tz = timezone.get_current_timezone()

        # Chi tinh cac don:
        # - Da hoan tat
        # - Da thanh toan
        # - Co thoi diem xac nhan thanh toan

        paid_orders = Order.objects.filter(
            status=Order.Status.COMPLETED,
            payment_status=Order.PaymentStatus.PAID,
            payment_confirmed_at__isnull=False,
        )

        # ======================================
        # 8. DANH SACH NAM THONG KE
        # ======================================

        # Lay don da thanh toan som nhat
        oldest_paid = (
            paid_orders
            .order_by("payment_confirmed_at")
            .values_list(
                "payment_confirmed_at",
                flat=True
            )
            .first()
        )

        # Lay lich su hoan tat som nhat
        oldest_completed = (
            OrderStatusHistory.objects
            .filter(
                to_status=Order.Status.COMPLETED
            )
            .order_by("changed_at")
            .values_list(
                "changed_at",
                flat=True
            )
            .first()
        )

        # Xac dinh nam cu nhat
        known_years = [
            timezone.localtime(value, tz).year

            for value in (
                oldest_paid,
                oldest_completed
            )

            if value is not None
        ]

        # Hien thi toi thieu 5 nam
        first_year = min(
            today.year - 4,

            min(known_years)
            if known_years
            else today.year
        )

        year_options = list(
            range(
                today.year,
                first_year - 1,
                -1
            )
        )

        # ======================================
        # 9. NHAN NAM TU URL
        # ======================================

        raw_year = request.GET.get(
            "year",
            str(today.year)
        )

        try:
            selected_year = int(raw_year)

        except (TypeError, ValueError):
            selected_year = today.year

        # Nam khong hop le -> nam hien tai
        if selected_year not in year_options:
            selected_year = today.year

        # ======================================
        # 10. KHOANG THOI GIAN CUA NAM
        # ======================================

        year_start = timezone.make_aware(
            datetime(
                selected_year,
                1,
                1
            ),
            tz
        )

        next_year_start = timezone.make_aware(
            datetime(
                selected_year + 1,
                1,
                1
            ),
            tz
        )

        # ======================================
        # 11. DOANH THU TUNG THANG
        # ======================================

        revenue_rows = (
            paid_orders
            .filter(
                payment_confirmed_at__gte=year_start,
                payment_confirmed_at__lt=next_year_start,
            )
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

        # Luu du lieu theo so thang
        revenue_lookup = {
            row["month"].month: row

            for row in revenue_rows
        }

        # ======================================
        # 12. SO DON HOAN TAT THEO THANG
        # ======================================

        # Dem dua tren lich su chuyen
        # trang thai sang completed

        completed_rows = (
            OrderStatusHistory.objects
            .filter(
                to_status=Order.Status.COMPLETED,
                changed_at__gte=year_start,
                changed_at__lt=next_year_start,
            )
            .annotate(
                month=TruncMonth(
                    "changed_at",
                    tzinfo=tz
                )
            )
            .values("month")
            .annotate(
                orders=Count(
                    "order_id",
                    distinct=True
                )
            )
        )

        completed_lookup = {
            row["month"].month: row["orders"]

            for row in completed_rows
        }

        # ======================================
        # 13. TAO DU 12 THANG
        # ======================================

        # Khoi tao monthly_data TRUOC KHI SU DUNG
        monthly_data = []

        for month in range(1, 13):

            revenue_row = revenue_lookup.get(
                month,
                {}
            )

            monthly_data.append({
                "label": f"{month:02d}/{selected_year}",

                "amount": int(
                    revenue_row.get("amount") or 0
                ),

                "paid_orders": (
                    revenue_row.get("orders", 0)
                ),

                "completed_orders": (
                    completed_lookup.get(month, 0)
                ),
            })

        # ======================================
        # 14. TINH TY LE CHO BIEU DO
        # ======================================

        maximum = max(
            (
                item["amount"]
                for item in monthly_data
            ),
            default=0
        )

        for item in monthly_data:

            if (
                maximum > 0
                and item["amount"] > 0
            ):

                item["percent"] = max(
                    2,
                    round(
                        item["amount"] * 100 / maximum
                    )
                )

            else:
                item["percent"] = 0

        # ======================================
        # 15. TONG DOANH THU CA NAM
        # ======================================

        annual_amount = sum(
            item["amount"]
            for item in monthly_data
        )

        annual_completed = sum(
            item["completed_orders"]
            for item in monthly_data
        )

        # ======================================
        # 16. SO SANH TANG TRUONG DOANH THU
        # ======================================

        # Nam hien tai: thang hien tai
        # Nam cu: thang 12

        focus_month = (
            today.month

            if selected_year == today.year

            else 12
        )

        current_amount = monthly_data[
            focus_month - 1
        ]["amount"]

        # Lay doanh thu thang truoc
        if focus_month > 1:

            previous_month = focus_month - 1

            previous_year = selected_year

            previous_amount = monthly_data[
                previous_month - 1
            ]["amount"]

        else:

            # Thang 1 so voi thang 12 nam truoc
            previous_month = 12

            previous_year = selected_year - 1

            previous_start = timezone.make_aware(
                datetime(
                    previous_year,
                    12,
                    1
                ),
                tz
            )

            previous_amount = int(
                paid_orders.filter(
                    payment_confirmed_at__gte=previous_start,
                    payment_confirmed_at__lt=year_start,
                )
                .aggregate(
                    amount=Sum("total")
                )["amount"] or 0
            )

        # ======================================
        # 17. TINH PHAN TRAM TANG TRUONG
        # ======================================

        if previous_amount == 0:

            if current_amount > 0:

                growth_text = "Mới phát sinh"
                growth_class = "new"

            else:

                growth_text = "Chưa có doanh thu"
                growth_class = "none"

        else:

            growth_percent = (
                (
                    current_amount - previous_amount
                )
                / previous_amount
                * 100
            )

            growth_text = f"{growth_percent:+.1f}%"

            if growth_percent > 0:
                growth_class = "up"

            elif growth_percent < 0:
                growth_class = "down"

            else:
                growth_class = "flat"

        # ======================================
        # 18. TRUYEN DU LIEU SANG HTML
        # ======================================

        data.update({
            "selected_year": selected_year,

            "year_options": year_options,

            "monthly_revenue": monthly_data,

            "revenue_year_total": annual_amount,

            "revenue_year_orders": annual_completed,

            "compare_current_label": (
                f"Tháng {focus_month:02d}/{selected_year}"
            ),

            "compare_previous_label": (
                f"Tháng {previous_month:02d}/{previous_year}"
            ),

            "compare_current_amount": current_amount,

            "compare_previous_amount": previous_amount,

            "revenue_growth_text": growth_text,

            "revenue_growth_class": growth_class,
        })

        # ======================================
        # 19. DON HANG GAN DAY
        # ======================================

        data["recent_orders"] = (
            Order.objects
            .order_by("-created_at")[:5]
        )

        # ======================================
        # 20. THONG KE TRANG THAI DON HANG
        # ======================================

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
                round(
                    count * 100 / total_orders
                )

                if total_orders

                else 0
            )

            data["status_bars"].append({
                "label": label,

                "count": count,

                "percent": percent,

                "css_class": css_class,
            })

    # ==========================================
    # 21. THONG KE KHACH HANG
    # ==========================================

    User = get_user_model()

    if (
        User._meta.label_lower == "auth.user"
        and (
            user.has_perm("auth.view_user")
            or user.has_perm("auth.change_user")
        )
    ):

        data["can_users"] = True

        data["customers"] = (
            User.objects.filter(
                is_staff=False
            ).count()
        )

    # ==========================================
    # 22. TRA VE DU LIEU DASHBOARD
    # ==========================================

    return data
