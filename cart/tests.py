from django.test import TestCase
from django.urls import reverse
from catalog.models import Category, Product, ProductVariant
from .services import CART_KEY


class CartTests(TestCase):
    def setUp(self):
        cat = Category.objects.create(name='Vợt', slug='racket', sport_name='Cầu lông')
        p = Product.objects.create(category=cat, name='Vợt mẫu', slug='vot-mau')
        self.v = ProductVariant.objects.create(product=p, sku='R1', price=450000, stock=2)

    def test_add_and_reject_more_than_stock(self):
        self.client.post(reverse('cart:add'), {'variant_id': self.v.id, 'quantity': 1})
        self.assertEqual(self.client.session[CART_KEY][str(self.v.pk)], 1)
        self.client.post(reverse('cart:add'), {'variant_id': self.v.id, 'quantity': 3})
        self.assertEqual(self.client.session[CART_KEY][str(self.v.pk)], 1)
