import uuid
from decimal import Decimal
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse
from catalog.models import Category, Product, ProductVariant
from .models import Order, OrderItem
from .services import create_order, change_status


class OrderTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='member1', password='Pass#VeryStrong001')
        cat = Category.objects.create(name='Giày', slug='shoes', sport_name='Bóng đá')
        p = Product.objects.create(category=cat, name='Giày mẫu', slug='giay-mau')
        self.variant = ProductVariant.objects.create(product=p, sku='SHOE-42', size='42', surface='TF', price=Decimal('500000'), stock=2)
        self.details = {'recipient_name': 'Nguyen A', 'phone': '0912345678', 'address': 'Da Nang', 'note': ''}

    def test_order_stock_snapshot_cancel_once(self):
        order = create_order(self.user, uuid.uuid4(), self.details, {str(self.variant.pk): 1})
        self.variant.refresh_from_db()
        self.assertEqual(self.variant.stock, 1)
        self.variant.price = 600000
        self.variant.save(update_fields=['price'])
        self.assertEqual(OrderItem.objects.get(order=order).unit_price, Decimal('500000'))
        change_status(order.pk, Order.Status.CANCELLED, actor=self.user)
        self.variant.refresh_from_db()
        self.assertEqual(self.variant.stock, 2)
        with self.assertRaises(ValidationError):
            change_status(order.pk, Order.Status.CANCELLED, actor=self.user)
        self.variant.refresh_from_db()
        self.assertEqual(self.variant.stock, 2)

    def test_reject_qty_beyond_stock(self):
        with self.assertRaises(ValidationError):
            create_order(self.user, uuid.uuid4(), self.details, {str(self.variant.pk): 3})
        self.assertEqual(Order.objects.count(), 0)

    def test_same_request_key_db_unique(self):
        key = uuid.uuid4()
        create_order(self.user, key, self.details, {str(self.variant.pk): 1})
        with self.assertRaises(IntegrityError):
            create_order(self.user, key, self.details, {str(self.variant.pk): 1})
        self.assertEqual(Order.objects.count(), 1)
        self.variant.refresh_from_db()
        self.assertEqual(self.variant.stock, 1)

    def test_checkout_post_retry_does_not_duplicate_order(self):
        self.client.force_login(self.user)
        self.client.post(reverse('cart:add'), {'variant_id': self.variant.pk, 'quantity': 1})
        self.client.get(reverse('orders:checkout'))
        key = self.client.session['checkout_key']
        payload = {**self.details, 'checkout_key': key}
        first = self.client.post(reverse('orders:checkout'), payload)
        self.assertEqual(first.status_code, 302)
        again = self.client.post(reverse('orders:checkout'), payload)
        self.assertEqual(again.status_code, 302)
        self.assertEqual(first.url, again.url)
        self.assertEqual(Order.objects.filter(user=self.user).count(), 1)
        self.variant.refresh_from_db()
        self.assertEqual(self.variant.stock, 1)

    def test_other_user_cannot_cancel_order(self):
        other = User.objects.create_user(username='stranger', password='Password#Other111')
        order = create_order(self.user, uuid.uuid4(), self.details, {str(self.variant.pk): 1})
        with self.assertRaises(ValidationError):
            change_status(order.pk, Order.Status.CANCELLED, actor=other)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.PENDING)
