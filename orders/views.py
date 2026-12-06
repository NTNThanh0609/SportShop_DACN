import uuid
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from cart.services import CART_KEY, cart_lines, raw_cart
from .forms import CheckoutForm
from .models import Order
from .services import change_status, create_order, report_payment_sent
from .payment_delivery import estimated_delivery_window, get_payment_instructions


@login_required
def checkout(request):
    # Kiểm tra idempotency trước giỏ hàng: gửi lại POST sau khi giỏ đã xóa
    # vẫn trả đúng đơn được tạo trước đó, không tạo đơn thứ hai.
    key = ''
    parsed_key = None
    if request.method == 'POST':
        key = request.POST.get('checkout_key', '')
        try:
            parsed_key = uuid.UUID(key)
        except (ValueError, AttributeError, TypeError):
            messages.error(request, 'Mã yêu cầu đặt hàng không hợp lệ.')
            return redirect('cart:detail')
        existing = Order.objects.filter(user=request.user, request_key=parsed_key).first()
        if existing:
            return redirect('orders:detail', pk=existing.pk)
        if key != request.session.get('checkout_key'):
            messages.error(request, 'Phiên đặt hàng không hợp lệ. Vui lòng mở lại giỏ hàng.')
            return redirect('cart:detail')

    lines, total = cart_lines(request)
    if not lines:
        messages.error(request, 'Giỏ hàng đang trống.')
        return redirect('catalog:products')
    eta_from, eta_to = estimated_delivery_window()
    if request.method == 'GET':
        request.session['checkout_key'] = str(uuid.uuid4())
        form = CheckoutForm(initial={'recipient_name': request.user.first_name})
        return render(request, 'orders/checkout.html', {
            'form': form, 'lines': lines, 'total': total,
            'checkout_key': request.session['checkout_key'], 'eta_from': eta_from, 'eta_to': eta_to,
        })
    form = CheckoutForm(request.POST)
    if form.is_valid():
        try:
            order = create_order(request.user, parsed_key, form.cleaned_data, raw_cart(request))
        except (ValidationError, ValueError) as exc:
            messages.error(request, '; '.join(exc.messages) if isinstance(exc, ValidationError) else str(exc))
        except IntegrityError:
            existing = Order.objects.filter(user=request.user, request_key=parsed_key).first()
            if existing:
                return redirect('orders:detail', pk=existing.pk)
            messages.error(request, 'Không thể tạo đơn. Vui lòng thử lại.')
        else:
            request.session.pop(CART_KEY, None)
            request.session.pop('checkout_key', None)
            messages.success(request, f'Đã tạo đơn hàng #{order.pk} thành công.')
            return redirect('orders:detail', pk=order.pk)
    return render(request, 'orders/checkout.html', {
        'form': form, 'lines': lines, 'total': total, 'checkout_key': key, 'eta_from': eta_from, 'eta_to': eta_to,
    })


@login_required
def order_list(request):
    return render(request, 'orders/list.html', {'orders': request.user.orders.all()})


@login_required
def order_detail(request, pk):
    order = get_object_or_404(Order.objects.prefetch_related(
    'items',
    'status_history',
), 
                              pk=pk, user=request.user)
    return render(request, 'orders/detail.html', {'order': order, 'transfer_info': get_payment_instructions(order)})


@require_POST
@login_required
def cancel_order(request, pk):
    get_object_or_404(Order, pk=pk, user=request.user)
    try:
        cancelled = change_status(pk, Order.Status.CANCELLED, actor=request.user)
        if cancelled.payment_status == Order.PaymentStatus.REFUND_DUE:
            messages.warning(request, "\u0110\u01a1n đã ghi nhận tiền, cần hoàn tiền thủ công.")
        messages.success(request, 'Đã hủy đơn, tồn kho được hoàn lại.')
    except (ValidationError, Order.DoesNotExist) as exc:
        messages.error(request, str(exc))
    return redirect('orders:detail', pk=pk)


# SS_PAYMENT_REPORT_V1 - only the owner can report a transfer.
@login_required
@require_POST
def report_payment(request, pk):
    get_object_or_404(Order, pk=pk, user=request.user)
    try:
        created = report_payment_sent(pk, actor=request.user)
    except ValidationError as exc:
        messages.error(request, '; '.join(exc.messages))
    else:
        if created:
            messages.success(
                request,
                'Đã gửi thông báo thanh toán. Cửa hàng sẽ kiểm tra tiền thực nhận trước khi xác nhận.'
            )
        else:
            messages.info(request, 'Bạn đã gửi thông báo cho đơn này trước đó. Vui lòng chờ đối soát.')
    return redirect('orders:detail', pk=pk)
