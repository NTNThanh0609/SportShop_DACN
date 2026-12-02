from decimal import Decimal
from catalog.models import ProductVariant

CART_KEY = 'sportshop_cart'


def raw_cart(request):
    return request.session.get(CART_KEY, {})


def cart_lines(request):
    raw = raw_cart(request)
    variants = ProductVariant.objects.select_related('product', 'product__category').filter(pk__in=raw.keys())
    result, total = [], Decimal('0')
    for variant in variants:
        try:
            qty = int(raw.get(str(variant.pk), 0))
        except (ValueError, TypeError):
            continue
        if qty <= 0:
            continue
        subtotal = variant.price * qty
        result.append({'variant': variant, 'qty': qty, 'subtotal': subtotal,
                       'available': variant.is_active and variant.product.is_active and qty <= variant.stock})
        total += subtotal
    result.sort(key=lambda ln: ln['variant'].pk)
    return result, total
