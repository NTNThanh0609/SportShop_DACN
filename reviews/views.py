from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.template.loader import render_to_string
from django.views.decorators.http import require_POST

from catalog.models import Product

from .forms import ReviewForm
from .models import Review
from .services import product_reviews_context


def review_return_url(product):
    """Non-JavaScript fallback: bring visitor to the reviews section."""
    return product.get_absolute_url() + "#reviews"


def is_ajax(request):
    return request.headers.get("X-Requested-With") == "XMLHttpRequest"


def review_json(request, product, *, ok, notice, form=None, status=200):
    """Render only the reviews area; the rest of the page stays intact."""
    context = {"product": product}
    context.update(product_reviews_context(request, product))
    context["review_feedback"] = notice
    context["review_feedback_error"] = not ok
    if form is not None:
        # Keep the submitted values and show field errors when validation fails.
        context["review_form"] = form

    html = render_to_string(
        "reviews/_section.html", context, request=request
    )
    return JsonResponse({"ok": ok, "html": html}, status=status)


@login_required
@require_POST
def save_review(request, slug):
    product = get_object_or_404(Product, slug=slug, is_active=True)
    existing = Review.objects.filter(product=product, user=request.user).first()
    form = ReviewForm(request.POST, instance=existing)

    if not form.is_valid():
        notice = (
            "Đánh giá chưa hợp lệ. Hãy chọn 1–5 sao và viết "
            "nhận xét từ 10 đến 1000 ký tự."
        )
        if is_ajax(request):
            return review_json(
                request, product, ok=False, notice=notice,
                form=form, status=400,
            )
        messages.error(request, notice)
        return redirect(review_return_url(product))

    with transaction.atomic():
        review, _ = Review.objects.update_or_create(
            user=request.user,
            product=product,
            defaults={
                "rating": form.cleaned_data["rating"],
                "comment": form.cleaned_data["comment"],
            },
        )

    notice = "Đã lưu đánh giá sản phẩm của bạn."
    if not review.is_visible:
        notice = (
            "Đã lưu đánh giá. Nhận xét này hiện đang được "
            "quản trị viên ẩn khỏi danh sách công khai."
        )

    if is_ajax(request):
        return review_json(request, product, ok=True, notice=notice)

    messages.success(request, notice)
    return redirect(review_return_url(product))


@login_required
@require_POST
def delete_review(request, slug):
    product = get_object_or_404(Product, slug=slug, is_active=True)
    deleted, _ = Review.objects.filter(product=product, user=request.user).delete()

    notice = (
        "Đã xóa đánh giá của bạn."
        if deleted else "Bạn chưa có đánh giá cho sản phẩm này."
    )
    if is_ajax(request):
        return review_json(request, product, ok=True, notice=notice)

    if deleted:
        messages.success(request, notice)
    else:
        messages.info(request, notice)
    return redirect(review_return_url(product))
