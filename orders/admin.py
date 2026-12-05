from django.contrib import admin, messages
from django.core.exceptions import ValidationError
from .models import Order, OrderItem
from .services import change_status, mark_payment_received


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    can_delete = False
    readonly_fields = ('variant', 'product_name', 'sku_snapshot', 'size_snapshot', 'unit_price', 'quantity')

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


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'status', 'payment_method', 'payment_status', 'estimated_delivery_to', 'total', 'created_at')
    list_filter = ('status', 'payment_method', 'payment_status', 'created_at')
    search_fields = ('id', 'user__username', 'recipient_name', 'phone')
    inlines = [OrderItemInline]
    readonly_fields = ('user', 'request_key', 'recipient_name', 'phone', 'address', 'note',
                       'status', 'payment_method', 'payment_status', 'payment_confirmed_at', 'estimated_delivery_from', 'estimated_delivery_to', 'shipping_fee', 'total', 'created_at', 'updated_at')
    actions = [
        confirm_payment_action,
        make_transition(Order.Status.CONFIRMED, 'Xác nhận đơn đã chọn'),
        make_transition(Order.Status.SHIPPING, 'Chuyển sang đang giao'),
        make_transition(Order.Status.COMPLETED, 'Đánh dấu hoàn tất'),
        make_transition(Order.Status.CANCELLED, 'Hủy và hoàn kho'),
    ]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
