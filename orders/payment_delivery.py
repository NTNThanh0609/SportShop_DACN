"""Payment display helpers and an indicative delivery window.

The checkout flow is an educational demo. No money is collected by this code.
"""
import os
from datetime import timedelta

from django.utils import timezone


MIN_WORKDAYS = 3
MAX_WORKDAYS = 5


def add_workdays(start_date, days):
    """Count Monday-Friday only; public holidays are not included in this model."""
    if days < 0:
        raise ValueError("days must be nonnegative")
    current = start_date
    remaining = days
    while remaining:
        current += timedelta(days=1)
        if current.weekday() < 5:
            remaining -= 1
    return current


def estimated_delivery_window(start_date=None):
    """An indicative 3-5 working-day window, never a courier promise."""
    start_date = start_date or timezone.localdate()
    return (
        add_workdays(start_date, MIN_WORKDAYS),
        add_workdays(start_date, MAX_WORKDAYS),
    )


def get_payment_instructions(order):
    """Optional public recipient details. Never include passwords/API keys."""
    info = {
        "configured": False,
        "bank_name": "",
        "account": "",
        "owner": "",
        "wallet": "",
        "content": f"SPORTSHOP{order.pk}",
    }
    if order.payment_method == "bank":
        info.update({
            "bank_name": os.getenv("SPORTSHOP_BANK_NAME", "").strip(),
            "account": os.getenv("SPORTSHOP_BANK_ACCOUNT", "").strip(),
            "owner": os.getenv("SPORTSHOP_BANK_OWNER", "").strip(),
        })
        info["configured"] = bool(
            info["bank_name"] and info["account"] and info["owner"]
        )
    elif order.payment_method == "momo":
        info.update({
            "wallet": os.getenv("SPORTSHOP_MOMO_PHONE", "").strip(),
            "owner": os.getenv("SPORTSHOP_MOMO_OWNER", "").strip(),
        })
        info["configured"] = bool(info["wallet"] and info["owner"])
    return info
