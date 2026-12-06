"""Mọi thay đổi đơn/tồn kho thực hiện tại máy chủ, trong một DB transaction."""
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from catalog.models import ProductVariant
from .models import Order, OrderItem, OrderStatusHistory
from .payment_delivery import estimated_delivery_window


@transaction.atomic
def create_order(user, request_key, data, cart):
    if not cart:
        raise ValidationError('Giỏ hàng đang trống.')
    # Khóa các SKU theo thứ tự tăng dần nhằm hạn chế deadlock.
    payment_method = data.get("payment_method") or Order.PaymentMethod.COD
    if payment_method not in Order.PaymentMethod.values:
        raise ValidationError("Ph\u01b0\u01a1ng th\u1ee9c thanh to\u00e1n kh\u00f4ng h\u1ee3p l\u1ec7.")
    payment_status = (
        Order.PaymentStatus.UNPAID if payment_method == Order.PaymentMethod.COD
        else Order.PaymentStatus.PENDING
    )
    eta_from, eta_to = estimated_delivery_window()
    ids = sorted(int(k) for k in cart.keys())
    variants = list(ProductVariant.objects.select_for_update().select_related('product').filter(pk__in=ids).order_by('pk'))
    if len(variants) != len(ids):
        raise ValidationError('Có sản phẩm không tồn tại.')
    total = Decimal('0')
    checked = []
    for variant in variants:
        try:
            qty = int(cart[str(variant.pk)])
        except (ValueError, TypeError, KeyError):
            raise ValidationError('Giỏ hàng có số lượng không hợp lệ.')
        if qty < 1 or qty > 100 or not variant.is_active or not variant.product.is_active or qty > variant.stock:
            raise ValidationError(f'Không đủ hàng hoặc số lượng không hợp lệ: {variant.sku}')
        total += variant.price * qty
        checked.append((variant, qty))
    order = Order.objects.create(
        user=user, request_key=request_key, status=Order.Status.PENDING,
        payment_method=payment_method, payment_status=payment_status,
        estimated_delivery_from=eta_from, estimated_delivery_to=eta_to,
        recipient_name=data['recipient_name'], phone=data['phone'],
        address=data['address'], note=data.get('note', ''), total=total,
    )
    for variant, qty in checked:
        OrderItem.objects.create(
            order=order, variant=variant, product_name=variant.product.name,
            sku_snapshot=variant.sku, size_snapshot=variant.size,
            unit_price=variant.price, quantity=qty,
        )
        variant.stock -= qty
        variant.save(update_fields=['stock'])
    return order


ALLOWED = {
    Order.Status.PENDING: {Order.Status.CONFIRMED, Order.Status.CANCELLED},
    Order.Status.CONFIRMED: {Order.Status.SHIPPING, Order.Status.CANCELLED},
    Order.Status.SHIPPING: {Order.Status.COMPLETED},
    Order.Status.COMPLETED: set(),
    Order.Status.CANCELLED: set(),
}


@transaction.atomic
def change_status(order_id, new_status, *, actor, as_staff=False):
    order = Order.objects.select_for_update().get(pk=order_id)
    previous_status = order.status
    
    if as_staff:
        if not actor.is_active or not actor.is_staff:
            raise ValidationError('Chỉ nhân viên quản trị mới có quyền này.')
    else:
        if order.user_id != actor.pk or new_status != Order.Status.CANCELLED or order.status != Order.Status.PENDING:
            raise ValidationError('Bạn chỉ được hủy đơn của mình khi còn chờ xác nhận.')
    # SS_PAYMENT_REPORT_V1 - avoid cancelling an order while transfer is being checked.
    if (not as_staff and new_status == Order.Status.CANCELLED
            and order.payment_reported_at is not None):
        raise ValidationError('Đã báo chuyển khoản. Hãy liên hệ cửa hàng để được hỗ trợ hủy hoặc hoàn tiền.')
    if new_status not in ALLOWED.get(order.status, set()):
        raise ValidationError('Chuyển trạng thái không hợp lệ.')
    if new_status == Order.Status.CANCELLED:
        items = list(order.items.order_by('variant_id', 'id'))
        variants = {v.pk: v for v in ProductVariant.objects.select_for_update().filter(
            pk__in=[item.variant_id for item in items]).order_by('pk')}
        for item in items:
            variants[item.variant_id].stock += item.quantity
        for variant in variants.values():
            variant.save(update_fields=['stock'])
    if (new_status == Order.Status.SHIPPING
            and order.payment_method != Order.PaymentMethod.COD
            and order.payment_status != Order.PaymentStatus.PAID):
        raise ValidationError(
            "Ch\u01b0a x\u00e1c nh\u1eadn thanh to\u00e1n tr\u01b0\u1edbc; kh\u00f4ng th\u1ec3 giao h\u00e0ng."
        )
    changed = ['status', 'updated_at']
    if new_status == Order.Status.CANCELLED and order.payment_status == Order.PaymentStatus.PAID:
        # A refund is NOT automatically executed; it requires manual action.
        order.payment_status = Order.PaymentStatus.REFUND_DUE
        changed.append('payment_status')
   
    order.status = new_status
    order.save(update_fields=changed)

    # Ghi lich su sau khi chuyen trang thai thanh cong
    OrderStatusHistory.objects.create(
        order=order,
        from_status=previous_status,
        to_status=new_status,
        source=(
            OrderStatusHistory.Source.STAFF
            if as_staff
            else OrderStatusHistory.Source.CUSTOMER
        ),
        changed_by=actor,
    )

    return order


