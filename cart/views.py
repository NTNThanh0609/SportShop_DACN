from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from catalog.models import ProductVariant
from .services import CART_KEY, cart_lines, raw_cart


def detail(request):
    lines, total = cart_lines(request)
    return render(request, 'cart/detail.html', {'lines': lines, 'total': total})


@require_POST
def add(request):
    variant_id = request.POST.get('variant_id', '')
    if not variant_id.isdigit():
        messages.error(request, 'Vui lòng chọn biến thể hợp lệ.')
        return redirect('catalog:products')
    variant = get_object_or_404(
        ProductVariant.objects.select_related('product'),
        pk=int(variant_id), is_active=True, product__is_active=True,
    )
    try:
        qty = int(request.POST.get('quantity', '1'))
    except ValueError:
        qty = 0
    current = raw_cart(request).copy()
    existing = int(current.get(str(variant.pk), 0))
    if qty <= 0 or qty > 100 or existing + qty > variant.stock:
        messages.error(request, 'Số lượng không hợp lệ hoặc vượt tồn kho.')
    else:
        current[str(variant.pk)] = existing + qty
        request.session[CART_KEY] = current
        messages.success(request, 'Đã thêm vào giỏ hàng.')
    return redirect('cart:detail')


@require_POST
def update(request, variant_id):
    cart = raw_cart(request).copy()
    key = str(variant_id)
    if key not in cart:
        return redirect('cart:detail')
    try:
        qty = int(request.POST.get('quantity', '0'))
    except ValueError:
        qty = -1
    if qty == 0:
        cart.pop(key, None)
    elif qty < 0 or qty > 100:
        messages.error(request, 'Số lượng phải từ 1 đến 100.')
    else:
        variant = get_object_or_404(ProductVariant, pk=variant_id)
        if qty > variant.stock or not variant.is_active or not variant.product.is_active:
            messages.error(request, 'Không đủ hàng hoặc biến thể ngừng bán.')
        else:
            cart[key] = qty
    request.session[CART_KEY] = cart
    return redirect('cart:detail')
