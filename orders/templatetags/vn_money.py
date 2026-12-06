from decimal import Decimal, InvalidOperation
from django import template

register = template.Library()


@register.filter(name="vnd")
def vnd(value):
    """Hien thi so tien theo dinh dang Viet Nam."""
    if value is None or value == "":
        return "—"

    try:
        amount = Decimal(str(value))

        if not amount.is_finite():
            return "—"

        formatted = f"{int(amount):,}".replace(",", ".")
        return f"{formatted} đ"

    except (InvalidOperation, ValueError, TypeError, OverflowError):
        return "—"