@transaction.atomic
def mark_payment_received(order_id, *, actor):
    """Manual reconciliation action restricted to active staff users."""
    if not actor.is_active or not actor.is_staff:
        raise ValidationError("Ch\u1ec9 nh\u00e2n vi\u00ean qu\u1ea3n tr\u1ecb m\u1edbi c\u00f3 quy\u1ec1n n\u00e0y.")
    order = Order.objects.select_for_update().get(pk=order_id)
    if order.status == Order.Status.CANCELLED:
        raise ValidationError("Kh\u00f4ng th\u1ec3 ghi nh\u1eadn ti\u1ec1n cho \u0111\u01a1n \u0111\u00e3 h\u1ee7y.")
    if order.payment_status == Order.PaymentStatus.PAID:
        return order
    if order.payment_status == Order.PaymentStatus.REFUND_DUE:
        raise ValidationError("\u0110\u01a1n n\u00e0y c\u1ea7n x\u1eed l\u00fd ho\u00e0n ti\u1ec1n.")
    if order.payment_method == Order.PaymentMethod.COD and order.status != Order.Status.COMPLETED:
        raise ValidationError("COD ch\u1ec9 ghi nh\u1eadn \u0111\u00e3 thu ti\u1ec1n khi \u0111\u01a1n ho\u00e0n t\u1ea5t.")
    order.payment_status = Order.PaymentStatus.PAID
    order.payment_confirmed_at = timezone.now()
    order.save(update_fields=['payment_status', 'payment_confirmed_at', 'updated_at'])
    return order


# SS_PAYMENT_REPORT_V1 - Customer notification; payment status is unchanged.
@transaction.atomic
def report_payment_sent(order_id, *, actor):
    """Return True for a new report, False for an already submitted report.

    This MUST NOT set payment_status=paid; only staff can reconcile funds.
    A row lock makes repeated POST requests idempotent.
    """
    order = Order.objects.select_for_update().get(pk=order_id)
    if not actor.is_authenticated or not actor.is_active or order.user_id != actor.pk:
        raise ValidationError('Bạn không có quyền thông báo thanh toán cho đơn này.')
    if order.status == Order.Status.CANCELLED:
        raise ValidationError('Đơn đã hủy. Không thể thông báo chuyển khoản.')
    if order.payment_method not in (Order.PaymentMethod.BANK, Order.PaymentMethod.MOMO):
        raise ValidationError('Tính năng chỉ áp dụng cho đơn chuyển khoản ngân hàng hoặc MoMo.')
    if order.payment_status == Order.PaymentStatus.PAID:
        raise ValidationError('Cửa hàng đã xác nhận thanh toán cho đơn này.')
    if order.payment_status == Order.PaymentStatus.REFUND_DUE:
        raise ValidationError('Đơn đang chờ xử lý hoàn tiền.')
    if order.payment_reported_at is not None:
        return False
    order.payment_reported_at = timezone.now()
    order.save(update_fields=['payment_reported_at', 'updated_at'])
    return True


# SS_PAYMENT_REPORT_V1 - staff can clear a mistaken report after reconciliation.
@transaction.atomic
def clear_customer_payment_report(order_id, *, actor):
    if not actor.is_active or not actor.is_staff:
        raise ValidationError('Chỉ nhân viên quản trị được gỡ thông báo thanh toán.')
    order = Order.objects.select_for_update().get(pk=order_id)
    if order.payment_status in (Order.PaymentStatus.PAID, Order.PaymentStatus.REFUND_DUE):
        raise ValidationError('Không thể gỡ thông báo của đơn đã ghi nhận tiền.')
    if order.payment_reported_at is None:
        return False
    order.payment_reported_at = None
    order.save(update_fields=['payment_reported_at', 'updated_at'])
    return True
