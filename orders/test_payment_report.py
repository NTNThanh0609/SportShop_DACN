# SS_PAYMENT_REPORT_V1
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from .models import Order
from .services import change_status, mark_payment_received
from django.core.exceptions import ValidationError


class CustomerPaymentNoticeTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.buyer = User.objects.create_user(username='notice_buyer', password='Pass-321strong!')
        self.other = User.objects.create_user(username='notice_other', password='Pass-321strong!')
        self.staff = User.objects.create_user(username='notice_staff', password='Pass-321strong!', is_staff=True)
        self.order = Order.objects.create(
            user=self.buyer,
            recipient_name='Nguoi Mua', phone='0912345678', address='Ha Noi',
            total=Decimal('450000'), payment_method=Order.PaymentMethod.BANK,
            payment_status=Order.PaymentStatus.PENDING,
        )
        self.url = reverse('orders:report_payment', args=[self.order.pk])

    def test_report_does_not_set_paid(self):
        self.client.force_login(self.buyer)
        result = self.client.post(self.url)
        self.assertEqual(result.status_code, 302)
        self.order.refresh_from_db()
        self.assertIsNotNone(self.order.payment_reported_at)
        self.assertEqual(self.order.payment_status, Order.PaymentStatus.PENDING)
        self.assertIsNone(self.order.payment_confirmed_at)
        self.assertEqual(self.order.total, Decimal('450000'))

    def test_repeat_post_is_idempotent(self):
        self.client.force_login(self.buyer)
        self.client.post(self.url)
        self.order.refresh_from_db()
        timestamp = self.order.payment_reported_at
        self.client.post(self.url)
        self.order.refresh_from_db()
        self.assertEqual(self.order.payment_reported_at, timestamp)

    def test_other_user_cannot_report(self):
        self.client.force_login(self.other)
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, 404)
        self.order.refresh_from_db()
        self.assertIsNone(self.order.payment_reported_at)

    def test_get_cannot_report(self):
        self.client.force_login(self.buyer)
        self.assertEqual(self.client.get(self.url).status_code, 405)
        self.order.refresh_from_db()
        self.assertIsNone(self.order.payment_reported_at)

    def test_cod_cannot_report(self):
        self.order.payment_method = Order.PaymentMethod.COD
        self.order.payment_status = Order.PaymentStatus.UNPAID
        self.order.save(update_fields=['payment_method', 'payment_status'])
        self.client.force_login(self.buyer)
        self.client.post(self.url)
        self.order.refresh_from_db()
        self.assertIsNone(self.order.payment_reported_at)

    def test_cancelled_cannot_report(self):
        self.order.status = Order.Status.CANCELLED
        self.order.save(update_fields=['status'])
        self.client.force_login(self.buyer)
        self.client.post(self.url)
        self.order.refresh_from_db()
        self.assertIsNone(self.order.payment_reported_at)

    def test_staff_alone_marks_paid(self):
        self.client.force_login(self.buyer)
        self.client.post(self.url)
        self.order.refresh_from_db()
        self.assertEqual(self.order.payment_status, Order.PaymentStatus.PENDING)
        mark_payment_received(self.order.pk, actor=self.staff)
        self.order.refresh_from_db()
        self.assertEqual(self.order.payment_status, Order.PaymentStatus.PAID)
        self.assertIsNotNone(self.order.payment_confirmed_at)

    def test_cannot_cancel_self_after_report(self):
        self.client.force_login(self.buyer)
        self.client.post(self.url)
        with self.assertRaises(ValidationError):
            change_status(self.order.pk, Order.Status.CANCELLED, actor=self.buyer)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.PENDING)

    def test_staff_can_clear_false_report(self):
        self.client.force_login(self.buyer)
        self.client.post(self.url)
        self.order.refresh_from_db()
        self.assertIsNotNone(self.order.payment_reported_at)
        from .services import clear_customer_payment_report
        self.assertTrue(clear_customer_payment_report(self.order.pk, actor=self.staff))
        self.order.refresh_from_db()
        self.assertIsNone(self.order.payment_reported_at)
        self.assertEqual(self.order.payment_status, Order.PaymentStatus.PENDING)

    def test_customer_cannot_clear_own_report(self):
        self.client.force_login(self.buyer)
        self.client.post(self.url)
        from .services import clear_customer_payment_report
        with self.assertRaises(ValidationError):
            clear_customer_payment_report(self.order.pk, actor=self.buyer)
        self.order.refresh_from_db()
        self.assertIsNotNone(self.order.payment_reported_at)
