
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from catalog.models import Product
from catalog.views import available_products

from .models import WishlistItem


def return_url(request):
    target = request.POST.get("next", "")

    if target and url_has_allowed_host_and_scheme(
        url=target,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return target

    return reverse("wishlist:list")


@login_required
def wishlist_list(request):
    products = (
        available_products()
        .filter(wishlist_entries__user=request.user)
        .order_by("-wishlist_entries__created_at")
    )

    return render(
        request,
        "wishlist/list.html",
        {"products": products},
    )


@login_required
@require_POST
def add_to_wishlist(request, product_id):
    product = get_object_or_404(
        Product,
        pk=product_id,
        is_active=True,
    )

    _, created = WishlistItem.objects.get_or_create(
        user=request.user,
        product=product,
    )

    if created:
        messages.success(
            request,
            "Đã thêm sản phẩm vào danh sách yêu thích.",
        )

    return redirect(return_url(request))


@login_required
@require_POST
def remove_from_wishlist(request, product_id):
    WishlistItem.objects.filter(
        user=request.user,
        product_id=product_id,
    ).delete()

    messages.success(
        request,
        "Đã bỏ sản phẩm khỏi danh sách yêu thích.",
    )

    return redirect(return_url(request))
