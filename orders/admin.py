from django.contrib import admin, messages
from django.core.exceptions import ValidationError
from .models import Order, OrderItem, OrderStatusHistory
from .services import change_status, mark_payment_received, clear_customer_payment_report
from django.utils.html import format_html

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    can_delete = False
    readonly_fields = ('variant', 'product_name', 'sku_snapshot', 'size_snapshot', 'unit_price', 'quantity')

    def has_add_permission(self, request, obj=None):
        return False

class OrderStatusHistoryInline(admin.TabularInline):
    model = OrderStatusHistory

    extra = 0
    can_delete = False

    fields = (
        "from_status",
        "to_status",
        "source",
        "changed_by",
        "changed_at",
    )

    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False


@admin.action(description="X\u00e1c nh\u1eadn \u0111\u00e3 nh\u1eadn ti\u1ec1n (sau \u0111\u1ed1i so\u00e1t)")
def confirm_payment_action(modeladmin, request, queryset):
    ok, failed = 0, 0
    for order in queryset:
        try:
            mark_payment_received(order.pk, actor=request.user)
            ok += 1
        except ValidationError:
            failed += 1
    modeladmin.message_user(
        request,
        f"Xac nhan thanh toan: {ok} thanh cong, {failed} khong hop le.",
        level=messages.WARNING if failed else messages.SUCCESS,
    )


@admin.action(description="Gỡ báo chuyển tiền nhầm (đã kiểm tra chưa nhận tiền)")
def clear_payment_report_action(modeladmin, request, queryset):
    ok, failed = 0, 0
    for order in queryset:
        try:
            if clear_customer_payment_report(order.pk, actor=request.user):
                ok += 1
        except ValidationError:
            failed += 1
    modeladmin.message_user(
        request,
        f"Gỡ báo chuyển tiền: {ok} đơn cập nhật, {failed} không hợp lệ.",
        level=messages.WARNING if failed else messages.SUCCESS,
    )


def make_transition(new_status, title):
    def action(modeladmin, request, queryset):
        ok, failed = 0, 0
        for order in queryset:
            try:
                change_status(order.pk, new_status, actor=request.user, as_staff=True)
                ok += 1
            except ValidationError:
                failed += 1
        modeladmin.message_user(request, f'{title}: {ok} thành công, {failed} không hợp lệ.',
                                level=messages.WARNING if failed else messages.SUCCESS)
    action.short_description = title
    action.__name__ = f'change_to_{new_status}'
    return action


