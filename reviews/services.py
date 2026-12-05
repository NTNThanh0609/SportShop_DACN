from django.db.models import Avg, Count

from .forms import ReviewForm
from .models import Review


def product_reviews_context(request, product):
    """Lay nhan xet trong mot it truy van; khong thay doi query cac trang khac."""
    public_reviews = Review.objects.filter(product=product, is_visible=True)
    summary = public_reviews.aggregate(average=Avg("rating"), count=Count("id"))

    my_review = None
    if request.user.is_authenticated:
        my_review = Review.objects.filter(product=product, user=request.user).first()

    return {
        "review_summary": summary,
        "review_items": public_reviews.select_related("user")[:8],
        "my_review": my_review,
        "review_form": ReviewForm(instance=my_review) if request.user.is_authenticated else None,
    }
