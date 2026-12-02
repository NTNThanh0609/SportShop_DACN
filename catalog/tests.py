from decimal import Decimal
from django.test import TestCase
from django.urls import reverse
from .models import Category, Product, ProductVariant


class CatalogTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cat = Category.objects.create(name='Vợt cầu lông', slug='racket', sport_name='Cầu lông')
        cls.a = Product.objects.create(category=cat, name='Vợt A', slug='vot-a')
        cls.b = Product.objects.create(category=cat, name='Vợt B', slug='vot-b')
        ProductVariant.objects.create(product=cls.a, sku='A', price=Decimal('500000'), stock=5)
        ProductVariant.objects.create(product=cls.b, sku='B', price=Decimal('700000'), stock=2)

    def test_product_list_search(self):
        response = self.client.get(reverse('catalog:products'), {'q': 'Vợt A'})
        self.assertContains(response, 'Vợt A')
        self.assertNotContains(response, 'Vợt B')

    def test_compare_two_products(self):
        response = self.client.get(reverse('catalog:compare'), {'product': [self.a.pk, self.b.pk]})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Vợt A')
        self.assertContains(response, 'Vợt B')

    def test_compare_rejects_one_product(self):
        response = self.client.get(reverse('catalog:compare'), {'product': [self.a.pk]})
        self.assertRedirects(response, reverse('catalog:products'))
