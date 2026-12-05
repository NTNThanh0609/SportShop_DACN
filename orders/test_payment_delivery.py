import uuid
from datetime import date
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from catalog.models import Category, Product, ProductVariant
from orders.models import Order
from orders.payment_delivery import (
    add_workdays,
    estimated_delivery_window,
    get_payment_instructions,
)
from orders.services import change_status, create_order, mark_payment_received


class PaymentDeliveryTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.customer = user_model.objects.create_user(
            username="payment_buyer", password="SecurePass123!"
        )
        self.staff = user_model.objects.create_user(
            username="payment_staff", password="SecurePass123!", is_staff=True
        )
        category = Category.objects.create(
            name="Shoes", slug="payment-test-shoes", sport_name="Football"
        )
        product = Product.objects.create(
            category=category, name="Payment test shoe", slug="payment-test-shoe"
        )
        self.variant = ProductVariant.objects.create(
            product=product, sku="PAYMENT-42", size="42", surface="TF",
            price=Decimal("350000"), stock=10
        )
        self.data = {
            "recipient_name": "Sample Customer",
            "phone": "0912345678",
            "address": "Ha Noi",
            "note": "",
        }

    def _make_order(self, method):
        return create_order(
            self.customer, uuid.uuid4(), {**self.data, "payment_method": method},
            {str(self.variant.pk): 1}
        )

    def _checkout(self, method):
        self.client.force_login(self.customer)
        add_response = self.client.post(
            reverse("cart:add"), {"variant_id": self.variant.pk, "quantity": 1}
        )
        self.assertEqual(add_response.status_code, 302)
        page = self.client.get(reverse("orders:checkout"))
        self.assertEqual(page.status_code, 200)
        key = self.client.session["checkout_key"]
        result = self.client.post(
            reverse("orders:checkout"),
            {**self.data, "payment_method": method, "checkout_key": key},
        )
        return result, key

    def test_delivery_window_skips_weekends(self):
        self.assertEqual(add_workdays(date(2026, 12, 5), 1), date(2026, 12, 7))
        self.assertEqual(
            estimated_delivery_window(date(2026, 12, 5)),
            (date(2026, 12, 9), date(2026, 12, 11)),
        )

    def test_checkout_page_has_three_methods_and_estimate(self):
        self.client.force_login(self.customer)
        self.client.post(
            reverse("cart:add"), {"variant_id": self.variant.pk, "quantity": 1}
        )
        page = self.client.get(reverse("orders:checkout"))
        self.assertContains(page, 'value="cod"')
        self.assertContains(page, 'value="bank"')
        self.assertContains(page, 'value="momo"')
        self.assertContains(page, 'estimated-delivery-window')

    def test_checkout_cod(self):
        response, _ = self._checkout("cod")
        self.assertEqual(response.status_code, 302)
        order = Order.objects.get()
        self.assertEqual(order.payment_method, Order.PaymentMethod.COD)
        self.assertEqual(order.payment_status, Order.PaymentStatus.UNPAID)
        self.assertIsNotNone(order.estimated_delivery_from)
        self.assertLessEqual(order.estimated_delivery_from, order.estimated_delivery_to)

    def test_checkout_bank(self):
        response, _ = self._checkout("bank")
        self.assertEqual(response.status_code, 302)
        order = Order.objects.get()
        self.assertEqual(order.payment_method, Order.PaymentMethod.BANK)
        self.assertEqual(order.payment_status, Order.PaymentStatus.PENDING)
        page = self.client.get(reverse("orders:detail", kwargs={"pk": order.pk}))
        self.assertContains(page, "SPORTSHOP")
        self.assertContains(page, "payment-status-value")

    def test_checkout_momo(self):
        response, _ = self._checkout("momo")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Order.objects.get().payment_status, Order.PaymentStatus.PENDING)

    def test_invalid_payment_method_creates_no_order(self):
        response, _ = self._checkout("not-a-payment-method")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Order.objects.count(), 0)
        self.variant.refresh_from_db()
        self.assertEqual(self.variant.stock, 10)

    def test_legacy_service_defaults_to_cod(self):
        order = create_order(
            self.customer, uuid.uuid4(), self.data,
            {str(self.variant.pk): 1},
        )
        self.assertEqual(order.payment_method, Order.PaymentMethod.COD)

    def test_invalid_service_method_is_rejected(self):
        with self.assertRaises(ValidationError):
            self._make_order("invalid")
        self.assertEqual(Order.objects.count(), 0)

    def test_checkout_retry_is_idempotent(self):
        first, key = self._checkout("bank")
        self.assertEqual(first.status_code, 302)
        second = self.client.post(
            reverse("orders:checkout"),
            {**self.data, "payment_method": "bank", "checkout_key": key},
        )
        self.assertEqual(second.status_code, 302)
        self.assertEqual(second.url, first.url)
        self.assertEqual(Order.objects.count(), 1)

    def test_prepay_must_be_confirmed_before_shipping(self):
        order = self._make_order("bank")
        change_status(order.pk, Order.Status.CONFIRMED, actor=self.staff, as_staff=True)
        with self.assertRaises(ValidationError):
            change_status(order.pk, Order.Status.SHIPPING, actor=self.staff, as_staff=True)
        mark_payment_received(order.pk, actor=self.staff)
        change_status(order.pk, Order.Status.SHIPPING, actor=self.staff, as_staff=True)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.SHIPPING)
        self.assertEqual(order.payment_status, Order.PaymentStatus.PAID)

    def test_only_staff_can_confirm_payment(self):
        order = self._make_order("momo")
        with self.assertRaises(ValidationError):
            mark_payment_received(order.pk, actor=self.customer)
        mark_payment_received(order.pk, actor=self.staff)
        order.refresh_from_db()
        self.assertIsNotNone(order.payment_confirmed_at)

    def test_paid_cancellation_requires_refund(self):
        order = self._make_order("bank")
        mark_payment_received(order.pk, actor=self.staff)
        change_status(order.pk, Order.Status.CANCELLED, actor=self.customer)
        order.refresh_from_db()
        self.assertEqual(order.payment_status, Order.PaymentStatus.REFUND_DUE)

    def test_cod_payment_requires_completed_order(self):
        order = self._make_order("cod")
        with self.assertRaises(ValidationError):
            mark_payment_received(order.pk, actor=self.staff)
        change_status(order.pk, Order.Status.CONFIRMED, actor=self.staff, as_staff=True)
        change_status(order.pk, Order.Status.SHIPPING, actor=self.staff, as_staff=True)
        change_status(order.pk, Order.Status.COMPLETED, actor=self.staff, as_staff=True)
        mark_payment_received(order.pk, actor=self.staff)
        order.refresh_from_db()
        self.assertEqual(order.payment_status, Order.PaymentStatus.PAID)

    def test_recipient_info_is_optional_and_read_from_env(self):
        order = self._make_order("bank")
        with patch.dict("os.environ", {
            "SPORTSHOP_BANK_NAME": "Example Bank",
            "SPORTSHOP_BANK_ACCOUNT": "123456789",
            "SPORTSHOP_BANK_OWNER": "SPORT SHOP",
        }):
            data = get_payment_instructions(order)
        self.assertTrue(data["configured"])
        self.assertEqual(data["content"], f"SPORTSHOP{order.pk}")
