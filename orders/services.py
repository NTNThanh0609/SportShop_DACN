"""Mọi thay đổi đơn/tồn kho thực hiện tại máy chủ, trong một DB transaction."""
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import transaction
from catalog.models import ProductVariant
from .models import Order, OrderItem


@transaction.atomic
def create_order(user, request_key, data, cart):
    if not cart:
        raise ValidationError('Giỏ hàng đang trống.')
    # Khóa các SKU theo thứ tự tăng dần nhằm hạn chế deadlock.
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
    if as_staff:
        if not actor.is_active or not actor.is_staff:
            raise ValidationError('Chỉ nhân viên quản trị mới có quyền này.')
    else:
        if order.user_id != actor.pk or new_status != Order.Status.CANCELLED or order.status != Order.Status.PENDING:
            raise ValidationError('Bạn chỉ được hủy đơn của mình khi còn chờ xác nhận.')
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
    order.status = new_status
    order.save(update_fields=['status', 'updated_at'])
    return order
