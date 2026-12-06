
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from .models import Order, OrderStatusHistory
from .services import change_status


class OrderStatusHistoryTests(TestCase):

    def setUp(self):
        User = get_user_model()

        self.buyer = User.objects.create_user(
            username="history_buyer",
            password="TestPassword123!",
        )

        self.other = User.objects.create_user(
            username="history_other",
            password="TestPassword123!",
        )

        self.staff = User.objects.create_user(
            username="history_staff",
            password="TestPassword123!",
            is_staff=True,
        )

        self.order = Order.objects.create(
            user=self.buyer,
            recipient_name="Khach hang",
            phone="0912345678",
            address="Ha Tinh",
            payment_method=Order.PaymentMethod.COD,
            payment_status=Order.PaymentStatus.UNPAID,
        )

    def test_staff_transitions_create_history(self):
        stages = [
            Order.Status.CONFIRMED,
            Order.Status.SHIPPING,
            Order.Status.COMPLETED,
        ]

        for stage in stages:
            change_status(
                self.order.pk,
                stage,
                actor=self.staff,
                as_staff=True,
            )

        history = list(self.order.status_history.all())

        self.assertEqual(len(history), 3)

        self.assertEqual(
            [event.to_status for event in history],
            stages,
        )

        self.assertEqual(
            history[0].from_status,
            Order.Status.PENDING,
        )

        for event in history:
            self.assertIsNotNone(event.changed_at)
            self.assertEqual(event.changed_by_id, self.staff.pk)
            self.assertEqual(
                event.source,
                OrderStatusHistory.Source.STAFF,
            )

    def test_customer_cancellation_creates_history(self):
        change_status(
            self.order.pk,
            Order.Status.CANCELLED,
            actor=self.buyer,
        )

        event = self.order.status_history.get()

        self.assertEqual(
            event.to_status,
            Order.Status.CANCELLED,
        )
        self.assertEqual(
            event.source,
            OrderStatusHistory.Source.CUSTOMER,
        )

    def test_invalid_transition_does_not_create_history(self):
        with self.assertRaises(ValidationError):
            change_status(
                self.order.pk,
                Order.Status.COMPLETED,
                actor=self.staff,
                as_staff=True,
            )

        self.assertEqual(
            self.order.status_history.count(),
            0,
        )

    def test_customer_can_view_own_history(self):
        change_status(
            self.order.pk,
            Order.Status.CONFIRMED,
            actor=self.staff,
            as_staff=True,
        )

        self.client.force_login(self.buyer)

        response = self.client.get(
            reverse(
                "orders:detail",
                args=[self.order.pk],
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "data-order-history")
        self.assertContains(
            response,
            'data-history-state="confirmed"',
        )

    def test_other_customer_cannot_view_history(self):
        self.client.force_login(self.other)

        response = self.client.get(
            reverse(
                "orders:detail",
                args=[self.order.pk],
            )
        )

        self.assertEqual(response.status_code, 404)
