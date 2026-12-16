"""Payment display helpers and delivery estimates."""

import os
import re
from datetime import timedelta
from urllib.parse import urlencode

from django.utils import timezone


MIN_WORKDAYS = 3
MAX_WORKDAYS = 5


def add_workdays(start_date, days):
    """Tinh ngay lam viec, khong bao gom thu Bay va Chu nhat."""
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
    """Du kien thoi gian giao hang tu 3 den 5 ngay lam viec."""
    start_date = start_date or timezone.localdate()

    return (
        add_workdays(start_date, MIN_WORKDAYS),
        add_workdays(start_date, MAX_WORKDAYS),
    )


def get_payment_instructions(order):
    """Lay thong tin thanh toan va tao VietQR dong cho don hang."""

    info = {
        "configured": False,
        "bank_name": "",
        "account": "",
        "owner": "",
        "wallet": "",
        "content": f"SPORTSHOP{order.pk}",
        "qr_url": "",
    }

    # 1. Thanh toan ngan hang
    if order.payment_method == "bank":
        info.update({
            "bank_name": os.getenv(
                "SPORTSHOP_BANK_NAME", ""
            ).strip(),
            "account": os.getenv(
                "SPORTSHOP_BANK_ACCOUNT", ""
            ).strip(),
            "owner": os.getenv(
                "SPORTSHOP_BANK_OWNER", ""
            ).strip(),
        })

        info["configured"] = bool(
            info["bank_name"]
            and info["account"]
            and info["owner"]
        )

    # 2. Thanh toan MoMo
    elif order.payment_method == "momo":
        info.update({
            "wallet": os.getenv(
                "SPORTSHOP_MOMO_PHONE", ""
            ).strip(),
            "owner": os.getenv(
                "SPORTSHOP_MOMO_OWNER", ""
            ).strip(),
        })

        info["configured"] = bool(
            info["wallet"] and info["owner"]
        )

    # 3. Tao VietQR dong cho ngan hang
    if order.payment_method == "bank" and info["configured"]:
        bank_bin = os.getenv(
            "SPORTSHOP_BANK_BIN", ""
        ).strip()

        account = info["account"]

        valid_bank = re.fullmatch(
            r"[0-9]{6}", bank_bin
        )

        valid_account = re.fullmatch(
            r"[A-Za-z0-9]{3,19}", account
        )

        if (
            valid_bank
            and valid_account
            and int(order.total) > 0
        ):
            params = urlencode({
                "amount": str(int(order.total)),
                "addInfo": info["content"],
                "accountName": info["owner"],
            })

            info["qr_url"] = (
                f"https://img.vietqr.io/image/"
                f"{bank_bin}-{account}-compact2.png?{params}"
            )

    return info