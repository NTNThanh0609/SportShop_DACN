
"""Xac thuc webhook SePay va doi soat thanh toan SportShop."""

import hashlib
import hmac
import json
import logging
import os
import re
import time
from decimal import Decimal, InvalidOperation

from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from .models import Order


logger = logging.getLogger(__name__)

ORDER_CODE = re.compile(
    r"(?<![A-Z0-9])SPORTSHOP([1-9][0-9]*)(?![A-Z0-9])"
)


def get_order_id(payload):
    """Chi chap nhan giao dich co dung mot ma don hang."""

    content = str(payload.get("content") or "").upper()
    code = str(payload.get("code") or "").upper()

    matches = set(
        ORDER_CODE.findall(content + " " + code)
    )

    if len(matches) != 1:
        return None

    try:
        return int(next(iter(matches)))
    except (ValueError, OverflowError):
        return None


def verify_signature(request):
    """Xac thuc chu ky HMAC va chong request qua han."""

    secret = os.getenv("SEPAY_WEBHOOK_SECRET", "")

    if len(secret) < 24:
        return False

    timestamp = request.headers.get(
        "X-SePay-Timestamp", ""
    )

    signature = request.headers.get(
        "X-SePay-Signature", ""
    )

    if not timestamp.isascii() or not timestamp.isdecimal():
        return False

    if len(timestamp) > 15:
        return False

    if abs(int(time.time()) - int(timestamp)) > 300:
        return False

    if not re.fullmatch(
        r"sha256=[a-fA-F0-9]{64}", signature
    ):
        return False

    message = (
        timestamp.encode("ascii")
        + b"."
        + request.body
    )

    expected = "sha256=" + hmac.new(
        secret.encode("utf-8"),
        message,
        hashlib.sha256,
    ).hexdigest()

    return hmac.compare_digest(
        expected,
        signature.lower(),
    )


@csrf_exempt
@require_POST
def sepay_webhook(request):
    """Chi ghi nhan thanh toan tu webhook da xac thuc."""

    secret = os.getenv("SEPAY_WEBHOOK_SECRET", "")
    account = os.getenv("SPORTSHOP_BANK_ACCOUNT", "")

    if len(secret) < 24 or not account:
        return JsonResponse(
            {"success": False, "message": "Not configured"},
            status=503,
        )

    if (
        len(request.body) > 16384
        or not request.content_type.startswith("application/json")
    ):
        return JsonResponse(
            {"success": False, "message": "Invalid payload"},
            status=400,
        )

    if not verify_signature(request):
        return JsonResponse(
            {"success": False, "message": "Invalid signature"},
            status=401,
        )

    try:
        data = json.loads(request.body)

        if not isinstance(data, dict):
            raise ValueError("Expected JSON object")

    except (UnicodeError, ValueError):
        return JsonResponse(
            {"success": False, "message": "Invalid JSON"},
            status=400,
        )

    transaction_id = str(data.get("id") or "").strip()

    if not re.fullmatch(r"[0-9]{1,80}", transaction_id):
        return JsonResponse(
            {"success": False, "message": "Invalid transaction ID"},
            status=400,
        )

    # Chi xu ly tien chuyen vao.
    if str(data.get("transferType") or "").lower() != "in":
        return JsonResponse({
            "success": True,
            "matched": False,
        })

    # Kiem tra tai khoan nhan tien.
    received_account = re.sub(
        r"\s+", "",
        str(data.get("accountNumber") or ""),
    )

    expected_account = re.sub(
        r"\s+", "",
        account,
    )

    if not hmac.compare_digest(
        received_account,
        expected_account,
    ):
        logger.warning("SePay: unexpected bank account")
        return JsonResponse({
            "success": True,
            "matched": False,
        })

    order_id = get_order_id(data)

    if order_id is None:
        logger.warning("SePay: missing order code")
        return JsonResponse({
            "success": True,
            "matched": False,
        })

    try:
        amount = Decimal(str(data.get("transferAmount")))

        if (
            not amount.is_finite()
            or amount <= 0
            or amount != amount.to_integral_value()
        ):
            raise InvalidOperation("Invalid VND amount")

    except (InvalidOperation, TypeError, ValueError):
        return JsonResponse(
            {"success": False, "message": "Invalid amount"},
            status=400,
        )

    try:
        with transaction.atomic():

            # Khoa don hang de tranh xu ly dong thoi.
            order = (
                Order.objects
                .select_for_update()
                .filter(pk=order_id)
                .first()
            )

            if order is None:
                return JsonResponse({
                    "success": True,
                    "matched": False,
                })

            # Mot giao dich khong duoc gan cho nhieu don.
            reused = (
                Order.objects
                .filter(bank_transaction_id=transaction_id)
                .exclude(pk=order.pk)
                .exists()
            )

            if reused:
                logger.warning("SePay: transaction reused")
                return JsonResponse({
                    "success": True,
                    "matched": False,
                })

            # Webhook duoc gui lai: khong cap nhat lan hai.
            if (
                order.bank_transaction_id == transaction_id
                and order.payment_status == Order.PaymentStatus.PAID
            ):
                return JsonResponse({
                    "success": True,
                    "matched": True,
                    "duplicate": True,
                })

            # Kiem tra phuong thuc, trang thai va so tien.
            if (
                order.payment_method != Order.PaymentMethod.BANK
                or order.status == Order.Status.CANCELLED
                or order.payment_status != Order.PaymentStatus.PENDING
                or amount != order.total
            ):
                logger.warning(
                    "SePay: payment mismatch for order %s",
                    order_id,
                )
                return JsonResponse({
                    "success": True,
                    "matched": False,
                })

            # Chi xac nhan sau khi tat ca kiem tra dat.
            order.payment_status = Order.PaymentStatus.PAID
            order.payment_confirmed_at = timezone.now()
            order.bank_transaction_id = transaction_id

            order.save(update_fields=[
                "payment_status",
                "payment_confirmed_at",
                "bank_transaction_id",
                "updated_at",
            ])

    except IntegrityError:
        logger.warning("SePay: duplicate transaction race")
        return JsonResponse({
            "success": True,
            "matched": False,
        })

    return JsonResponse({
        "success": True,
        "matched": True,
        "paid": True,
    })


@never_cache
@login_required
@require_GET
def payment_status(request, pk):
    """Khach chi duoc xem trang thai don hang cua minh."""

    order = get_object_or_404(
        Order,
        pk=pk,
        user=request.user,
    )

    return JsonResponse({
        "paid": order.payment_status == Order.PaymentStatus.PAID,
        "payment_status": order.payment_status,
        "order_status": order.status,
    })
