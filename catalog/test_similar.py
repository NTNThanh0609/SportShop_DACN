
from django.test import TestCase
from django.urls import reverse

from .models import (
    Category,
    Product,
    ProductVariant,
)
from .similar import find_alternatives


class SimilarProductsTests(TestCase):

    def setUp(self):
        self.category = Category.objects.create(
            name="Vợt cầu lông",
            slug="racket",
            sport_name="Cầu lông",
        )

        self.source = Product.objects.create(
            category=self.category,
            name="Vợt gốc",
            slug="vot-goc",
        )

        ProductVariant.objects.create(
            product=self.source,
            sku="SOURCE",
            price=500000,
            stock=0,
        )

        self.good = Product.objects.create(
            category=self.category,
            name="Vợt thay thế",
            slug="vot-thay-the",
        )

        ProductVariant.objects.create(
            product=self.good,
            sku="GOOD",
            price=550000,
            stock=4,
        )

        self.sold_out = Product.objects.create(
            category=self.category,
            name="Vợt hết hàng",
            slug="vot-het-hang",
        )

        ProductVariant.objects.create(
            product=self.sold_out,
            sku="SOLD",
            price=450000,
            stock=0,
        )

    def test_excludes_source_and_sold_out(self):
        items = find_alternatives(self.source)

        self.assertEqual(len(items), 1)
        self.assertEqual(
            items[0].product.pk,
            self.good.pk,
        )

    def test_respects_saved_budget(self):
        needs = {
            "kind": "racket",
            "budget": 400000,
            "level": "",
            "purpose": "",
        }

        self.assertEqual(
            find_alternatives(self.source, needs),
            [],
        )

    def test_detail_shows_alternatives(self):
        url = reverse(
            "catalog:detail",
            kwargs={"slug": self.source.slug},
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            "similar-products",
        )
        self.assertContains(
            response,
            "Vợt thay thế",
        )

    def test_alternative_endpoint(self):
        url = reverse(
            "catalog:alternatives",
            kwargs={"slug": self.source.slug},
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            "Vợt thay thế",
        )

    def test_shoe_replacement_matches_size_surface(self):
        category = Category.objects.create(
            name="Giày bóng đá",
            slug="shoes",
            sport_name="Bóng đá",
        )

        original = Product.objects.create(
            category=category,
            name="Giày gốc",
            slug="giay-goc",
        )

        ProductVariant.objects.create(
            product=original,
            sku="SHOE-OLD",
            size="42",
            surface="TF",
            price=800000,
            stock=0,
        )

        matching = Product.objects.create(
            category=category,
            name="Giày đúng cỡ",
            slug="giay-dung-co",
        )

        ProductVariant.objects.create(
            product=matching,
            sku="SHOE-MATCH",
            size="42",
            surface="TF",
            price=850000,
            stock=5,
        )

        wrong = Product.objects.create(
            category=category,
            name="Giày sai sân",
            slug="giay-sai-san",
        )

        ProductVariant.objects.create(
            product=wrong,
            sku="SHOE-WRONG",
            size="42",
            surface="FG",
            price=700000,
            stock=5,
        )

        url = reverse(
            "catalog:alternatives",
            kwargs={"slug": original.slug},
        )

        response = self.client.get(
            url,
            {"size": "42", "surface": "TF"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            "Giày đúng cỡ",
        )
        self.assertNotContains(
            response,
            "Giày sai sân",
        )
