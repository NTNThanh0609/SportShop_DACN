
from django.test import TestCase
from django.urls import reverse

from catalog.models import (
    Category,
    Product,
    ProductFeature,
    ProductVariant,
)


class SmartCompareTests(TestCase):

    def setUp(self):
        category = Category.objects.create(
            name="Vợt cầu lông",
            slug="racket",
            sport_name="Cầu lông",
        )

        examples = [
            ("A", 500000, ["beginner"], ["practice"]),
            ("B", 400000, ["advanced"], ["practice"]),
            ("C", 650000, ["beginner"], ["attack"]),
        ]

        for name, price, levels, purposes in examples:
            product = Product.objects.create(
                category=category,
                name=f"Vợt {name}",
                slug=f"compare-{name.lower()}",
            )

            ProductFeature.objects.create(
                product=product,
                racket_levels=levels,
                racket_purposes=purposes,
            )

            ProductVariant.objects.create(
                product=product,
                sku=f"COMPARE-{name}",
                price=price,
                stock=5,
            )

        self.needs = {
            "kind": "racket",
            "budget": 1000000,
            "level": "beginner",
            "purpose": "practice",
        }

        self.compare_url = reverse(
            "recommender:compare"
        )

    def save_needs(self, needs=None):
        return self.client.post(
            reverse("recommender:results"),
            data=needs or self.needs,
        )

    def test_requires_previous_recommendation(self):
        response = self.client.get(self.compare_url)

        self.assertRedirects(
            response,
            reverse("recommender:form"),
        )

    def test_results_offer_compare_link(self):
        response = self.save_needs()

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            "data-smart-compare-link",
        )

    def test_compare_preserves_algorithm_ranking(self):
        self.save_needs()

        response = self.client.get(self.compare_url)

        self.assertEqual(response.status_code, 200)

        comparisons = response.context["comparisons"]

        self.assertEqual(len(comparisons), 3)

        self.assertEqual(
            [
                row["item"].product.slug
                for row in comparisons
            ],
            [
                "compare-a",
                "compare-b",
                "compare-c",
            ],
        )

        self.assertEqual(
            comparisons[0]["item"].score,
            100,
        )

        # Gia re nhat khong nhat thiet xep hang 1
        self.assertTrue(
            comparisons[1]["is_cheapest"]
        )

        self.assertEqual(
            comparisons[0]["price_difference"],
            100000,
        )

        self.assertContains(
            response,
            "data-smart-compare",
        )

    def test_without_preferences(self):
        needs = {
            **self.needs,
            "level": "",
            "purpose": "",
        }

        self.save_needs(needs)

        response = self.client.get(self.compare_url)

        comparisons = response.context["comparisons"]

        self.assertEqual(
            comparisons[0]["item"].product.slug,
            "compare-b",
        )

        self.assertTrue(
            all(
                row["item"].score is None
                for row in comparisons
            )
        )

    def test_invalid_session_redirects(self):
        session = self.client.session
        session["sportshop_recommend_needs"] = {
            "kind": "racket",
            "budget": 0,
        }
        session.save()

        response = self.client.get(self.compare_url)

        self.assertRedirects(
            response,
            reverse("recommender:form"),
        )
