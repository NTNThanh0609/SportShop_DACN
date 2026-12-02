from .services import raw_cart


def cart_count(request):
    count = 0
    for val in raw_cart(request).values():
        try:
            count += max(0, int(val))
        except (TypeError, ValueError):
            continue
    return {'cart_count': count}