# SS_PAYMENT_REPORT_V1 - staff can find orders where customer reported payment.
class PaymentReportedFilter(admin.SimpleListFilter):
    title = 'Khách thông báo chuyển khoản'
    parameter_name = 'customer_payment_notice'

    def lookups(self, request, model_admin):
        return [('yes', 'Đã báo'), ('no', 'Chưa báo')]

    def queryset(self, request, queryset):
        if self.value() == 'yes':
            return queryset.filter(payment_reported_at__isnull=False)
        if self.value() == 'no':
            return queryset.filter(payment_reported_at__isnull=True)
        return queryset


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    
    list_display = (
        "id",
        "user",
        "trang_thai_don",
        "phuong_thuc_thanh_toan",
        "trang_thai_thanh_toan",
        "payment_report_flag",
        "tong_tien_vnd",
        "created_at",
    )
    
    fieldsets = (
        (
            "1. THÔNG TIN KHÁCH HÀNG",
            {
                "fields": (
                    "user",
                    "recipient_name",
                    "phone",
                    "address",
                    "note",
                )
            },
        ),
        (
            "2. TRẠNG THÁI ĐƠN HÀNG",
            {
                "fields": (
                    "status",
                    "payment_method",
                    "payment_status",
                    "payment_reported_at",
                    "payment_confirmed_at",
                )
            },
        ),
        (
            "3. GIÁ TRỊ VÀ GIAO HÀNG",
            {
                "fields": (
                    "total",
                    "shipping_fee",
                    "estimated_delivery_from",
                    "estimated_delivery_to",
                )
            },
        ),
        (
            "4. THÔNG TIN HỆ THỐNG",
            {
                "classes": ("collapse",),
                "fields": (
                    "request_key",
                    "created_at",
                    "updated_at",
                ),
            },
        ),
    )

    @admin.display(
        description="Phương thức",
        ordering="payment_method"
    )
    def phuong_thuc_thanh_toan(self, obj):
        labels = {
            "cod": "COD",
            "bank": "Chuyển khoản",
            "momo": "MoMo",
        }

        return labels.get(
            obj.payment_method,
            obj.get_payment_method_display()
        )

    list_filter = ('status', 'payment_method', 'payment_status', PaymentReportedFilter, 'created_at')
    search_fields = ('id', 'user__username', 'recipient_name', 'phone')
    inlines = [
    OrderItemInline,
    OrderStatusHistoryInline,
]
    readonly_fields = ('user', 'request_key', 'recipient_name', 'phone', 'address', 'note',
                       'status', 'payment_method', 'payment_status', 'payment_reported_at', 'payment_confirmed_at', 'estimated_delivery_from', 'estimated_delivery_to', 'shipping_fee', 'total', 'created_at', 'updated_at')
    actions = [
        confirm_payment_action,
        clear_payment_report_action,
        make_transition(Order.Status.CONFIRMED, 'Xác nhận đơn đã chọn'),
        make_transition(Order.Status.SHIPPING, 'Chuyển sang đang giao'),
        make_transition(Order.Status.COMPLETED, 'Đánh dấu hoàn tất'),
        make_transition(Order.Status.CANCELLED, 'Hủy và hoàn kho'),
    ]

    @admin.display(description='Khách báo chuyển khoản', ordering='payment_reported_at')
    def payment_report_flag(self, obj):
        if obj.payment_reported_at is None:
            return 'Chưa báo'
        if obj.payment_status == Order.PaymentStatus.PAID:
            return 'Đã báo / đã xác nhận'
        return 'Đã báo / chờ đối soát'

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.display(
        description="Trạng thái đơn hàng",
        ordering="status"
    )
    def trang_thai_don(self, obj):
        colors = {
            "pending": ("#fff3cd", "#946200"),
            "confirmed": ("#e0e7ff", "#4338ca"),
            "shipping": ("#dbeafe", "#1d4ed8"),
            "completed": ("#d1fae5", "#047857"),
            "cancelled": ("#fee2e2", "#b91c1c"),
        }

        bg, color = colors.get(
            obj.status, ("#f1f5f9", "#475569")
        )

        return format_html(
            '<span style="background:{};color:{};'
            'padding:6px 12px;border-radius:20px;'
            'font-size:12px;font-weight:700;">{}</span>',
            bg, color, obj.get_status_display()
        )

    @admin.display(
        description="Thanh toán",
        ordering="payment_status"
    )
    def trang_thai_thanh_toan(self, obj):
        colors = {
            "paid": ("#d1fae5", "#047857"),
            "unpaid": ("#fee2e2", "#b91c1c"),
            "pending": ("#fff3cd", "#946200"),
            "refund_due": ("#ffedd5", "#9a3412"),
        }

        bg, color = colors.get(
            obj.payment_status,
            ("#f1f5f9", "#475569")
        )

        return format_html(
            '<span style="background:{};color:{};'
            'padding:6px 12px;border-radius:20px;'
            'font-size:12px;font-weight:700;">{}</span>',
            bg, color, obj.get_payment_status_display()
        )

    @admin.display(
        description="Tổng tiền (VNĐ)",
        ordering="total"
    )
    def tong_tien_vnd(self, obj):
        amount = f"{obj.total:,.0f}".replace(",", ".")

        return format_html(
            "<strong>{} ₫</strong>",
            amount
        )

    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}

        extra_context["title"] = (
            "Quản lý đơn hàng SportShop"
        )

        return super().changelist_view(
            request,
            extra_context=extra_context
        )

    def change_view(
        self,
        request,
        object_id,
        form_url="",
        extra_context=None,
    ):
        extra_context = extra_context or {}

        extra_context["title"] = (
            f"Chi tiết đơn hàng #{object_id}"
        )

        return super().change_view(
            request,
            object_id,
            form_url,
            extra_context,
        )
