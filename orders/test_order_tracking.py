# SPORTSHOP_ORDER_TRACKING_V1 - UI tests for the order detail timeline.
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Order


class OrderTrackingTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.buyer = user_model.objects.create_user(
            username='tracking_buyer', password='TrackingPassword_123!'
        )
        self.other = user_model.objects.create_user(
            username='tracking_other', password='TrackingPassword_123!'
        )
        self.order = Order.objects.create(
            user=self.buyer,
            recipient_name='Buyer', phone='0912345678', address='Demo address',
            payment_method=Order.PaymentMethod.COD,
            payment_status=Order.PaymentStatus.UNPAID,
        )
        self.url = reverse('orders:detail', args=[self.order.pk])
        self.client.force_login(self.buyer)

    def test_each_order_state_has_one_current_step(self):
        stages = [
            Order.Status.PENDING, Order.Status.CONFIRMED,
            Order.Status.SHIPPING, Order.Status.COMPLETED,
        ]
        for stage in stages:
            with self.subTest(status=stage):
                self.order.status = stage
                self.order.save(update_fields=['status'])
                response = self.client.get(self.url)
                self.assertEqual(response.status_code, 200)
                html = response.content.decode('utf-8')
                self.assertIn('data-order-tracking', html)
                self.assertIn('data-order-status="%s"' % stage, html)
                self.assertEqual(html.count('class="ssod__track-step '), 4)
                self.assertEqual(html.count('aria-current="step"'), 1)
                self.assertIn('data-stage="%s"' % stage, html)

    def test_pending_paid_still_pending_in_timeline(self):
        self.order.payment_status = Order.PaymentStatus.PAID
        self.order.save(update_fields=['payment_status'])
        response = self.client.get(self.url)
        self.assertContains(response, 'data-order-status="pending"')
        self.assertContains(response, 'aria-current="step"', count=1)

    def test_cancelled_shows_notice_without_active_progress(self):
        self.order.status = Order.Status.CANCELLED
        self.order.payment_status = Order.PaymentStatus.REFUND_DUE
        self.order.save(update_fields=['status', 'payment_status'])
        response = self.client.get(self.url)
        self.assertContains(response, 'ssod__track--cancelled')
        self.assertContains(response, 'ssod__track-refund')
        self.assertNotContains(response, 'aria-current="step"')

    def test_other_user_cannot_view_order_progress(self):
        self.client.force_login(self.other)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 404)
