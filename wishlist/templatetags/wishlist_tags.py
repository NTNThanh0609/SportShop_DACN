
from django import template
from wishlist.models import WishlistItem

register = template.Library()


@register.simple_tag(takes_context=True)
def is_favorite(context, product):
    request = context.get("request")

    if request is None or not request.user.is_authenticated:
        return False

    if not hasattr(request, "_wishlist_product_ids"):
        request._wishlist_product_ids = set(
            WishlistItem.objects.filter(
                user=request.user
            ).values_list("product_id", flat=True)
        )

    return product.pk in request._wishlist_product_ids
