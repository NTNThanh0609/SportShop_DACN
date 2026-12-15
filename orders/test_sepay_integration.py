
import hashlib
import hmac
import json
import os
import time

from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Order


TEST_SECRET = "sportshop-test-secret-at-least-32-characters"
TEST_ACCOUNT = "999888777"


@patch.dict(
    os.environ,
    {
        "SEPAY_WEBHOOK_SECRET": TEST_SECRET,
        "SPORTSHOP_BANK_ACCOUNT": TEST_ACCOUNT,
    },
)
class SePayIntegrationTests(TestCase):

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="sepay_test_user",
            password="TestPassword123!",
        )

        self.order = Order.objects.create(
            user=self.user,
            recipient_name="Khach hang thu nghiem",
            phone="0900000000",
            address="Da Nang",
            payment_method=Order.PaymentMethod.BANK,
            payment_status=Order.PaymentStatus.PENDING,
            total=Decimal("495000"),
        )

        self.webhook_url = reverse("orders:sepay_webhook")

    def send_webhook(
        self,
        transaction_id=900001,
        amount=495000,
        order_id=None,
        signature_valid=True,
    ):
        if order_id is None:
            order_id = self.order.pk

        payload = {
            "id": transaction_id,
            "accountNumber": TEST_ACCOUNT,
            "transferType": "in",
            "transferAmount": amount,
            "content": f"SPORTSHOP{order_id}",
        }

        body = json.dumps(payload).encode("utf-8")
        timestamp = str(int(time.time()))

        message = timestamp.encode() + b"." + body

        signature = "sha256=" + hmac.new(
            TEST_SECRET.encode(),
            message,
            hashlib.sha256,
        ).hexdigest()

        if not signature_valid:
            signature = "sha256=" + "0" * 64

        return self.client.post(
            self.webhook_url,
            data=body,
            content_type="application/json",
            HTTP_X_SEPAY_TIMESTAMP=timestamp,
            HTTP_X_SEPAY_SIGNATURE=signature,
        )

    # TEST 1: Nhan dung tien, don chuyen sang PAID
    def test_valid_payment_marks_order_paid(self):
        response = self.send_webhook()

        self.assertEqual(response.status_code, 200)

        self.order.refresh_from_db()

        self.assertEqual(
            self.order.payment_status,
            Order.PaymentStatus.PAID,
        )

        self.assertEqual(
            self.order.bank_transaction_id,
            "900001",
        )

        self.assertIsNotNone(
            self.order.payment_confirmed_at
        )

    # TEST 2: Gui webhook trung khong xu ly lan hai
    def test_duplicate_webhook(self):
        self.send_webhook()
        response = self.send_webhook()

        self.order.refresh_from_db()

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["duplicate"])

        self.assertEqual(
            self.order.payment_status,
            Order.PaymentStatus.PAID,
        )

    # TEST 3: Chuyen thieu tien khong duoc xac nhan
    def test_wrong_amount_not_paid(self):
        response = self.send_webhook(amount=400000)

        self.order.refresh_from_db()

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["matched"])

        self.assertEqual(
            self.order.payment_status,
            Order.PaymentStatus.PENDING,
        )

    # TEST 4: Don da huy khong duoc tu dong xac nhan
    def test_cancelled_order_not_paid(self):
        self.order.status = Order.Status.CANCELLED
        self.order.save(update_fields=["status"])

        response = self.send_webhook()

        self.order.refresh_from_db()

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            self.order.payment_status,
            Order.PaymentStatus.PENDING,
        )

    # TEST 5: Khong dung mot giao dich cho hai don
    def test_transaction_cannot_pay_two_orders(self):
        self.send_webhook(transaction_id=900001)

        second_order = Order.objects.create(
            user=self.user,
            recipient_name="Khach hang thu nghiem",
            phone="0900000001",
            address="Da Nang",
            payment_method=Order.PaymentMethod.BANK,
            payment_status=Order.PaymentStatus.PENDING,
            total=Decimal("495000"),
        )

        response = self.send_webhook(
            transaction_id=900001,
            order_id=second_order.pk,
        )

        second_order.refresh_from_db()

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["matched"])

        self.assertEqual(
            second_order.payment_status,
            Order.PaymentStatus.PENDING,
        )

    # TEST 6: Chu ky gia mao khong duoc cap nhat don
    def test_fake_signature_not_paid(self):
        response = self.send_webhook(
            signature_valid=False
        )

        self.order.refresh_from_db()

        self.assertEqual(response.status_code, 401)

        self.assertEqual(
            self.order.payment_status,
            Order.PaymentStatus.PENDING,
        )

    # TEST 7: Khach chi duoc xem trang thai don cua minh
    def test_payment_status_owner_only(self):
        url = reverse(
            "orders:payment_status",
            args=[self.order.pk],
        )

        # Chua dang nhap
        response = self.client.get(url)
        self.assertEqual(response.status_code, 302)

        # Nguoi khac dang nhap
        other = get_user_model().objects.create_user(
            username="other_sepay_user",
            password="TestPassword123!",
        )

        self.client.force_login(other)

        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)

        # Chu don hang
        self.client.force_login(self.user)

        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["paid"])
