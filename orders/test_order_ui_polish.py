"""UI-only regression tests. No new database fields required."""
from datetime import date
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from .models import Order


class OrderUIPolishTests(TestCase):
    def setUp(self):
        User = get_user_model()
        buyer = User.objects.create_user(username='ui_polish_buyer', password='UiPolish-123456!')
        self.order = Order.objects.create(
            user=buyer, recipient_name='Buyer', phone='0912345678',
            address='Test address', payment_method=Order.PaymentMethod.BANK,
            payment_status=Order.PaymentStatus.PENDING,
            estimated_delivery_from=date(2026, 12, 9),
            estimated_delivery_to=date(2026, 12, 11),
        )
        self.client.force_login(buyer)
        self.url = reverse('orders:detail', args=[self.order.pk])

    def html_for_status(self, status):
        self.order.status = status
        self.order.save(update_fields=['status'])
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        return response.content.decode('utf-8')

    def test_pending_shows_estimated_delivery(self):
        html = self.html_for_status(Order.Status.PENDING)
        self.assertIn('Giao h\u00e0ng d\u1ef1 ki\u1ebfn', html)
        self.assertIn('09/12/2026', html)
        self.assertIn('11/12/2026', html)

    def test_completed_shows_completed_instead_of_estimate(self):
        html = self.html_for_status(Order.Status.COMPLETED)
        self.assertIn('ssod__delivery-window--complete', html)
        self.assertIn('H\u1ec7 th\u1ed1ng ch\u01b0a l\u01b0u ng\u00e0y giao th\u1ef1c t\u1ebf.', html)
        self.assertNotIn('Giao h\u00e0ng d\u1ef1 ki\u1ebfn', html)

    def test_cancelled_shows_cancelled_not_date(self):
        html = self.html_for_status(Order.Status.CANCELLED)
        self.assertIn('ssod__delivery-window--cancelled', html)
        self.assertNotIn('Giao h\u00e0ng d\u1ef1 ki\u1ebfn', html)

    def test_payment_status_has_one_id(self):
        for state in (Order.Status.PENDING, Order.Status.COMPLETED):
            with self.subTest(status=state):
                html = self.html_for_status(state)
                self.assertEqual(html.count('id="payment-status-value"'), 1)
                self.assertIn('ssod__card-kicker">THANH TO\u00c1N</span>', html)
